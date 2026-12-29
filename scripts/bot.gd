extends RefCounted
## Cerveau des bots (tourne chez l'hôte). Chemins A*, visée imparfaite, objectifs selon le mode.
const D := preload("res://scripts/data.gd")
var f
var path := PackedInt64Array()
var pi := 0
var goal := Vector3.ZERO
var goal_t := 0.0
var stuck_t := 0.0
var best_d := 1e9
var target = null
var see_t := 0.0
var look_t := 0.0
var err := Vector2.ZERO
var err_t := 0.0
var strafe := 1.0
var strafe_t := 0.0
var fly := false
var role := 0
var lost := 0.0
var react := 0.4
var aim_gain := 6.0
var aim_err := 0.05
var burst := 0.0

func setup(x) -> void:
	f = x
	role = absi(f.id) % 3
	tune()

func tune() -> void:
	var s: int = Game.conf.skill
	react = [0.75, 0.42, 0.24, 0.12][s]
	aim_gain = [4.0, 6.5, 10.0, 15.0][s]
	aim_err = [0.11, 0.06, 0.032, 0.014][s]

func reset() -> void:
	path = PackedInt64Array()
	target = null
	goal_t = 0.0
	fly = false
	see_t = 0.0

func on_pad() -> void: fly = true

func _foe(g) -> bool: return g != null and is_instance_valid(g) and g.alive and g.id != f.id and not Game.same_team(g.id, f.id)

func _sees(g) -> bool:
	var q := PhysicsRayQueryParameters3D.create(f.eye(), g.global_position + Vector3(0, g.height() * 0.68, 0), 1)
	return f.get_world_3d().direct_space_state.intersect_ray(q).is_empty()

func _near_pick(kinds: Array, maxd: float):
	var best = null
	var bd := maxd
	for i in Game.world.m.pickups.size():
		var p: Dictionary = Game.world.m.pickups[i]
		if Game.pick_on[i] and p.t in kinds:
			var d: float = D.v3(p.p).distance_to(f.global_position)
			if d < bd:
				bd = d
				best = D.v3(p.p)
	return best

func _rand_node() -> Vector3:
	return Game.world.astar.get_point_position(randi() % Game.world.astar.get_point_count())

func _choose() -> void:
	goal_t = randf_range(4.0, 7.0)
	var mode: int = Game.conf.mode
	var me: int = f.team
	var foe := 1 - me
	if not Game.conf.insta and mode != D.RACE_M:
		if f.hp < 45:
			var h = _near_pick(["hp"], 26.0)
			if h != null: goal = h; return
		if f.ammo.size() < 3:
			var w = _near_pick(["w3", "w4", "w5", "w6"], 24.0)
			if w != null: goal = w; return
	match mode:
		D.CTF:
			var mine: Dictionary = Game.flags[me]
			var his: Dictionary = Game.flags[foe]
			goal_t = 2.0
			if his.who == f.id: goal = Game.flag_home(me) if mine.st == 0 or randf() < 0.8 else _rand_node()
			elif mine.st == 2: goal = mine.pos
			elif mine.st == 1 and Game.fighters.has(mine.who) and role != 1: goal = Game.fighters[mine.who].global_position
			elif role == 0 and Game.team_count(me) > 2:
				goal = _around(Game.flag_home(me), 12.0); goal_t = 6.0
			elif his.st == 1 and Game.fighters.has(his.who): goal = _around(Game.fighters[his.who].global_position, 5.0)
			else: goal = his.pos
		D.DOM:
			var bz = null
			var bd := 1e9
			for z in Game.zones:
				if z.own != me:
					var d: float = z.pos.distance_to(f.global_position) * randf_range(0.6, 1.5)
					if d < bd: bd = d; bz = z.pos
			goal = _around(bz, 1.6) if bz != null else _around(Game.zones[randi() % 3].pos, 7.0)
			goal_t = 3.0
		D.HILL:
			goal = _around(Game.zones[0].pos, 2.0)
			goal_t = 2.5
		D.BOMB:
			var b: Dictionary = Game.bomb
			goal_t = 1.5
			if b.st == 2: goal = b.pos if me != b.atk and role != 2 else _around(b.pos, 8.0)
			elif me == b.atk:
				if b.st == 0: goal = b.pos
				elif b.who == f.id: goal = D.v3(Game.world.m.sites[1 - b.atk][(Game.round_n / 2 + absi(f.id)) % 2])
				elif Game.fighters.has(b.who): goal = _around(Game.fighters[b.who].global_position, 6.0)
			else: goal = _around(D.v3(Game.world.m.sites[me][absi(f.id) % 2]), 9.0); goal_t = 6.0
		_:
			if randf() < 0.55:
				var foes := Game.fighters.values().filter(func(g): return _foe(g))
				goal = foes[randi() % foes.size()].global_position if foes.size() > 0 else _rand_node()
			else: goal = _rand_node()

func _around(p: Vector3, r: float) -> Vector3:
	for i in 12:
		var n := _rand_node()
		if n.distance_to(p) < r and absf(n.y - p.y) < 3.0: return n
	return p

func _repath() -> void:
	var a: AStar3D = Game.world.astar
	path = a.get_id_path(a.get_closest_point(f.global_position), a.get_closest_point(goal))
	pi = 0
	if path.size() > 1:
		var p0 := a.get_point_position(path[0])
		var p1 := a.get_point_position(path[1])
		if not Game.world.link_kind.has(Vector2i(path[0], path[1])) and f.global_position.distance_to(p1) < p0.distance_to(p1) and absf(f.global_position.y - p0.y) < 0.5: pi = 1
	best_d = 1e9
	stuck_t = 0.0

func tick(dt: float) -> void:
	f.wish = Vector3.ZERO
	f.want_jump = false
	f.want_dash = false
	f.want_fire = false
	f.using = false
	goal_t -= dt
	if fly:
		if f.is_on_floor() and f.launched <= 0.0:
			fly = false
			goal_t = minf(goal_t, 0.5)
			_repath()
	elif goal_t <= 0.0 or path.is_empty():
		if f.is_on_floor():
			_choose()
			_repath()
	_follow(dt)
	_fight(dt)
	# bombe : poser / désamorcer
	if Game.conf.mode == D.BOMB and Game.can_use(f):
		if target == null or lost > 0.6 or Game.bomb.t < 9.0:
			f.using = true
			f.wish = Vector3.ZERO

func _follow(dt: float) -> void:
	if fly: return
	var a: AStar3D = Game.world.astar
	var p: Vector3 = f.global_position
	if pi >= path.size():
		if target != null and lost < 0.3 and f.is_on_floor():
			strafe_t -= dt
			if strafe_t <= 0.0:
				strafe_t = randf_range(0.3, 0.8)
				strafe = [-1.0, 1.0][randi() % 2]
				if randf() < 0.2 and _safe(Vector3.ZERO): f.want_jump = true
			var side: Vector3 = (Basis(Vector3.UP, f.yaw) * Vector3.RIGHT) * strafe
			var out: bool = (p + side * 1.5).distance_to(goal) > 3.0 and (p + side).distance_to(goal) > p.distance_to(goal)
			if _safe(side * 1.6) and _safe(side * 0.8) and not out: f.wish = side
			else: strafe = -strafe
		elif goal.distance_to(p) > 1.0 and absf(goal.y - p.y) < 1.0 and goal.distance_to(p) < 3.0 and _safe((goal - p) * Vector3(1, 0, 1)):
			f.wish = ((goal - p) * Vector3(1, 0, 1)).normalized()
		elif target == null and not (Game.conf.mode in [D.DOM, D.HILL, D.BOMB]): goal_t = 0.0
		return
	var n := a.get_point_position(path[pi])
	var v := Vector3(n.x - p.x, 0, n.z - p.z)
	var d := v.length()
	var pad: bool = pi + 1 < path.size() and Game.world.link_kind.get(Vector2i(path[pi], path[pi + 1]), 0) == 1
	if d < (0.35 if pad else 0.75) and absf(n.y - p.y) < 1.4:
		pi += 1
		best_d = 1e9
		stuck_t = 0.0
		return
	var dir := v.normalized()
	# sur sol glissant, on corrige la dérive
	if Game.world.fric < 0.9: dir = (dir * 9.0 - Vector3(f.velocity.x, 0, f.velocity.z) * 0.55).normalized()
	f.wish = dir
	if d < best_d - 0.05:
		best_d = d
		stuck_t = 0.0
	else:
		stuck_t += dt
		if stuck_t > 0.7 and stuck_t < 0.7 + dt * 1.5: f.want_jump = true
		if stuck_t > 1.6: goal_t = 0.0; stuck_t = 0.0
	# petit décalage latéral pendant un combat, seulement s'il y a du sol
	if target != null and lost < 0.3 and f.is_on_floor() and not pad:
		strafe_t -= dt
		if strafe_t <= 0.0:
			strafe_t = randf_range(0.35, 0.9)
			strafe = [-1.0, 1.0][randi() % 2]
			if randf() < 0.12 * (Game.conf.skill + 1) and _safe(f.wish * 7.0) and _safe(f.wish * 4.0): f.want_dash = true
			elif randf() < 0.22 and _safe(f.wish * 4.0) and _safe(f.wish * 6.0): f.want_jump = true
		var side: Vector3 = f.wish.cross(Vector3.UP) * strafe
		if _safe((f.wish + side).normalized() * 1.6) and _safe(side * 1.5): f.wish = (f.wish + side * 0.8).normalized()

func _safe(o: Vector3) -> bool:
	var s: Vector3 = f.global_position + o + Vector3(0, 0.8, 0)
	var h: Dictionary = f.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(s, s + Vector3(0, -2.2, 0), 1))
	return not h.is_empty()

func _fight(dt: float) -> void:
	look_t -= dt
	if look_t <= 0.0:
		look_t = randf_range(0.12, 0.22)
		var best = null
		var bd := 1e9
		for g in Game.fighters.values():
			if not _foe(g) or g.protect > 0.0: continue
			var v: Vector3 = g.global_position - f.global_position
			var d := v.length()
			if d > 85.0: continue
			var front: bool = f.aim().angle_to(v) < 1.25 or d < 7.0 or f.last_by == g.id
			if not front: continue
			if Game.carries(g.id): d *= 0.5
			if g == target: d *= 0.7
			if d < bd and _sees(g):
				bd = d
				best = g
		if best != null:
			if best != target: see_t = 0.0
			target = best
			lost = 0.0
		elif target != null:
			lost += 0.2
			if lost > 1.5 or not _foe(target): target = null
	if target != null and not _foe(target): target = null
	var want_yaw: float = f.yaw
	var want_pitch := 0.0
	if target != null:
		see_t += dt
		var d: float = f.global_position.distance_to(target.global_position)
		_weapon(d)
		var w: Dictionary = D.W[f.weapon]
		var tp: Vector3 = target.global_position + Vector3(0, target.height() * 0.64, 0)
		if w.type == "proj":
			var tt: float = d / w.speed
			tp += target.velocity * Vector3(1, 0.2, 1) * tt * 0.85
			if w.grav > 0.0: tp.y += 0.5 * w.grav * tt * tt - (3.0 * tt if f.weapon == 7 else 0.0)
			else: tp.y -= 0.7
		err_t -= dt
		if err_t <= 0.0:
			err_t = randf_range(0.25, 0.55)
			err = Vector2(randfn(0, aim_err), randfn(0, aim_err * 0.6)) * (1.0 + target.velocity.length() * 0.05) * (1.0 + 1.0 / (0.4 + see_t))
		var v: Vector3 = (tp - f.eye()).normalized()
		want_yaw = atan2(-v.x, -v.z) + err.x
		want_pitch = asin(clampf(v.y, -1, 1)) + err.y
		burst -= dt
		if burst < -0.5: burst = randf_range(0.5, 1.6)
		var off := absf(angle_difference(f.yaw, want_yaw)) + absf(f.pitch - want_pitch)
		# les bons bots se baissent parfois pour viser ou esquiver
		if Game.conf.skill >= 1 and d > 9.0 and fmod(see_t + absf(f.id) * 0.7, 3.4) < 0.7 and f.is_on_floor() and see_t > 0.6: f.want_duck = true
		f.want_fire = see_t > react and lost < 0.25 and burst > 0.0 and off < 0.12 + 0.5 / maxf(d, 2.0) and d < w.get("range", 60.0)
		if w.type == "proj" and d < 3.5: f.want_fire = false
	elif f.wish.length() > 0.1: want_yaw = atan2(-f.wish.x, -f.wish.z)
	var g := 1.0 - exp(-aim_gain * dt)
	f.yaw = lerp_angle(f.yaw, want_yaw, g)
	f.pitch = lerpf(f.pitch, want_pitch, g)

func _weapon(d: float) -> void:
	if f.cool > 0.0 or f.swap > 0.0: return
	var order := [3, 4, 7, 5, 2, 8, 1, 6] if d < 9.0 else ([4, 5, 2, 7, 8, 6, 3, 1] if d < 22.0 else [6, 2, 5, 1, 7])
	if d < 4.0: order = [3, 4, 2, 1]
	for w in order:
		if f.ammo.get(w, 0) != 0:
			f.select(w)
			return
