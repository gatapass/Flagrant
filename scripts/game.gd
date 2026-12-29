extends Node
## Partie en cours : l'hôte fait autorité (dégâts, scores, objectifs), chacun gère ses propres mouvements.
const D := preload("res://scripts/data.gd")
const Fighter := preload("res://scripts/fighter.gd")
const World := preload("res://scripts/world.gd")
const Proj := preload("res://scripts/projectile.gd")
const FX := preload("res://scripts/fx.gd")
const L := preload("res://scripts/look.gd")

signal started
signal ended(msg: String)
signal feed(a: String, ca: Color, mid: String, b: String, cb: Color)
signal note(txt: String, big: bool, col: Color)
signal hitmark(kill: bool, head: bool)
signal hurt(from: Vector3)
signal roster_changed

var conf := {"mode": 0, "map": "quai", "bots": 7, "swap": true, "ff": false, "speed": 1.0, "grav": 1.0, "respawn": 2.6, "pickups": true, "skill": 1, "goal": 20, "time": 600.0, "insta": false, "rotate": true}
var roster := {}
var fighters := {}
var world: World
var running := false
var over := false
var over_t := 0.0
var result := ""
var time_left := 0.0
var freeze := 0.0
var team_score := [0, 0]
var flags := []
var flag_nodes := []
var zones := []
var zone_nodes := []
var zone_i := 0
var zone_t := 0.0
var bomb := {"st": 0, "pos": Vector3.ZERO, "who": 0, "atk": 0, "t": 0.0, "prog": 0.0, "last": 0}
var bomb_node: Node3D
var site_nodes := []
var round_n := 0
var round_wait := 0.0
var pick_on := []
var pick_t := []
var pick_var := []
var respawns := {}
var projs := {}
var next_pid := 1
var menu_open := false
var testing := false
var online := false
var sync_t := 0.0
var tick_n := 0
var multi := {}
var beep_t := 0.0
var spec := 0
var spec_cam: Camera3D

var box: Node
func _ready() -> void:
	box = preload("res://scripts/box.gd").new()
	add_child(box)
	multiplayer.peer_disconnected.connect(_on_left)
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(func(): leave("Connexion impossible. Vérifie l'adresse, et que le port UDP %d est ouvert chez l'hôte." % Cfg.PORT))
	multiplayer.server_disconnected.connect(func(): leave("L'hôte a fermé la partie."))

func my_id() -> int: return multiplayer.get_unique_id()
func me(): return fighters.get(my_id())
func team_mode() -> bool: return D.MODES[conf.mode].team
func same_team(a: int, b: int) -> bool:
	if a == b: return true
	return team_mode() and fighters.has(a) and fighters.has(b) and fighters[a].team == fighters[b].team
func team_count(t: int) -> int: return fighters.values().filter(func(f): return f.team == t).size()
func carries(i: int) -> bool:
	for f in flags:
		if f.st == 1 and f.who == i: return true
	return conf.mode == D.BOMB and bomb.st == 1 and bomb.who == i
func snd(n: String, i: int) -> void:
	if i == my_id(): Sfx.play(n, -5.0)
	elif fighters.has(i): Sfx.at(n, fighters[i].global_position)

# ---------------------------------------------------------------- connexion
func host(c: Dictionary, net: bool) -> String:
	leave("", true)
	if net:
		var p := ENetMultiplayerPeer.new()
		if p.create_server(Cfg.PORT, 11) != OK: return "Impossible d'ouvrir le port UDP %d : une autre partie est peut-être déjà lancée." % Cfg.PORT
		multiplayer.multiplayer_peer = p
	online = net
	if net and Cfg.d.host.upnp and (not testing or OS.get_cmdline_user_args().has("--upnp")): box.ask(true)
	roster = {}
	conf = c
	_add_player(1, Cfg.d.name, Cfg.d.look, false)
	_launch()
	return ""

func join(ip: String) -> String:
	leave("", true)
	var p := ENetMultiplayerPeer.new()
	if ip.strip_edges() == "" or p.create_client(ip.strip_edges(), Cfg.PORT) != OK: return "Adresse invalide."
	multiplayer.multiplayer_peer = p
	online = true
	return ""

func _on_connected() -> void: r_hello.rpc_id(1, Cfg.VERSION, Cfg.d.name, Cfg.d.look)

## Change le nombre ou le niveau des bots pendant la partie (hôte)
func set_bots(n: int, skill: int) -> void:
	if not running or not multiplayer.is_server(): return
	conf.bots = n
	conf.skill = skill
	for f in fighters.values():
		if f.brain: f.brain.tune()
	var bots := roster.keys().filter(func(k): return roster[k].bot)
	var hm := roster.size() - bots.size()
	var want: int = mini(12 - hm, n if not conf.swap else maxi(0, n - maxi(0, hm - 1)))
	while bots.size() > want: _remove(bots.pop_back())
	var old := roster.keys()
	_fill_bots()
	for k in roster:
		if not k in old:
			r_add.rpc(k, roster[k])
			if conf.mode == D.LMS: fighters[k].lives = 1
			if conf.mode != D.BOMB: _spawn(fighters[k])

func leave(msg: String, quiet := false) -> void:
	_clear()
	roster = {}
	running = false
	online = false
	box.ask(false)
	if multiplayer.multiplayer_peer is ENetMultiplayerPeer: multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	if not quiet: ended.emit(msg)

func _free_slot() -> int:
	var s := 0
	while roster.values().any(func(r): return r.slot == s): s += 1
	return s

func _add_player(id: int, n: String, look: Array, bot: bool) -> void:
	var c := [0, 0]
	for r in roster.values(): c[r.team] += 1
	roster[id] = {"n": n, "look": look, "bot": bot, "team": 0 if c[0] <= c[1] else 1, "slot": _free_slot()}

func _fill_bots() -> void:
	var names := D.BOTS.duplicate()
	names.shuffle()
	for r in roster.values(): names.erase(r.n)
	var humans := roster.values().filter(func(r): return not r.bot).size()
	var bots := roster.size() - humans
	# le nombre de bots choisi ; avec "laisser la place", chaque copain en remplace un
	var want: int = conf.bots if not conf.swap else maxi(0, conf.bots - maxi(0, humans - 1))
	want = mini(want, 12 - humans)
	while bots < want:
		bots += 1
		var id := -1
		while roster.has(id): id -= 1
		var n: String = names.pop_back() if names.size() > 0 else "Bot %d" % -id
		_add_player(id, n, [randi() % 2, randi() % 6, randi() % 6, randi() % 6, randi() % 6], true)

func _balance() -> void:
	if not team_mode(): return
	for i in 12:
		var c := [0, 0]
		for r in roster.values(): c[r.team] += 1
		if absi(c[0] - c[1]) < 2: return
		var big := 0 if c[0] > c[1] else 1
		var ids := roster.keys().filter(func(k): return roster[k].team == big)
		ids.sort_custom(func(a, b): return int(roster[a].bot) > int(roster[b].bot))
		roster[ids[0]].team = 1 - big

func _launch() -> void:
	while true:
		var bots := roster.keys().filter(func(k): return roster[k].bot)
		var hm := roster.size() - bots.size()
		var want: int = conf.bots if not conf.swap else maxi(0, conf.bots - maxi(0, hm - 1))
		if bots.size() <= mini(want, 12 - hm): break
		roster.erase(bots[0])
	_fill_bots()
	_balance()
	r_start.rpc(conf, roster)
	for f in fighters.values(): _spawn(f)
	freeze = 3.0
	r_freeze.rpc(3.0)

@rpc("any_peer", "reliable")
func r_hello(ver: String, n: String, look: Array) -> void:
	if not multiplayer.is_server(): return
	var id := multiplayer.get_remote_sender_id()
	if ver != Cfg.VERSION:
		r_kick.rpc_id(id, "Versions différentes : l'hôte a la %s, tu as la %s." % [Cfg.VERSION, ver])
		return
	var humans := roster.values().filter(func(r): return not r.bot).size()
	if humans >= 12:
		r_kick.rpc_id(id, "La partie est pleine.")
		return
	if roster.has(id) or look.size() != 5: return
	# un bot cède sa place
	var bots := roster.keys().filter(func(k): return roster[k].bot)
	if (conf.swap or roster.size() >= 12) and bots.size() > 0:
		var c := [0, 0]
		for r in roster.values(): c[r.team] += 1
		bots.sort_custom(func(a, b): return c[roster[a].team] > c[roster[b].team])
		_remove(bots[0])
	var lk := []
	for i in 5: lk.append(clampi(int(look[i]), 0, 1 if i == 0 else 5))
	_add_player(id, n.strip_edges().left(16) if n.strip_edges() != "" else "Joueur", lk, false)
	r_start.rpc_id(id, conf, roster)
	for p in multiplayer.get_peers():
		if p != id: r_add.rpc_id(p, id, roster[id])
	r_add(id, roster[id])
	for f in fighters.values():
		r_stat.rpc_id(id, f.id, f.frags, f.deaths, f.pts, f.lives, f.rung)
		if f.alive and f.id != id:
			r_spawn.rpc_id(id, f.id, f.global_position, f.yaw, f.rung, f.lives)
			r_hp.rpc_id(id, f.id, f.hp, f.armor)
	for t in flags.size(): r_flag.rpc_id(id, t, flags[t].st, flags[t].who, flags[t].pos, "", 0)
	for i in pick_on.size(): r_pick.rpc_id(id, i, pick_on[i], pick_var[i], 0)
	r_bomb.rpc_id(id, bomb, "", round_n)
	if conf.mode == D.LMS: fighters[id].lives = maxi(1, conf.goal - 1)
	if conf.mode != D.BOMB: _spawn(fighters[id])
	r_note.rpc("%s rejoint la partie" % roster[id].n, false, -1)

@rpc("authority", "reliable")
func r_kick(msg: String) -> void: leave(msg)

func _on_left(id: int) -> void:
	if not multiplayer.is_server() or not roster.has(id): return
	var n: String = roster[id].n
	_remove(id)
	r_note.rpc("%s est parti" % n, false, -1)
	if running and not over:
		var old := roster.keys()
		_fill_bots()
		for k in roster:
			if not k in old:
				r_add.rpc(k, roster[k])
				if conf.mode == D.LMS: fighters[k].lives = 1
				if conf.mode != D.BOMB: _spawn(fighters[k])

func _remove(id: int) -> void:
	if fighters.has(id): _drop(fighters[id])
	respawns.erase(id)
	r_remove.rpc(id)

@rpc("authority", "call_local", "reliable")
func r_remove(id: int) -> void:
	roster.erase(id)
	if fighters.has(id):
		fighters[id].queue_free()
		fighters.erase(id)

@rpc("authority", "call_local", "reliable")
func r_add(id: int, inf: Dictionary) -> void:
	roster[id] = inf
	if not running or fighters.has(id): return
	var f := Fighter.new()
	world.add_child(f)
	fighters[id] = f
	f.setup(id, inf, id == my_id())
	if conf.mode == D.LMS: f.lives = conf.goal

# ---------------------------------------------------------------- partie
func _clear() -> void:
	if world:
		world.queue_free()
		world = null
	spec_cam = null
	fighters = {}
	projs = {}
	respawns = {}
	flags = []
	flag_nodes = []
	zones = []
	zone_nodes = []
	site_nodes = []
	bomb_node = null
	running = false

@rpc("authority", "call_local", "reliable")
func r_start(c: Dictionary, ros: Dictionary) -> void:
	_clear()
	conf = c
	roster = ros.duplicate(true)
	world = World.new()
	add_child(world)
	world.build(conf.map)
	world.grav *= conf.grav
	running = true
	over = false
	result = ""
	team_score = [0, 0]
	time_left = conf.time
	round_n = 0
	round_wait = 0.0
	multi = {}
	spec = 0
	for id in roster: r_add(id, roster[id])
	spec_cam = Camera3D.new()
	spec_cam.fov = 80
	world.add_child(spec_cam)
	spec_cam.position = Vector3(0, 14, 24)
	spec_cam.rotation_degrees.x = -28
	spec_cam.make_current()
	pick_on = []
	pick_t = []
	pick_var = []
	for i in world.m.pickups.size():
		pick_on.append(true)
		pick_t.append(0.0)
		pick_var.append(0)
		if conf.insta or conf.mode == D.RACE_M or not conf.pickups:
			pick_on[i] = false
			world.pick_nodes[i].visible = false
	match conf.mode:
		D.CTF:
			for t in 2:
				flags.append({"st": 0, "who": 0, "pos": flag_home(t), "t": 0.0})
				flag_nodes.append(_make_flag(t))
		D.DOM:
			for i in 3: _add_zone(D.v3(world.m.zones[i]), ["A", "B", "C"][i])
		D.HILL: _add_zone(D.v3(world.m.zones[0]), "★")
		D.BOMB:
			for t in 2:
				for i in 2: site_nodes.append(_make_site(D.v3(world.m.sites[t][i]), t, ["A", "B"][i]))
			bomb_node = _make_bomb()
			bomb = {"st": 0, "pos": flag_home(0), "who": 0, "atk": 0, "t": 0.0, "prog": 0.0, "last": 0}
			_show_sites()
	zone_i = 0
	zone_t = 40.0
	time_left = 100.0 if conf.mode == D.BOMB else conf.time
	Sfx.song(["music1", "music2"][randi() % 2])
	started.emit()

func flag_home(t: int) -> Vector3: return D.v3(world.m.flags[t])

func _make_flag(t: int) -> Node3D:
	var n := Node3D.new()
	world.add_child(n)
	var c: Color = Cfg.TEAM_COL[t]
	L.add(n, L.cyl(0.035, 0.035, 2.2), L.mat(Color("f4f1ff"), 0.3, 0.4), Vector3(0, 1.1, 0))
	L.add(n, L.ball(0.07), L.mat(c, 0.3, 0, 1.1), Vector3(0, 2.24, 0))
	for i in 5:
		var s := L.add(n, L.box(0.2, 0.62 - i * 0.05, 0.035), L.mat(c, 0.5, 0, 0.9), Vector3(0.135 + i * 0.2, 1.85, 0))
		s.set_meta("seg", i)
	var b := L.add(world, L.tor(0.85, 0.98), L.mat(c, 0.4, 0, 1.1), flag_home(t) + Vector3(0, 0.04, 0))
	b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

func _make_bomb() -> Node3D:
	var n := Node3D.new()
	world.add_child(n)
	L.add(n, L.ball(0.24), L.mat(Color("20233a"), 0.35, 0.4), Vector3(0, 0.26, 0))
	L.add(n, L.tor(0.225, 0.275), L.mat(Color("ff3b62"), 0.4, 0, 1.1), Vector3(0, 0.26, 0))
	L.add(n, L.cyl(0.07, 0.06, 0.1), L.mat(Color("f0c34a"), 0.4, 0.3), Vector3(0, 0.52, 0))
	var l := OmniLight3D.new()
	l.light_color = Color("ff3b62")
	l.omni_range = 5.0
	l.position.y = 0.8
	n.add_child(l)
	return n

func _make_site(p: Vector3, t: int, nm: String) -> Node3D:
	var n := Node3D.new()
	n.position = p
	n.set_meta("team", t)
	world.add_child(n)
	var mt := L.mat(Color("ff3b62"), 0.4, 0, 1.1)
	L.add(n, L.tor(1.9, 2.0), mt, Vector3(0, 0.03, 0))
	n.add_child(_label(nm, Color("ff8ba0"), 2.6))
	return n

func _label(t: String, c: Color, y: float) -> Label3D:
	var l := Label3D.new()
	l.text = t
	l.font = load("res://assets/Poppins-Bold.ttf")
	l.font_size = 120
	l.outline_size = 24
	l.pixel_size = 0.006
	l.modulate = c
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.position.y = y
	return l

func _show_sites() -> void:
	for n in site_nodes: n.visible = n.get_meta("team") != bomb.atk

func _add_zone(p: Vector3, nm: String) -> void:
	zones.append({"pos": p, "own": -1, "prog": 0.0, "acc": 0.0, "n": nm})
	var n := Node3D.new()
	n.position = p
	world.add_child(n)
	var r := L.add(n, L.tor(3.0, 3.14), null, Vector3(0, 0.03, 0))
	var c := L.add(n, L.cyl(3.05, 3.05, 5.0), null, Vector3(0, 2.5, 0))
	c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var lb := _label(nm, Color.WHITE, 3.2)
	n.add_child(lb)
	n.set_meta("r", r)
	n.set_meta("c", c)
	n.set_meta("l", lb)
	zone_nodes.append(n)
	_paint_zone(zone_nodes.size() - 1)

func _paint_zone(i: int) -> void:
	var n: Node3D = zone_nodes[i]
	var o: int = zones[i].own
	var c: Color = Cfg.TEAM_COL[o] if o >= 0 else Color("f4f1ff")
	n.get_meta("r").material_override = L.mat(c, 0.4, 0, 1.1)
	var m := FX._un(c, 0.07, 1.0)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	n.get_meta("c").material_override = m
	n.get_meta("l").modulate = c

@rpc("authority", "call_local", "reliable")
func r_freeze(t: float) -> void: freeze = t

func _spawn(f) -> void:
	var best = null
	var bs := -1e9
	var side: int = f.team
	for s in world.m.spawns:
		if team_mode() and int(s.team) != side: continue
		var p := D.v3(s.p)
		var sc := randf() * 6.0
		for g in fighters.values():
			if g.alive and g.id != f.id:
				var d: float = g.global_position.distance_to(p)
				if d < 1.6: sc -= 100.0
				if not same_team(g.id, f.id): sc += minf(d, 40.0) * 0.4 - (25.0 if d < 12.0 else 0.0)
		if sc > bs:
			bs = sc
			best = s
	r_spawn.rpc(f.id, D.v3(best.p), deg_to_rad(best.yaw), f.rung, f.lives)

@rpc("authority", "call_local", "reliable")
func r_spawn(id: int, p: Vector3, y: float, rung: int, lives: int) -> void:
	if not running or not fighters.has(id): return
	var f = fighters[id]
	f.rung = rung
	f.lives = lives
	f.spawn(p, y)
	Sfx.at("spawn", p, -8.0)
	FX.sparks(world, p + Vector3(0, 1, 0), f.color(), 16, 4.0, 0.08, 0.5)

@rpc("authority", "call_local", "reliable")
func r_stat(id: int, fr: int, de: int, pt: int, li: int, ru: int) -> void:
	if not fighters.has(id): return
	var f = fighters[id]
	f.frags = fr; f.deaths = de; f.pts = pt; f.lives = li
	if ru != f.rung:
		f.rung = ru
		if f.alive and conf.mode == D.RACE_M:
			f.arm()
			if id == my_id(): Sfx.play("weapon")

func _stat(f) -> void: r_stat.rpc(f.id, f.frags, f.deaths, f.pts, f.lives, f.rung)

# ---------------------------------------------------------------- tirs
func shoot(f) -> void:
	var w: Dictionary = D.W[f.weapon]
	var o: Vector3 = f.eye()
	var dir: Vector3 = f.aim()
	if w.type == "proj":
		var q := PhysicsRayQueryParameters3D.create(o, o + dir * 0.7, 1)
		var st: Vector3 = o + dir * 0.6 + Basis(Vector3.UP, f.yaw) * Vector3(0.12, -0.12, 0)
		if f.get_world_3d().direct_space_state.intersect_ray(q): st = o
		var pid := absi(f.id) % 100000 * 10000 + next_pid % 10000
		next_pid += 1
		r_proj.rpc(f.id, f.weapon, st, dir, pid)
		return
	var ends := PackedVector3Array()
	var hits := {}
	var ss: PhysicsDirectSpaceState3D = f.get_world_3d().direct_space_state
	var b := Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.99 else Vector3.RIGHT)
	for i in w.rays:
		var a := randf() * TAU
		var r: float = sqrt(randf()) * w.spread
		var d := (dir + b.x * cos(a) * r + b.y * sin(a) * r).normalized()
		var ex: Array[RID] = [f.get_rid()]
		var end: Vector3 = o + d * w.range
		for k in 6:
			var q := PhysicsRayQueryParameters3D.create(o, end, 3, ex)
			var h := ss.intersect_ray(q)
			if h.is_empty(): break
			if h.collider is CharacterBody3D and same_team(h.collider.id, f.id) and not conf.ff:
				ex.append(h.collider.get_rid())
				continue
			end = h.position
			if h.collider is CharacterBody3D:
				var y: float = h.position.y - h.collider.global_position.y
				var hh: float = h.collider.height()
				var z := 2 if y > hh - 0.38 else (0 if y < hh * 0.43 else 1)
				var key: int = h.collider.id
				if not hits.has(key): hits[key] = [0, 0, 0]
				hits[key][z] += 1
			break
		ends.append(end)
	r_shot.rpc(f.id, f.weapon, ends)
	if not hits.is_empty():
		if multiplayer.is_server(): _claim(f.id, f.weapon, hits)
		else: r_claim.rpc_id(1, f.weapon, hits)

func _own(id: int) -> bool:
	var s := multiplayer.get_remote_sender_id()
	return s == 0 or s == id or (s == 1 and id < 0)

@rpc("any_peer", "call_local", "unreliable")
func r_shot(id: int, w: int, ends: PackedVector3Array) -> void:
	if not running or not fighters.has(id) or not _own(id) or not D.W.has(w): return
	var f = fighters[id]
	var c := Color(D.W[w].col)
	var tip: Vector3 = f.gun_tip()
	if w == 4:
		if f.phase >= 0.0 and Engine.get_physics_frames() % 3 == 0: snd("w4", id)
	else: snd("w%d" % w, id)
	for e in ends:
		FX.beam(world, tip, e, c, {4: 0.035, 6: 0.045, 9: 0.06, 3: 0.015}.get(w, 0.02), {6: 0.45, 9: 0.6, 4: 0.07}.get(w, 0.11))
		if w != 4 or randf() < 0.3: FX.sparks(world, e, c, 5 if w != 3 else 3, 3.5, 0.05, 0.3)
	if w != 4: FX.flash(world, tip, c, 1.8, 4.0, 0.08)

@rpc("any_peer", "reliable")
func r_claim(w: int, hits: Dictionary) -> void:
	if multiplayer.is_server(): _claim(multiplayer.get_remote_sender_id(), w, hits)

func _claim(by: int, w: int, hits: Dictionary) -> void:
	if not fighters.has(by) or not D.W.has(w) or over: return
	var dmg: float = D.W[w].dmg
	var left: int = D.W[w].get("rays", 1)
	for k in hits:
		if not fighters.has(k) or not hits[k] is Array: continue
		var t := 0.0
		var head := false
		for z in 3:
			var n := clampi(int(hits[k][z]), 0, left)
			left -= n
			t += n * dmg * [0.6, 1.0, 2.0][z]
			if z == 2 and n > 0: head = true
		if t > 0.0: damage(fighters[k], t, by, w, head)

@rpc("any_peer", "call_local", "reliable")
func r_proj(id: int, w: int, p: Vector3, dir: Vector3, pid: int) -> void:
	if not running or not fighters.has(id) or not _own(id) or not D.W.has(w) or D.W[w].type != "proj": return
	var n := Proj.new()
	n.setup(pid, w, id, p, dir.normalized())
	world.add_child(n)
	projs[pid] = n
	n.tree_exited.connect(func(): projs.erase(pid))
	snd("w%d" % w, id)
	FX.flash(world, p, Color(D.W[w].col), 1.8, 4.0, 0.1)

func server_boom(p) -> void:
	if not running: return
	var w: Dictionary = D.W[p.w]
	r_boom.rpc(p.pid, p.w, p.global_position, p.by)
	for f in fighters.values().duplicate():
		if not f.alive: continue
		var c: Vector3 = f.global_position + Vector3(0, 0.9, 0)
		var d: float = maxf(0.0, c.distance_to(p.global_position) - 0.6)
		if d > w.splash: continue
		var q := PhysicsRayQueryParameters3D.create(p.global_position, c, 1)
		if not f.get_world_3d().direct_space_state.intersect_ray(q).is_empty(): continue
		var a: float = w.dmg * (1.0 - 0.75 * d / w.splash)
		damage(f, a * (0.4 if f.id == p.by else 1.0), p.by, p.w, false)

@rpc("authority", "call_local", "reliable")
func r_boom(pid: int, w: int, p: Vector3, by: int) -> void:
	if not running: return
	if projs.has(pid) and is_instance_valid(projs[pid]):
		projs[pid].done = true
		projs[pid].queue_free()
	FX.boom(world, p, Color(D.W[w].col), D.W[w].splash)
	Sfx.at("boom", p, 4.0)
	for f in fighters.values():
		if not f.alive: continue
		var v: Vector3 = f.global_position + Vector3(0, 1.0, 0) - p
		var d := v.length()
		if d < D.W[w].splash and f.ctrl() and not (same_team(f.id, by) and f.id != by):
			f.velocity += v.normalized() * lerpf(14.0, 4.0, d / D.W[w].splash) + Vector3(0, 2.0, 0)
			f.air_t = maxf(f.air_t, 0.11)
		if f.is_local and d < 18.0: f.shake = maxf(f.shake, 1.0 - d / 18.0)

func pull(p: Vector3, by: int, dt: float) -> void:
	for f in fighters.values():
		if f.alive and f.ctrl() and not (same_team(f.id, by) and f.id != by):
			var v: Vector3 = p - f.global_position - Vector3(0, 0.8, 0)
			var d := v.length()
			if d < 8.0 and d > 0.5: f.velocity += v / d * 62.0 * dt * (1.0 - d / 9.5)

func damage(f, a: float, by: int, w: int, head: bool) -> void:
	if not multiplayer.is_server() or not f.alive or f.protect > 0.0 or over: return
	if by != f.id and same_team(by, f.id):
		if not conf.ff: return
		a *= 0.5
	var ab: float = minf(f.armor, a * 0.6)
	f.armor -= ab
	f.hp -= a - ab
	if by != f.id:
		f.last_by = by
		f.last_t = Time.get_ticks_msec() / 1000.0
	r_hit.rpc(f.id, f.hp, f.armor, by, head, f.hp <= 0.0)
	if f.hp <= 0.0: _kill(f, by, w, head)

@rpc("authority", "call_local", "reliable")
func r_hit(id: int, hp: float, ar: float, by: int, head: bool, dead: bool) -> void:
	if not running or not fighters.has(id): return
	var f = fighters[id]
	f.hp = hp
	f.armor = ar
	FX.sparks(world, f.global_position + Vector3(0, 1.6 if head else 1.1, 0), f.color(), 7, 4.0, 0.06, 0.35)
	if by == my_id() and by != id:
		hitmark.emit(dead, head)
		Sfx.play("head" if head else "hit", -4.0)
	if id == my_id():
		f.shake = maxf(f.shake, 0.35)
		Sfx.play("hurt", -5.0, randf_range(0.9, 1.1))
		hurt.emit(fighters[by].global_position if fighters.has(by) else f.global_position)
		if Cfg.d.rumble and Cfg.pad_used:
			for i in Input.get_connected_joypads(): Input.start_joy_vibration(i, 0.5, 0.4, 0.15)

@rpc("authority", "call_local", "reliable")
func r_hp(id: int, hp: float, ar: float) -> void:
	if fighters.has(id):
		fighters[id].hp = hp
		fighters[id].armor = ar

func _kill(f, by: int, w: int, head: bool) -> void:
	f.deaths += 1
	_drop(f)
	var k = fighters.get(by)
	if k == null or by == f.id:
		if conf.mode in [D.FFA, D.RACE_M]: f.frags -= 1
		if conf.mode == D.RACE_M: f.rung = maxi(0, f.rung - 1)
		by = f.id
	else:
		var tk: bool = same_team(k.id, f.id)
		k.frags += -1 if tk else 1
		k.pts += -1 if tk else 1
		if conf.mode == D.TDM: team_score[k.team] += -1 if tk else 1
		if conf.mode == D.RACE_M and k.frags >= (k.rung + 1) * conf.goal:
			if k.rung >= D.RACE.size() - 1: _finish(k.id)
			else: k.rung += 1
		_stat(k)
	if conf.mode == D.LMS: f.lives -= 1
	_stat(f)
	r_kill.rpc(f.id, by, w, head)
	if conf.mode == D.BOMB: pass
	elif conf.mode == D.LMS and f.lives <= 0: pass
	else: respawns[f.id] = conf.respawn

@rpc("authority", "call_local", "reliable")
func r_kill(id: int, by: int, w: int, head: bool) -> void:
	if not running or not fighters.has(id): return
	var f = fighters[id]
	if f.alive:
		FX.boom(world, f.global_position + Vector3(0, 1, 0), f.color(), 1.7)
		FX.sparks(world, f.global_position + Vector3(0, 1, 0), f.color(), 30, 8.0, 0.13, 1.0)
		Sfx.at("die", f.global_position)
	f.die()
	var k = fighters.get(by)
	if id == my_id():
		spec = by if by != id else 0
		spec_cam.global_transform = f.cam.global_transform
		spec_cam.make_current()
	if by == id or k == null: feed.emit("", Color.WHITE, "a glissé chef" if w == 0 else "s'est fait avoir tout seul", f.info.n, f.color())
	else: feed.emit(k.info.n, k.color(), D.W[w].n + (" · en pleine tête" if head else "") if D.W.has(w) else "dans le vide", f.info.n, f.color())
	if by == my_id() and by != id:
		Sfx.play("kill", -3.0)
		var t := Time.get_ticks_msec() / 1000.0
		f.streak = 0
		k.streak += 1
		multi["n"] = multi.get("n", 0) + 1 if t - multi.get("t", -9.0) < 3.5 else 1
		multi["t"] = t
		note.emit("Tu as eu %s" % f.info.n, false, f.color())
		if multi.n >= 2:
			note.emit(["DOUBLÉ !", "TRIPLÉ !", "QUADRUPLÉ !", "EN FLAGRANT DÉLIT !"][mini(multi.n - 2, 3)], true, k.color())
			Sfx.play("streak")
		elif k.streak in [5, 10, 15]:
			note.emit({5: "INTENABLE !", 10: "FLAGRANT !", 15: "HORS LA LOI !"}[k.streak], true, k.color())
			Sfx.play("streak")
	if id == my_id(): f.streak = 0

# ---------------------------------------------------------------- boucle
@rpc("any_peer", "unreliable_ordered", "call_remote", 1)
func r_state(id: int, p: Vector3, v: Vector3, y: float, pt: float, w: int, us: bool, dk: bool) -> void:
	if not running or not fighters.has(id) or not _own(id): return
	var f = fighters[id]
	if not f.alive or f.ctrl(): return
	f.net_pos = p
	f.net_vel = v
	f.net_yaw = y
	f.net_pitch = pt
	f.using = us
	f.set_duck(dk)
	if f.weapon != w and D.W.has(w):
		f.weapon = w
		f.show_gun()

func _physics_process(dt: float) -> void:
	if not running or world == null: return
	tick_n += 1
	freeze = maxf(0.0, freeze - dt)
	if online and tick_n % 2 == 0 and multiplayer.get_peers().size() > 0:
		for f in fighters.values():
			if f.alive and f.ctrl(): r_state.rpc(f.id, f.global_position, f.velocity, f.yaw, f.pitch, f.weapon, f.using, f.ducked)
	if not over and freeze <= 0.0: time_left = maxf(0.0, time_left - dt)
	if bomb.st == 2: bomb.t = maxf(0.0, bomb.t - dt)
	_visuals(dt)
	if multiplayer.is_server(): _server(dt)

func _server(dt: float) -> void:
	if over:
		over_t -= dt
		if over_t <= 0.0: _next()
		return
	for id in respawns.keys():
		respawns[id] -= dt
		if respawns[id] <= 0.0:
			respawns.erase(id)
			if fighters.has(id): _spawn(fighters[id])
	for f in fighters.values().duplicate():
		if f.alive and f.global_position.y < world.kill_y:
			var by: int = f.last_by if fighters.has(f.last_by) and Time.get_ticks_msec() / 1000.0 - f.last_t < 6.0 else f.id
			_kill(f, by, 0, false)
	if freeze <= 0.0:
		_pickups(dt)
		match conf.mode:
			D.CTF: _ctf(dt)
			D.DOM: _dom(dt)
			D.HILL: _hill(dt)
			D.BOMB: _bomb(dt)
	sync_t -= dt
	if sync_t <= 0.0:
		sync_t = 0.25
		var zs := []
		for z in zones: zs.append([z.pos, z.own, z.prog])
		r_sync.rpc(time_left, team_score, zs, zone_t, bomb.prog, bomb.t)
	if not over: _check()

@rpc("authority", "unreliable_ordered", "call_remote", 2)
func r_sync(t: float, ts: Array, zs: Array, zt: float, bp: float, bt: float) -> void:
	if not running: return
	time_left = t
	team_score = ts
	zone_t = zt
	bomb.prog = bp
	bomb.t = bt
	for i in mini(zs.size(), zones.size()):
		var ch: bool = zones[i].own != zs[i][1] or zones[i].pos != zs[i][0]
		zones[i].pos = zs[i][0]
		zones[i].own = zs[i][1]
		zones[i].prog = zs[i][2]
		if ch:
			zone_nodes[i].position = zones[i].pos
			_paint_zone(i)

func leader():
	var l := fighters.values()
	if l.is_empty(): return null
	l.sort_custom(func(a, b): return rank(a) > rank(b))
	return l[0]
func rank(f) -> float:
	match conf.mode:
		D.LMS: return f.lives * 1000.0 + f.frags
		D.RACE_M: return f.rung * 1000.0 + f.frags
		D.FFA: return f.frags * 100.0 - f.deaths
	return f.pts * 100.0 + f.frags - f.deaths * 0.01

func _check() -> void:
	match conf.mode:
		D.FFA:
			var l = leader()
			if l and l.frags >= conf.goal: _finish(l.id)
		D.TDM, D.CTF, D.DOM, D.HILL:
			for t in 2:
				if team_score[t] >= conf.goal: _finish_team(t); return
		D.LMS:
			var al := fighters.values().filter(func(f): return f.lives > 0)
			if al.size() <= 1 and fighters.size() > 1: _finish(al[0].id if al.size() == 1 else leader().id)
	if time_left <= 0.0 and conf.mode != D.BOMB and not over:
		if team_mode(): _finish_team(-1 if team_score[0] == team_score[1] else (0 if team_score[0] > team_score[1] else 1))
		else: _finish(leader().id)

func _finish(id: int) -> void:
	if over: return
	over = true
	r_over.rpc("%s gagne la partie !" % fighters[id].info.n, id, -1)
func _finish_team(t: int) -> void:
	if over: return
	over = true
	r_over.rpc("Égalité !" if t < 0 else "L'équipe %s gagne !" % Cfg.TEAM_NAME[t], 0, t)

@rpc("authority", "call_local", "reliable")
func r_over(txt: String, id: int, t: int) -> void:
	if not running: return
	over = true
	over_t = 10.0
	result = txt
	var m = me()
	var win: bool = m != null and (id == m.id or (t >= 0 and m.team == t))
	Sfx.play("good" if win else "bad")

func _next() -> void:
	if conf.rotate: conf.map = D.MAPS[(D.MAPS.find(conf.map) + 1) % D.MAPS.size()]
	for f in fighters.values(): roster[f.id].team = f.team
	_launch()

@rpc("authority", "call_local", "reliable")
func r_note(txt: String, big: bool, t: int) -> void:
	note.emit(txt, big, Cfg.TEAM_COL[t] if t >= 0 else Color.WHITE)

# ---- objets
func _pickups(dt: float) -> void:
	if conf.insta or conf.mode == D.RACE_M or not conf.pickups: return
	for i in pick_on.size():
		var t: String = world.m.pickups[i].t
		if not pick_on[i]:
			pick_t[i] -= dt
			if pick_t[i] <= 0.0:
				if D.RACK.has(t): pick_var[i] = (pick_var[i] + 1) % D.RACK[t].size()
				r_pick.rpc(i, true, pick_var[i], 0)
			continue
		var p := D.v3(world.m.pickups[i].p)
		for f in fighters.values():
			if not f.alive or absf(f.global_position.y - p.y) > 1.6 or Vector2(f.global_position.x - p.x, f.global_position.z - p.z).length() > 1.15: continue
			if t == "hp":
				if f.hp >= 100.0: continue
				f.hp = minf(100.0, f.hp + 40.0)
				r_hp.rpc(f.id, f.hp, f.armor)
			elif t == "arm":
				if f.armor >= 100.0: continue
				f.armor = minf(100.0, f.armor + 60.0)
				r_hp.rpc(f.id, f.hp, f.armor)
			pick_t[i] = {"hp": 14.0, "arm": 24.0, "w5": 26.0, "w6": 20.0}.get(t, 13.0)
			r_pick.rpc(i, false, pick_var[i], f.id)
			break

@rpc("authority", "call_local", "reliable")
func r_pick(i: int, on: bool, variant: int, by: int) -> void:
	if not running or i >= pick_on.size(): return
	pick_on[i] = on
	pick_var[i] = variant
	world.set_pick(i, on, variant)
	if by == 0 or not fighters.has(by): return
	var f = fighters[by]
	var t: String = world.m.pickups[i].t
	if D.RACK.has(t):
		var w: int = D.RACK[t][variant]
		if f.ctrl(): f.add_ammo(w, D.W[w].ammo)
		if by == my_id(): note.emit("+ " + D.W[w].n, false, Color(D.W[w].col))
	elif by == my_id(): note.emit("+ Santé" if t == "hp" else "+ Bouclier", false, Color("ff8ba0") if t == "hp" else Color("8cc8ff"))
	snd("weapon" if D.RACK.has(t) else "pick", by)

# ---- drapeaux
func _near(f, p: Vector3, r: float) -> bool:
	return f.alive and absf(f.global_position.y - p.y) < 2.2 and Vector2(f.global_position.x - p.x, f.global_position.z - p.z).length() < r

func _set_flag(t: int, st: int, who: int, p: Vector3, msg: String, by: int) -> void: r_flag.rpc(t, st, who, p, msg, by)

func _ctf(dt: float) -> void:
	for t in 2:
		var fl: Dictionary = flags[t]
		if fl.st == 2:
			fl.t -= dt
			if fl.t <= 0.0:
				_set_flag(t, 0, 0, flag_home(t), "Le drapeau %s rentre à la base", 0)
				continue
		if fl.st == 1: 
			if not fighters.has(fl.who): _set_flag(t, 0, 0, flag_home(t), "", 0)
			continue
		for f in fighters.values():
			if not _near(f, fl.pos, 1.5): continue
			if f.team != t:
				_set_flag(t, 1, f.id, fl.pos, f.info.n + " a le drapeau %s !", f.id)
				break
			elif fl.st == 2:
				f.pts += 1
				_stat(f)
				_set_flag(t, 0, 0, flag_home(t), f.info.n + " ramène le drapeau %s", f.id)
				break
			elif flags[1 - t].st == 1 and flags[1 - t].who == f.id:
				team_score[t] += 1
				f.pts += 5
				_stat(f)
				_set_flag(1 - t, 0, 0, flag_home(1 - t), "§" + f.info.n + " marque !", f.id)
				break

func _drop(f) -> void:
	for t in flags.size():
		if flags[t].st == 1 and flags[t].who == f.id:
			var g = _floor_under(f.global_position)
			if g == null: _set_flag(t, 0, 0, flag_home(t), "Le drapeau %s rentre à la base", 0)
			else:
				flags[t].t = 20.0
				_set_flag(t, 2, 0, g, "Le drapeau %s est tombé !", 0)
	if conf.mode == D.BOMB and bomb.st == 1 and bomb.who == f.id:
		var g = _floor_under(f.global_position)
		bomb.st = 0
		bomb.who = 0
		bomb.pos = g if g != null else flag_home(bomb.atk)
		r_bomb.rpc(bomb, "La bombe est par terre !", round_n)

func _floor_under(p: Vector3):
	var h := world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.8, 0), p + Vector3(0, -14, 0), 1))
	return h.position if h and h.position.y > world.kill_y + 0.5 else null

@rpc("authority", "call_local", "reliable")
func r_flag(t: int, st: int, who: int, p: Vector3, msg: String, by: int) -> void:
	if not running or t >= flags.size(): return
	flags[t].st = st
	flags[t].who = who
	flags[t].pos = p
	if msg == "": return
	var cap := msg.begins_with("§")
	var tm: int = fighters[by].team if fighters.has(by) else t
	note.emit(msg.trim_prefix("§").replace("%s", Cfg.TEAM_NAME[t].to_lower()), cap or st == 1, Cfg.TEAM_COL[tm])
	var m = me()
	var good: bool = m != null and fighters.has(by) and m.team == fighters[by].team
	if cap: Sfx.play("good" if good else "bad")
	elif st == 1: Sfx.play("ok" if good else "bad", -4.0)
	if cap: FX.boom(world, flag_home(1 - t) + Vector3(0, 1.5, 0), Cfg.TEAM_COL[1 - t], 3.0)

# ---- zones
func _inside(z: Dictionary) -> Array:
	var c := [0, 0]
	for f in fighters.values():
		if _near(f, z.pos, 3.2): c[f.team] += 1
	return c

func _dom(dt: float) -> void:
	for i in zones.size():
		var z: Dictionary = zones[i]
		var c := _inside(z)
		var old: int = z.own
		if (c[0] > 0) != (c[1] > 0):
			var t := 0 if c[0] > 0 else 1
			z.prog = clampf(z.prog + (-1.0 if t == 0 else 1.0) * 0.55 * sqrt(c[t]) * dt, -1.0, 1.0)
			if z.own == 1 - t and z.prog * (-1.0 if t == 0 else 1.0) > 0.0: z.own = -1
			if absf(z.prog) >= 1.0 and z.own != t:
				z.own = t
				r_note.rpc("%s prend la zone %s" % [Cfg.TEAM_NAME[t], z.n], false, t)
				for f in fighters.values():
					if f.team == t and _near(f, z.pos, 3.2): f.pts += 2; _stat(f)
		elif c[0] == 0 and c[1] == 0:
			z.prog = move_toward(z.prog, 0.0 if z.own < 0 else (-1.0 if z.own == 0 else 1.0), dt * 0.2)
		if z.own != old: _paint_zone(i)
		if z.own >= 0:
			z.acc += dt
			if z.acc >= 2.0:
				z.acc -= 2.0
				team_score[z.own] += 1

func _hill(dt: float) -> void:
	var z: Dictionary = zones[0]
	zone_t -= dt
	if zone_t <= 0.0:
		zone_t = 40.0
		zone_i = (zone_i + 1 + randi() % (world.m.zones.size() - 1)) % world.m.zones.size()
		z.pos = D.v3(world.m.zones[zone_i])
		z.own = -1
		zone_nodes[0].position = z.pos
		_paint_zone(0)
		r_note.rpc("La colline déménage !", true, -1)
	var c := _inside(z)
	var o := -1
	if (c[0] > 0) != (c[1] > 0): o = 0 if c[0] > 0 else 1
	if o != z.own:
		z.own = o
		_paint_zone(0)
	if o >= 0:
		z.acc += dt
		if z.acc >= 1.0:
			z.acc -= 1.0
			team_score[o] += 1
			for f in fighters.values():
				if f.team == o and _near(f, z.pos, 3.2): f.pts += 1; _stat(f)

# ---- bombe
func can_use(f) -> bool:
	if conf.mode != D.BOMB or not f.alive or freeze > 0.0 or round_wait > 0.0: return false
	if bomb.st == 1 and bomb.who == f.id:
		for s in world.m.sites[1 - bomb.atk]:
			if _near(f, D.v3(s), 2.0): return true
	return bomb.st == 2 and f.team != bomb.atk and _near(f, bomb.pos, 1.8)

func _bomb(dt: float) -> void:
	if round_wait > 0.0:
		round_wait -= dt
		if round_wait <= 0.0:
			for t in 2:
				if team_score[t] >= conf.goal: _finish_team(t); return
			_round()
		return
	var al := [0, 0]
	var use = null
	for f in fighters.values():
		if f.alive:
			al[f.team] += 1
			if bomb.st == 0 and f.team == bomb.atk and _near(f, bomb.pos, 1.4):
				bomb.st = 1
				bomb.who = f.id
				r_bomb.rpc(bomb, f.info.n + " porte la bombe", round_n)
			if f.using and use == null and can_use(f): use = f
	if use != null:
		if bomb.last != use.id: bomb.prog = 0.0
		bomb.last = use.id
		bomb.prog += dt / (2.5 if bomb.st == 1 else 4.5)
		if bomb.prog >= 1.0:
			bomb.prog = 0.0
			use.pts += 3
			_stat(use)
			if bomb.st == 1:
				var g = _floor_under(use.global_position)
				bomb.st = 2
				bomb.who = 0
				bomb.pos = g if g != null else use.global_position
				bomb.t = 35.0
				r_bomb.rpc(bomb, "§BOMBE POSÉE !", round_n)
			else:
				bomb.st = 3
				r_bomb.rpc(bomb, use.info.n + " désamorce la bombe !", round_n)
				_round_end(1 - bomb.atk, "Bombe désamorcée")
				return
	else: bomb.prog = 0.0
	if bomb.st == 2 and bomb.t <= 0.0:
		bomb.st = 3
		var p: Vector3 = bomb.pos
		r_bomb.rpc(bomb, "", round_n)
		r_blast.rpc(p)
		for f in fighters.values().duplicate():
			if f.alive and f.global_position.distance_to(p) < 14.0: damage(f, 400.0, f.id, 0, false)
		_round_end(bomb.atk, "BOUM !")
	elif al[1 - bomb.atk] == 0: _round_end(bomb.atk, "Défenseurs éliminés")
	elif al[bomb.atk] == 0 and bomb.st != 2: _round_end(1 - bomb.atk, "Attaquants éliminés")
	elif time_left <= 0.0 and bomb.st != 2: _round_end(1 - bomb.atk, "Temps écoulé")

func _round_end(t: int, why: String) -> void:
	if round_wait > 0.0: return
	team_score[t] += 1
	round_wait = 4.0
	r_note.rpc("%s — manche pour %s" % [why, Cfg.TEAM_NAME[t]], true, t)

func _round() -> void:
	round_n += 1
	bomb = {"st": 0, "pos": flag_home(round_n % 2), "who": 0, "atk": round_n % 2, "t": 0.0, "prog": 0.0, "last": 0}
	time_left = 100.0
	r_bomb.rpc(bomb, "Manche %d : %s attaque" % [round_n + 1, Cfg.TEAM_NAME[bomb.atk]], round_n)
	for f in fighters.values(): _spawn(f)
	freeze = 3.0
	r_freeze.rpc(3.0)

@rpc("authority", "call_local", "reliable")
func r_bomb(b: Dictionary, msg: String, rn: int) -> void:
	if not running or bomb_node == null: return
	bomb = b.duplicate()
	round_n = rn
	_show_sites()
	if msg != "":
		note.emit(msg.trim_prefix("§"), true, Cfg.TEAM_COL[bomb.atk])
		Sfx.play("ok" if not msg.begins_with("§") else "bad")

@rpc("authority", "call_local", "reliable")
func r_blast(p: Vector3) -> void:
	if not running: return
	FX.boom(world, p + Vector3(0, 1, 0), Color("ff6a3c"), 13.0)
	FX.sparks(world, p + Vector3(0, 1, 0), Color("ffd23f"), 90, 26.0, 0.3, 1.6)
	Sfx.play("bigboom", 2.0)
	if me(): me().shake = 1.2

# ---------------------------------------------------------------- images
func _visuals(dt: float) -> void:
	var tt := Time.get_ticks_msec() / 1000.0
	for t in flag_nodes.size():
		var n: Node3D = flag_nodes[t]
		var fl: Dictionary = flags[t]
		if fl.st == 1 and fighters.has(fl.who):
			var f = fighters[fl.who]
			var b := Basis(Vector3.UP, f.body.rotation.y)
			n.global_transform = Transform3D(b * Basis(Vector3.RIGHT, 0.28), f.global_position + b * Vector3(0, 0.75, 0.36))
			n.visible = f.id != my_id()
		else:
			n.visible = true
			n.global_transform = Transform3D(Basis(Vector3.UP, sin(tt * 0.4) * 0.4), fl.pos)
		for s in n.get_children():
			if s.has_meta("seg"): s.position.z = sin(tt * 5.0 - s.get_meta("seg") * 0.9) * 0.022 * (s.get_meta("seg") + 1)
	if bomb_node:
		bomb_node.visible = bomb.st != 3 and not (bomb.st == 1 and bomb.who == my_id())
		if bomb.st == 1 and fighters.has(bomb.who):
			var f = fighters[bomb.who]
			bomb_node.global_position = f.global_position + Basis(Vector3.UP, f.body.rotation.y) * Vector3(0, 0.95, 0.52)
		else: bomb_node.global_position = bomb.pos
		if bomb.st == 2:
			beep_t -= dt
			if beep_t <= 0.0:
				beep_t = clampf(bomb.t / 30.0, 0.12, 1.0)
				Sfx.at("beep", bomb.pos, 5.0, 1.0 + (1.0 - bomb.t / 35.0) * 0.6)
	# spectateur : suit un combattant quand on est éliminé
	var m = me()
	if spec_cam and (m == null or not m.alive) and fighters.size() > 0:
		if not fighters.has(spec) or not fighters[spec].alive:
			for f in fighters.values():
				if f.alive and (not team_mode() or m == null or f.team == m.team): spec = f.id; break
		if fighters.has(spec) and fighters[spec].alive:
			var f = fighters[spec]
			var p: Vector3 = f.global_position + Vector3(0, 1.7, 0)
			var back: Vector3 = p + Basis(Vector3.UP, f.yaw) * Vector3(0.5, 0.7, 3.6)
			var h := world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(p, back, 1))
			if h: back = h.position + (p - back).normalized() * 0.25
			spec_cam.global_position = spec_cam.global_position.lerp(back, 1.0 - exp(-7.0 * dt))
			if spec_cam.global_position.distance_to(p) > 0.3: spec_cam.look_at(p, Vector3.UP)

func spec_next() -> void:
	var m = me()
	var l := fighters.values().filter(func(f): return f.alive and (not team_mode() or m == null or f.team == m.team))
	if l.is_empty(): return
	var i := l.find(fighters.get(spec))
	spec = l[(i + 1) % l.size()].id
