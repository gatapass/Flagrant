extends CharacterBody3D
## Un combattant : joueur local, joueur distant ou bot.
const D := preload("res://scripts/data.gd")
const L := preload("res://scripts/look.gd")
const Bot := preload("res://scripts/bot.gd")
const SPEED := 9.0
const EYE := 1.62
var id := 0
var info := {}
var team := 0
var is_local := false
var is_bot := false
var alive := false
var hp := 100.0
var armor := 0.0
var protect := 0.0
var frags := 0
var deaths := 0
var pts := 0
var lives := 0
var rung := 0
var streak := 0
var last_by := 0
var last_t := -9.0
var yaw := 0.0
var pitch := 0.0
var weapon := 1
var prev_weapon := 1
var ammo := {}
var cool := 0.0
var swap := 0.0
var jumps := 0
var dash_cd := 0.0
var launched := 0.0
var pad_cd := 0.0
var air_t := 0.0
var using := false
var net_pos := Vector3.ZERO
var net_vel := Vector3.ZERO
var net_yaw := 0.0
var net_pitch := 0.0
var brain
var cam: Camera3D
var view: Node3D
var view_gun: Node3D
var view_arms: Node3D
var body: Node3D
var hold_gun: Node3D
var tag: Label3D
var phase := 0.0
var step_acc := 0.0
var bob := 0.0
var recoil := 0.0
var shake := 0.0
var zoomed := false
var sway := Vector2.ZERO
var wish := Vector3.ZERO
var want_jump := false
var want_dash := false
var want_fire := false
var want_duck := false
var ducked := false
var slide_t := 0.0
var eye_h := EYE
var blob: MeshInstance3D
var col: CollisionShape3D

func setup(i: int, inf: Dictionary, local: bool) -> void:
	id = i
	info = inf
	team = inf.team
	is_bot = inf.bot
	is_local = local
	name = "F%d" % i
	collision_layer = 0
	collision_mask = 5
	floor_max_angle = deg_to_rad(50)
	floor_snap_length = 0.35
	col = CollisionShape3D.new()
	var cs := CapsuleShape3D.new()
	cs.radius = 0.38
	cs.height = 1.8
	col.shape = cs
	col.position.y = 0.9
	add_child(col)
	body = L.body(inf.look, color())
	add_child(body)
	if is_local:
		for n in body.find_children("*", "MeshInstance3D", true, false): (n as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		cam = Camera3D.new()
		cam.position.y = EYE
		cam.near = 0.02
		cam.far = 500.0
		cam.fov = Cfg.d.fov
		cam.keep_aspect = Camera3D.KEEP_WIDTH
		add_child(cam)
		view = Node3D.new()
		cam.add_child(view)
	else:
		tag = Label3D.new()
		tag.text = inf.n
		tag.font = load("res://assets/Poppins-Bold.ttf")
		tag.font_size = 40
		tag.outline_size = 12
		tag.pixel_size = 0.005
		tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		tag.position.y = 2.15
		tag.modulate = color()
		add_child(tag)
	if is_bot and multiplayer.is_server():
		brain = Bot.new()
		brain.setup(self)
	blob = MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = Vector2(1.25, 1.25)
	qm.orientation = PlaneMesh.FACE_Y
	blob.mesh = qm
	blob.material_override = blob_mat()
	blob.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	blob.top_level = true
	add_child(blob)
	visible = false

static var _bm: StandardMaterial3D
## Ombre de contact : ancre les personnages au sol, même à l'ombre
static func blob_mat() -> StandardMaterial3D:
	if _bm: return _bm
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(0, 0, 0, 0.72), Color(0, 0, 0, 0.42), Color(0, 0, 0, 0)])
	g.offsets = PackedFloat32Array([0.0, 0.38, 1.0])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	_bm = StandardMaterial3D.new()
	_bm.albedo_texture = t
	_bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_bm.disable_fog = true
	_bm.render_priority = 1
	return _bm

func color() -> Color:
	return Cfg.TEAM_COL[team] if D.MODES[Game.conf.mode].team else Color(D.FFA_COL[info.slot % D.FFA_COL.size()])

func ctrl() -> bool: return is_local or (is_bot and multiplayer.is_server())
func eye() -> Vector3: return global_position + Vector3(0, eye_h, 0)
func height() -> float: return 1.15 if ducked else 1.8
## Applique la posture (collision et zones de tir comprises)
func set_duck(on: bool) -> void:
	if on == ducked: return
	ducked = on
	(col.shape as CapsuleShape3D).height = height()
	col.position.y = height() * 0.5
func _can_stand() -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	var c := SphereShape3D.new()
	c.radius = 0.34
	q.shape = c
	q.transform = Transform3D(Basis.IDENTITY, global_position + Vector3(0, 1.45, 0))
	q.collision_mask = 1
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()
func aim() -> Vector3: return Basis.from_euler(Vector3(pitch, yaw, 0)) * Vector3.FORWARD
func gun_tip() -> Vector3:
	var g := view_gun if is_local and view_gun else hold_gun
	return g.global_transform * (g.get_meta("tip") as Vector3) if g else eye()

func spawn(p: Vector3, y: float) -> void:
	global_position = p + Vector3(0, 0.05, 0)
	net_pos = global_position
	net_vel = Vector3.ZERO
	velocity = Vector3.ZERO
	yaw = y
	net_yaw = y
	pitch = 0.0
	net_pitch = 0.0
	hp = 100.0
	armor = 0.0
	protect = 1.6
	alive = true
	visible = true
	collision_layer = 2
	jumps = 0
	dash_cd = 0.0
	launched = 0.0
	cool = 0.3
	using = false
	want_fire = false
	last_by = 0
	body.rotation = Vector3(0, yaw, 0)
	body.position = Vector3.ZERO
	set_duck(false)
	want_duck = false
	slide_t = 0.0
	eye_h = EYE
	arm()
	if brain: brain.reset()
	if is_local: cam.make_current()

## Équipement de départ selon le mode
func arm() -> void:
	if Game.conf.insta: ammo = {9: -1}
	elif Game.conf.mode == D.RACE_M: ammo = {D.RACE[clampi(rung, 0, 8)]: -1}
	elif Game.conf.mode == D.LMS or Game.conf.mode == D.BOMB:
		ammo = {1: -1, 2: 120, 3: 12}
		armor = 50.0
		if is_bot or Game.conf.mode == D.LMS:
			ammo[[4, 5, 6, 7][randi() % 4]] = 20
			if ammo.has(4): ammo[4] = 150
		else: ammo[5] = 6; ammo[6] = 6
	else: ammo = {1: -1, 2: 50}
	var best: int = ammo.keys()[0]
	if ammo.has(2): best = 2
	select(best, true)

func die() -> void:
	alive = false
	collision_layer = 0
	visible = false
	using = false

func select(w: int, force := false) -> void:
	if not ammo.has(w) or (w == weapon and not force): return
	if not force: prev_weapon = weapon
	weapon = w
	swap = 0.22
	zoomed = false
	show_gun()

func show_gun() -> void:
	if hold_gun: hold_gun.queue_free()
	hold_gun = L.gun(weapon)
	body.get_meta("hand").add_child(hold_gun)
	if is_local:
		for n in hold_gun.find_children("*", "MeshInstance3D", true, false): (n as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		if view_gun: view_gun.queue_free()
		view_gun = L.gun(weapon)
		(view_gun.get_child(0).material_override as ShaderMaterial).set_shader_parameter("near", 1.0)
		for n in view_gun.find_children("*", "MeshInstance3D", true, false): (n as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if view_arms == null:
			view_arms = L.arms(info.look, color())
			view.add_child(view_arms)
			for n in view_arms.find_children("*", "MeshInstance3D", true, false): (n as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		view_arms.get_meta("hand").add_child(view_gun)
		view_arms.animate(0.0, 0.0, false, 0.0)
		view_arms.position = -view_arms.get_meta("hand").position

func cycle(dir: int) -> void:
	var ks := ammo.keys().filter(func(k): return ammo[k] != 0)
	if ks.size() < 2: return
	ks.sort()
	var i := ks.find(weapon)
	select(ks[posmod(i + dir, ks.size())])

func add_ammo(w: int, n: int) -> void:
	var fresh := not ammo.has(w)
	ammo[w] = mini(D.W[w].max, maxi(0, ammo.get(w, 0)) + n)
	if fresh and w > 2 and not (weapon > 2 and want_fire): select(w)

func _unhandled_input(e: InputEvent) -> void:
	if not is_local or not alive or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED: return
	if e is InputEventMouseMotion:
		var s: float = 0.0022 * Cfg.d.sens * (0.32 if zoomed else 1.0)
		yaw = wrapf(yaw - e.relative.x * s, -PI, PI)
		pitch = clampf(pitch - e.relative.y * s * (-1.0 if Cfg.d.invert else 1.0), -1.5, 1.5)
		sway += e.relative * 0.00025

func _read_input(dt: float) -> void:
	wish = Vector3.ZERO
	want_jump = false
	want_dash = false
	want_fire = false
	want_duck = false
	using = false
	if Game.menu_open or Game.testing: return
	var v := Vector2(Input.get_axis("left", "right"), Input.get_axis("back", "fwd"))
	for i in Input.get_connected_joypads():
		var s := Vector2(Input.get_joy_axis(i, JOY_AXIS_LEFT_X), -Input.get_joy_axis(i, JOY_AXIS_LEFT_Y))
		if s.length() > 0.2: v += s * inverse_lerp(0.2, 0.95, minf(s.length(), 0.95)) / s.length()
		var r := Vector2(Input.get_joy_axis(i, JOY_AXIS_RIGHT_X), Input.get_joy_axis(i, JOY_AXIS_RIGHT_Y))
		if r.length() > 0.14:
			var g := pow(inverse_lerp(0.14, 1.0, minf(r.length(), 1.0)), 1.7)
			r = r.normalized() * g * Cfg.d.pad_sens * dt * (0.35 if zoomed else 1.0)
			if Cfg.d.assist and _aim_near(): r *= 0.5
			yaw = wrapf(yaw - r.x * 4.0, -PI, PI)
			pitch = clampf(pitch - r.y * 2.7 * (-1.0 if Cfg.d.invert else 1.0), -1.5, 1.5)
	if v.length() > 1.0: v = v.normalized()
	wish = Basis(Vector3.UP, yaw) * Vector3(v.x, 0, -v.y)
	want_jump = Input.is_action_just_pressed("jump")
	want_dash = Input.is_action_just_pressed("dash")
	if Cfg.d.duck_toggle:
		if Input.is_action_just_pressed("duck"): duck_on = not duck_on
		if want_jump or want_dash: duck_on = false
		want_duck = duck_on
	else: want_duck = Input.is_action_pressed("duck")
	want_fire = Input.is_action_pressed("fire")
	using = Input.is_action_pressed("use")
	zoomed = Input.is_action_pressed("zoom") and (weapon == 6 or weapon == 9)
	if Input.is_action_just_pressed("next"): cycle(1)
	if Input.is_action_just_pressed("prev"): cycle(-1)
	if Input.is_action_just_pressed("last"): select(prev_weapon)
	for i in 8:
		if Input.is_action_just_pressed("w%d" % (i + 1)): select(i + 1)

func _aim_near() -> bool:
	var a := aim()
	for f in Game.fighters.values():
		if f.id != id and f.alive and not Game.same_team(f.id, id):
			var v: Vector3 = f.global_position + Vector3(0, 1, 0) - eye()
			if v.length() < 45.0 and a.angle_to(v) < 0.035 + 0.6 / maxf(v.length(), 1.0): return true
	return false

func _physics_process(dt: float) -> void:
	if not alive or Game.world == null or get_parent() != Game.world: return
	protect = maxf(0.0, protect - dt)
	if ctrl():
		if is_bot: want_duck = false
		if is_bot: brain.tick(dt)
		else: _read_input(dt)
		if Game.freeze > 0.0:
			wish = Vector3.ZERO; want_jump = false; want_dash = false; want_fire = false
		move(dt)
		_shoot(dt)
	else:
		net_pos += net_vel * dt
		if global_position.distance_to(net_pos) > 6.0: global_position = net_pos
		else: global_position = global_position.lerp(net_pos, 1.0 - exp(-16.0 * dt))
		velocity = net_vel
		yaw = lerp_angle(yaw, net_yaw, 1.0 - exp(-20.0 * dt))
		pitch = lerpf(pitch, net_pitch, 1.0 - exp(-20.0 * dt))
	if not is_local: eye_h = 0.98 if ducked else EYE
	_anim(dt)

func move(dt: float) -> void:
	var on := is_on_floor()
	var g: float = Game.world.grav
	dash_cd = maxf(0.0, dash_cd - dt)
	launched = maxf(0.0, launched - dt)
	pad_cd = maxf(0.0, pad_cd - dt)
	var h := Vector3(velocity.x, 0, velocity.z)
	# accroupi : plus petit, plus lent ; en pleine course, ça devient une glissade
	if want_duck and not ducked:
		if on and h.length() > 6.5 and slide_t <= -0.6:
			slide_t = 0.75
			h = h.normalized() * maxf(h.length(), 13.5)
			Game.snd("dash", id)
		set_duck(true)
	elif not want_duck and ducked and _can_stand(): set_duck(false)
	slide_t = maxf(-1.0, slide_t - dt)
	if not ducked or not on: slide_t = minf(slide_t, 0.0)
	var top: float = SPEED * Game.conf.speed * (0.45 if ducked and on else 1.0)
	if on and slide_t > 0.0:
		air_t = 0.0
		jumps = 0
		h = h.move_toward(h.normalized() * 5.0 + wish * 1.5, 9.0 * dt)
	elif on:
		if air_t > 0.35:
			Game.snd("land", id)
			bob = -0.12
		air_t = 0.0
		jumps = 0
		h = h.move_toward(wish * top, (75.0 if h.length() < SPEED + 1.0 else 60.0) * dt * Game.world.fric)
	else:
		air_t += dt
		if launched <= 0.0: h = h.move_toward(wish * SPEED * Game.conf.speed, (26.0 if wish != Vector3.ZERO else 6.0) * dt)
	velocity.x = h.x
	velocity.z = h.z
	if not on: velocity.y -= g * dt
	if want_jump and (on or air_t < 0.1 or jumps < 1):
		var first := on or (air_t < 0.1 and jumps == 0 and velocity.y <= 0.1)
		if not first: jumps += 1
		velocity.y = 8.2 if first else 7.8
		launched = 0.0
		air_t = maxf(air_t, 0.11)
		Game.snd("jump" if first else "djump", id)
	if want_dash and dash_cd <= 0.0 and not ducked:
		dash_cd = 1.3
		var dir := wish.normalized() if wish.length() > 0.1 else Basis(Vector3.UP, yaw) * Vector3.FORWARD
		velocity = Vector3(dir.x * 21.0, maxf(velocity.y, 2.6), dir.z * 21.0)
		launched = 0.0
		Game.snd("dash", id)
	for p in (Game.world.m.pads if pad_cd <= 0.0 else []):
		var q := D.v3(p.p)
		if absf(q.y - global_position.y) < 0.8 and Vector2(q.x - global_position.x, q.z - global_position.z).length() < 1.05 and velocity.y < 6.0:
			global_position = Vector3(q.x, q.y + 0.1, q.z)
			velocity = D.v3(p.v) * Vector3(sqrt(Game.conf.grav), sqrt(Game.conf.grav), sqrt(Game.conf.grav))
			launched = 2.0 * velocity.y / g * 0.92
			jumps = 0
			pad_cd = 0.7
			Game.snd("pad", id)
			if brain: brain.on_pad()
	move_and_slide()
	if is_on_floor(): launched = 0.0
	if is_on_floor() and h.length() > 2.0:
		step_acc += h.length() * dt
		if step_acc > 3.1:
			step_acc = 0.0
			if is_local: Sfx.play("step", -14.0, randf_range(0.9, 1.1))
			else: Sfx.at("step", global_position, -5.0)

func _shoot(dt: float) -> void:
	cool = maxf(0.0, cool - dt)
	swap = maxf(0.0, swap - dt)
	if not want_fire or cool > 0.0 or swap > 0.0: return
	var w: Dictionary = D.W[weapon]
	if ammo.get(weapon, 0) == 0:
		if is_local: Sfx.play("empty")
		cool = 0.25
		var ks := ammo.keys().filter(func(k): return ammo[k] != 0)
		if ks.size() > 0:
			ks.sort()
			select(ks[-1])
		return
	if ammo[weapon] > 0: ammo[weapon] -= 1
	cool = w.cd
	protect = 0.0
	Game.shoot(self)
	recoil = minf(recoil + w.kick * 0.5, 2.0)
	if is_local:
		pitch = clampf(pitch + w.kick * 0.0028, -1.5, 1.5)
		if Cfg.d.rumble and Cfg.pad_used:
			for i in Input.get_connected_joypads(): Input.start_joy_vibration(i, minf(0.15 + w.kick * 0.1, 0.6), minf(w.kick * 0.2, 0.7), 0.1)

func _anim(dt: float) -> void:
	var sp := Vector2(velocity.x, velocity.z).length()
	phase += sp * dt * 2.27
	var air := absf(velocity.y) > 2.0 if not ctrl() else not is_on_floor() and air_t > 0.08
	body.rotation.y = lerp_angle(body.rotation.y, yaw, 1.0 - exp(-18.0 * dt))
	body.duck = move_toward(body.duck, 1.0 if ducked else 0.0, dt * 7.0)
	body.slide = move_toward(body.slide, 1.0 if ducked and (slide_t > 0.0 or (not ctrl() and sp > 7.0)) else 0.0, dt * 7.0)
	L.animate(body, phase, clampf(sp / SPEED, 0.0, 1.1), air, pitch, _ldir())
	var hq := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(global_position + Vector3(0, 0.3, 0), global_position + Vector3(0, -3.5, 0), 1))
	blob.visible = not hq.is_empty()
	if hq:
		var up: Vector3 = hq.normal
		var d2: float = clampf(1.0 - (global_position.y - hq.position.y) / 3.2, 0.0, 1.0)
		var bx := up.cross(Vector3.BACK).normalized()
		blob.global_transform = Transform3D(Basis(bx, up, bx.cross(up)).scaled(Vector3.ONE * (1.35 - 0.35 * d2)), hq.position + up * 0.025)
		blob.transparency = 1.0 - d2
	if tag:
		tag.position.y = 2.15 if not ducked else 1.6
		var me = Game.fighters.get(Game.my_id())
		var tc := get_viewport().get_camera_3d()
		if tc: tag.pixel_size = 0.005 * clampf(tc.global_position.distance_to(global_position) / 15.0, 0.2, 2.4)
		tag.visible = Cfg.d.names and me != null and Game.same_team(id, me.id)

func _process(dt: float) -> void:
	if not is_local or cam == null: return
	cam.rotation = Vector3(pitch, yaw, 0)
	var sp := Vector2(velocity.x, velocity.z).length()
	bob = lerpf(bob, 0.0, 1.0 - exp(-9.0 * dt))
	shake = maxf(0.0, shake - dt * 2.2)
	var sh := shake * shake * (1.0 if Cfg.d.shake else 0.0)
	eye_h = lerpf(eye_h, 0.98 if ducked else EYE, 1.0 - exp(-14.0 * dt))
	cam.position = Vector3(0, eye_h + bob, 0)
	cam.rotation += Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * 0.035 * sh
	var tf: float = 22.0 if zoomed else float(Cfg.d.fov)
	cam.fov = lerpf(cam.fov, tf, 1.0 - exp(-18.0 * dt))
	recoil = lerpf(recoil, 0.0, 1.0 - exp(-11.0 * dt))
	sway = sway.lerp(Vector2.ZERO, 1.0 - exp(-10.0 * dt)).limit_length(0.03)
	var k := clampf(sp / SPEED, 0.0, 1.0) * (1.0 if is_on_floor() else 0.15)
	view.position = Vector3(0.17 - sway.x + sin(phase) * 0.006 * k, -0.215 + sway.y - absf(cos(phase)) * 0.006 * k - swap * 0.6 + bob * 0.2, -0.43 + recoil * 0.03)
	view.rotation = Vector3(recoil * 0.06 - swap * 1.6, 0.03, 0)
	view.visible = not zoomed and alive

var duck_on := false
var _dir := Vector2(0, -1)
func _ldir() -> Vector2:
	var v := Basis(Vector3.UP, -body.rotation.y) * Vector3(velocity.x, 0, velocity.z)
	if v.length() > 0.6: _dir = _dir.lerp(Vector2(v.x, v.z).normalized(), 0.25)
	return _dir.normalized() if _dir.length() > 0.1 else Vector2(0, -1)
