extends Node
## Tests automatiques : toutes les cartes et tous les modes avec des bots, le réseau, et des captures d'écran.
const D := preload("res://scripts/data.gd")
var ui
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.testing = true
	var a := OS.get_cmdline_user_args()
	if a.has("--selftest"): selftest()
	elif a.has("--shots"): shots()
	elif a.has("--padtest"): pad_test()
	elif a.has("--boxtest"): box_test()
	elif a.has("--jumptest"): jump_test()
	elif a.has("--nettest-host"): net_host()
	else: net_join()

func conf(mode: int, map: String, n := 8, insta := false) -> Dictionary:
	return {"mode": mode, "map": map, "bots": n - 1, "swap": true, "ff": false, "speed": 1.0, "grav": 1.0, "respawn": 2.6, "pickups": true, "skill": 2, "goal": 9999 if mode != D.LMS and mode != D.RACE_M else 3, "time": 9999.0, "insta": insta, "rotate": true}

func run(sec: float) -> void:
	for i in int(sec * 60): await get_tree().physics_frame

func selftest() -> void:
	Engine.time_scale = 6.0
	Engine.max_physics_steps_per_frame = 40
	Engine.physics_ticks_per_second = 360
	await get_tree().process_frame
	for k in D.MAPS.size():
		for mode in D.MODES.size():
			if OS.get_environment("MAP") != "" and OS.get_environment("MAP") != D.MAPS[k]: continue
			if OS.get_environment("MODE") != "" and int(OS.get_environment("MODE")) != mode: continue
			if OS.get_cmdline_user_args().has("--quick") and mode != (k % 8) and mode != D.CTF: continue
			seed(k * 10 + mode)
			Game.host(conf(mode, D.MAPS[k], 8, false), false)
			var st := {"fall": 0, "kill": 0, "idle": 0.0, "n": 0}
			var fcb := func(x, _ca, m, _b, _cb):
				st.kill += 1
				if x == "" and m == "a glissé chef": st.fall += 1
			Game.feed.connect(fcb)
			var last := {}
			for s in (170 if mode == D.BOMB else 60):
				await run(1.5)
				for f in Game.fighters.values():
					if f.alive and f.is_bot:
						st.n += 1
						if last.has(f.id) and last[f.id].distance_to(f.global_position) < 0.4:
							st.idle += 1
							if OS.get_cmdline_user_args().has("--dbg") and s % 6 == 0: print("  idle ", f.global_position.snapped(Vector3.ONE * 0.1), " sol=", f.is_on_floor(), " fly=", f.brain.fly, " pi=", f.brain.pi, "/", f.brain.path.size(), " goal=", f.brain.goal, " l=", f.launched, " wish=", f.wish, " tgt=", f.brain.target != null)
						last[f.id] = f.global_position
				if Game.over: break
			Game.feed.disconnect(fcb)
			print("TEST %-7s %-22s elim=%d chutes=%d immobile=%d%% score=%s manches=%d %s" % [D.MAPS[k], D.MODES[mode].n, st.kill, st.fall, int(100.0 * st.idle / maxf(1, st.n)), Game.team_score, Game.round_n, Game.result])
			if st.kill == 0: printerr("ERREUR : aucun combat")
	Game.leave("")
	await run(1.0)
	print("TEST FINI")
	get_tree().quit()

func net_host() -> void:
	Game.host(conf(D.CTF, "relais", 6), true)
	await run(20.0)
	print("HOTE joueurs=", Game.roster.values().map(func(r): return [r.n, r.bot, r.team]), " score=", Game.team_score)
	Game.time_left = 0.1
	await run(14.0)
	print("HOTE carte suivante=", Game.conf.map, " joueurs=", Game.fighters.size())
	await run(8.0)
	get_tree().quit()

func net_join() -> void:
	Cfg.d.name = "Copain"
	await run(2.0)
	print("JOIN ", Game.join("127.0.0.1"))
	await run(6.0)
	var m = Game.me()
	print("CLIENT en jeu=", Game.running, " combattants=", Game.fighters.size(), " vivant=", m != null and m.alive)
	var p0 := {}
	for f in Game.fighters.values(): p0[f.id] = f.global_position
	await run(3.0)
	var mv := 0
	for f in Game.fighters.values():
		if p0.has(f.id) and f.global_position.distance_to(p0[f.id]) > 0.5: mv += 1
	print("CLIENT voit bouger=", mv)
	for i in 12:
		await run(1.0)
		if m and is_instance_valid(m) and m.alive:
			for g in Game.fighters.values():
				if not Game.same_team(g.id, m.id) and g.alive:
					m.global_position = g.global_position + Vector3(0, 0.1, 2.5)
					m.yaw = 0.0
					m.weapon = 1
					Game.shoot(m)
					break
	print("CLIENT degats ok, elim=", m.frags if is_instance_valid(m) else -1, " morts=", m.deaths if is_instance_valid(m) else -1)
	await run(14.0)
	print("CLIENT carte suivante=", Game.conf.map, " en jeu=", Game.running, " combattants=", Game.fighters.size())
	Game.leave("")
	await run(1.0)
	get_tree().quit()

func snap(n: String) -> void:
	RenderingServer.render_loop_enabled = true
	for i in 4: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [OS.get_environment("SHOTS"), n])
	RenderingServer.render_loop_enabled = false # images inutiles non dessinées entre deux captures

func shots() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var only := OS.get_environment("ONLY")
	Cfg.d = Cfg.DEF.duplicate(true)
	Cfg.apply()
	if only == "" or only == "ui":
		await get_tree().create_timer(0.6).timeout
		await snap("ui_home")
		ui.play(true)
		await get_tree().create_timer(0.3).timeout
		await snap("ui_play")
		ui.profile()
		await get_tree().create_timer(0.3).timeout
		await snap("ui_profile")
		for i in 4:
			ui.options(i)
			await get_tree().create_timer(0.3).timeout
			await snap("ui_opt%d" % i)
		ui.help()
		await get_tree().create_timer(0.3).timeout
		await snap("ui_help")
		ui.join()
		await get_tree().create_timer(0.3).timeout
		await snap("ui_join")
	if only == "" or only == "chars": await chars()
	if only == "skins": await skins()
	if only == "guns": await gun_views()
	if only == "tour": await tour()
	if only == "" or only == "maps":
		for k in D.MAPS.size():
			if OS.get_environment("MAP") != "" and OS.get_environment("MAP") != D.MAPS[k]: continue
			Game.host(conf([D.CTF, D.DOM, D.TDM, D.FFA, D.HILL, D.LMS, D.CTF, D.BOMB, D.CTF][k], D.MAPS[k], 8), false)
			ui.close()
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			var m = Game.me()
			await get_tree().create_timer(1.0).timeout
			await snap("map_%s_1" % D.MAPS[k])
			Game.freeze = 0.0
			for f in Game.fighters.values():
				if f.id != m.id and not Game.same_team(f.id, m.id) and f.alive:
					f.brain.tick(0.01)
			m.protect = 99.0
			m.select(2, true)
			await get_tree().create_timer(5.0).timeout
			m.protect = 99.0
			await snap("map_%s_2" % D.MAPS[k])
			var vc: Array = {"quai": [34, 17, 58], "bocal": [20, 9, 20], "marche": [17, 7.4, 31], "relais": [17, 6.8, 24], "usine": [-21, 9.5, 21], "frigo": [19, 8, 29], "plume": [38, 24, 50], "toits": [40, 26, 48], "skate": [20, 11, 28]}[D.MAPS[k]]
			var vcam := Camera3D.new()
			vcam.fov = 65
			Game.world.add_child(vcam)
			vcam.look_at_from_position(D.v3(vc), Vector3(-2, 0, -2))
			vcam.make_current()
			ui.get_parent().get_parent().get_child(0).hide()
			await get_tree().create_timer(0.2).timeout
			await snap("map_%s_3" % D.MAPS[k])
			# gros plan : des combattants en action, posés devant la caméra
			Game.freeze = 99.0
			var sp: Dictionary = Game.world.m.spawns[6]
			var o0 := D.v3(sp.p)
			var fwd := Basis(Vector3.UP, deg_to_rad(sp.yaw)) * Vector3.FORWARD
			var rt := fwd.cross(Vector3.UP)
			var n0 := 0
			for f in Game.fighters.values():
				if f.id == m.id or n0 >= 5: continue
				f.spawn(o0 + fwd * (3.2 + (n0 % 2) * 1.5) + rt * (n0 - 2) * 1.05, deg_to_rad(sp.yaw) + PI + [0.5, -0.6, 0.2, 0.9, -0.4][n0])
				f.set_physics_process(false)
				f.set_duck(n0 == 1)
				f.select([2, 5, 6, 4, 3][n0], true) if f.ammo.has([2, 5, 6, 4, 3][n0]) else null
				f.body.duck = 1.0 if n0 == 1 else 0.0
				for q in 30: f._anim(0.016)
				for q in 25: f.body.animate(n0 * 1.3, [0.0, 0.0, 1.0, 0.0, 1.0][n0], false, 0.0, Vector2(0, -1))
				n0 += 1
			m.view.visible = false
			m.set_process(false)
			vcam.fov = 58
			vcam.look_at_from_position(o0 + Vector3(0, 1.45, 0) - fwd * 0.4, o0 + fwd * 4.0 + Vector3(0, 0.95, 0))
			await get_tree().create_timer(0.2).timeout
			await snap("map_%s_4" % D.MAPS[k])
			ui.get_parent().get_parent().get_child(0).show()
	get_tree().quit()

## Les douze corps un par un, de près, sur trois côtés, arme en main
func skins() -> void:
	const L := preload("res://scripts/look.gd")
	ui.get_parent().get_parent().get_child(0).hide()
	Game.host(conf(D.FFA, "bocal", 1), false)
	ui.close()
	Game.freeze = 99.0
	var m = Game.me()
	m.view.visible = false
	m.set_process(false)
	var h := Node3D.new()
	Game.world.add_child(h)
	h.global_position = m.global_position
	var c := Camera3D.new()
	c.fov = 38
	h.add_child(c)
	c.make_current()
	var sun := OmniLight3D.new()
	sun.omni_range = 9
	sun.light_energy = 1.6
	c.add_child(sun)
	m.visible = false
	for i in 12:
		var b := L.body([i / 6, i % 6, i % 4, 0, 1], Cfg.TEAM_COL[i % 2])
		h.add_child(b)
		b.get_meta("hand").add_child(L.gun(1 + i % 9))
		for k in 4: b.animate(0.0, 0.0, false, 0.0)
		for v in 3:
			c.position = [Vector3(-1.6, 1.3, -2.4), Vector3(1.7, 1.3, -2.3), Vector3(0.9, 1.4, 2.7)][v]
			c.look_at(h.global_position + Vector3(0, 0.88, -0.1))
			await snap("skin%02d_%d" % [i, v])
		b.free()

func chars() -> void:
	const L := preload("res://scripts/look.gd")
	ui.hide()
	for c in ui.stage.get_children(): if c is Node3D: c.visible = c is DirectionalLight3D or c is Camera3D
	var h := Node3D.new()
	ui.stage.add_child(h)
	var fl := L.add(h, L.box(12, 0.1, 6), L.mat(Color("4a4660"), 0.8), Vector3(0, -0.05, 0))
	fl.name = "fl"
	var cam := get_viewport().get_camera_3d()
	cam.fov = 30
	var views := [[Vector3(0, 1.0, 6.6), PI - 0.45, 0.0], [Vector3(0, 1.0, 6.6), 0.35, 0.0], [Vector3(0, 1.0, 6.6), PI * 0.5, 1.0], [Vector3(-1.0, 1.58, 2.0), PI - 0.35, 0.0]]
	for v in 4:
		cam.position = views[v][0]
		cam.rotation = Vector3.ZERO
		for c in h.get_children(): if c.name != "fl": c.queue_free()
		for i in 6:
			var b := L.body([(i + (1 if v == 1 else 0)) % 2, i, [1, 3, 2, 0, 4, 1][i], [0, 1, 2, 3, 4, 3][i], [1, 2, 0, 3, 4, 5][i]], Cfg.TEAM_COL[i % 2])
			b.position = Vector3(-2.5 + i * 1.0, 0.0, 0) if v < 3 else Vector3(-1.95 + i * 0.62, 0, 0)
			b.rotation.y = views[v][1]
			h.add_child(b)
			b.get_meta("hand").add_child(L.gun([2, 6, 3, 5, 4, 7][i]))
			for k in 20: b.animate(i * 1.05, views[v][2], v == 2 and i == 5, 0.0, Vector2(0, -1))
		await get_tree().create_timer(0.3).timeout
		await snap("chars_%d" % v)
	for c in h.get_children(): c.queue_free()
	cam.position = Vector3(0, 1.25, 6.4)
	for i in 9:
		var g := L.gun(i + 1)
		g.scale = Vector3.ONE * 2.2
		g.position = Vector3(-1.7 + (i % 3) * 2.0, 2.05 - (i / 3) * 0.95, 0)
		g.rotation = Vector3(0.12, -PI * 0.38, 0)
		h.add_child(g)
	await get_tree().create_timer(0.3).timeout
	await snap("guns")

func press(b: int) -> void:
	for on in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = b as JoyButton
		e.pressed = on
		Input.parse_input_event(e)
		await run(0.12)

func pad_test() -> void:
	# parcours complet à la manette, sans toucher la souris ni le clavier
	await run(0.5)
	await press(JOY_BUTTON_DPAD_DOWN)
	await press(JOY_BUTTON_DPAD_UP)
	print("PAD focus=", get_viewport().gui_get_focus_owner().text)
	await press(JOY_BUTTON_A)
	print("PAD page=", ui.page)
	await press(JOY_BUTTON_DPAD_DOWN)
	var m0: int = Cfg.d.host.mode
	await press(JOY_BUTTON_DPAD_RIGHT)
	await run(0.2)
	print("PAD mode ", m0, " -> ", Cfg.d.host.mode, " focus=", get_viewport().gui_get_focus_owner().text)
	await press(JOY_BUTTON_DPAD_LEFT)
	await press(JOY_BUTTON_B)
	print("PAD retour=", ui.page)
	for i in 4: await press(JOY_BUTTON_DPAD_DOWN)
	await press(JOY_BUTTON_A)
	await press(JOY_BUTTON_DPAD_RIGHT)
	await press(JOY_BUTTON_A)
	print("PAD reglages=", ui.page, " onglet=", ui.tab)
	await press(JOY_BUTTON_B)
	await press(JOY_BUTTON_A)
	await press(JOY_BUTTON_A)
	await run(4.0)
	print("PAD en jeu=", Game.running)
	Game.testing = false
	var p0: Vector3 = Game.me().global_position
	await press(JOY_BUTTON_A)
	var e := InputEventJoypadMotion.new()
	e.axis = JOY_AXIS_TRIGGER_RIGHT
	e.axis_value = 1.0
	Input.parse_input_event(e)
	var a0: int = Game.me().ammo.get(2, 0)
	await run(1.0)
	print("PAD saut=", Game.me().global_position.y != p0.y, " munitions ", a0, " -> ", Game.me().ammo.get(2, 0))
	e = e.duplicate()
	e.axis_value = 0.0
	Input.parse_input_event(e)
	await press(JOY_BUTTON_START)
	print("PAD pause=", ui.page, " menu=", Game.menu_open)
	await press(JOY_BUTTON_START)
	print("PAD reprise=", ui.page == "")
	await press(JOY_BUTTON_START)
	for i in 2: await press(JOY_BUTTON_DPAD_DOWN)
	await press(JOY_BUTTON_A)
	print("PAD quitte -> ", ui.page, " en jeu=", Game.running)
	get_tree().quit()

## Fait vraiment sauter un joueur sur chaque objet de chaque carte (double saut), puis teste accroupi et glissade.
func jump_test() -> void:
	await run(0.3)
	var ko := 0
	var n := 0
	for k in D.MAPS:
		Game.host(conf(D.FFA, k, 1), false)
		Game.freeze = 0.0
		await run(0.2)
		var f = Game.me()
		f.set_physics_process(false)
		var W = Game.world
		for b in W.m.boxes:
			if not b.c.begins_with("p:") or b.c == "p:pilier": continue
			var top: float = b.p[1] + b.s[1] * 0.5
			var bot: float = b.p[1] - b.s[1] * 0.5
			var ok := false
			var cen := Vector3(b.p[0], top, b.p[2])
			for q in 16:
				var a := q * TAU / 16.0
				var d := Vector3(cos(a), 0, sin(a))
				var ext: float = minf(b.s[0] * 0.5 / maxf(absf(d.x), 0.001), b.s[2] * 0.5 / maxf(absf(d.z), 0.001))
				f.global_position = Vector3(cen.x, bot + 0.05, cen.z) + d * (ext + 1.3)
				f.velocity = Vector3.ZERO
				f.jumps = 0
				f.air_t = 0.0
				f.pad_cd = 99.0
				f.wish = Vector3.ZERO
				for i in 4: await _step(f)
				if not f.is_on_floor(): continue
				for i in int(1600.0 / W.grav):
					var tc: Vector3 = (cen - f.global_position) * Vector3(1, 0, 1)
					# on monte d'abord, puis on avance vers le dessus de l'objet et on s'y arrête
					f.wish = (tc * 2.5 - f.velocity * Vector3(0.12, 0, 0.12)).limit_length(1.0) if f.global_position.y > top - 0.9 or top - bot < 1.4 else Vector3.ZERO
					f.want_jump = i == 1 or i == int(8.0 / W.grav * 60.0)
					f.pad_cd = 99.0
					await _step(f)
					if i > 20 and f.is_on_floor() and f.global_position.y > top - 0.1: ok = true; break
				if ok: break
			n += 1
			if not ok:
				ko += 1
				print("SAUT RATE ", k, " ", b.c, " ", b.p, " haut=", b.s[1])
	print("SAUTS testes=", n, " rates=", ko)
	Game.host(conf(D.FFA, "marche", 1), false)
	Game.freeze = 0.0
	await run(0.2)
	var f = Game.me()
	f.set_physics_process(false)
	f.global_position = Vector3(-17, 0.05, 20)
	f.wish = Vector3(0, 0, -1)
	for i in 40: await _step(f)
	var z0: float = f.global_position.z
	f.want_duck = true
	var vmax := 0.0
	for i in 40:
		await _step(f)
		vmax = maxf(vmax, f.velocity.length())
	print("GLISSADE vmax=%.1f distance=%.1f hauteur=%.2f" % [vmax, z0 - f.global_position.z, f.height()])
	for i in 60: await _step(f)
	print("ACCROUPI vitesse=%.1f" % f.velocity.length())
	f.want_duck = false
	await _step(f)
	print("DEBOUT hauteur=%.2f" % f.height())
	get_tree().quit()
func _step(f) -> void:
	await get_tree().physics_frame
	f.move(1.0 / 60.0)
	f.want_jump = false

func _box_wait() -> void:
	for i in 200:
		await get_tree().create_timer(0.1).timeout
		if Game.box.state != 1: break
func box_test() -> void:
	Game.host(conf(D.TDM, "relais", 4), true)
	print("BOX en jeu tout de suite=", Game.running, " etat=", Game.box.state)
	await _box_wait()
	print("BOX etat=", Game.box.state, " | ", Game.box.text("IPLOCALE"))
	ui.pause()
	Game.leave("")
	await get_tree().create_timer(2.0).timeout
	print("BOX apres depart etat=", Game.box.state, " ouvert=", Game.box._mapped)
	Game.host(conf(D.TDM, "relais", 4), true)
	await get_tree().create_timer(0.2).timeout
	Game.leave("")
	Game.host(conf(D.TDM, "relais", 4), true)
	await _box_wait()
	print("BOX relance etat=", Game.box.state, " ouvert=", Game.box._mapped)
	get_tree().quit()

## Chaque arme vue par le joueur, et tenue vue de près sur les côtés
func gun_views() -> void:
	const L := preload("res://scripts/look.gd")
	Game.host(conf(D.FFA, "bocal", 1), false)
	ui.close()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Game.freeze = 99.0
	var m = Game.me()
	m.global_position = Vector3(-3, 0.05, 13)
	m.yaw = 0.0
	ui.get_parent().get_parent().get_child(0).hide()
	for w in range(1, 10):
		m.ammo[w] = 9
		m.select(w, true)
		m.cam.make_current()
		await get_tree().create_timer(0.7).timeout
		await snap("fp_%d" % w)
	var h := Node3D.new()
	Game.world.add_child(h)
	h.position = Vector3(0, 0, 11)
	var c := Camera3D.new()
	c.fov = 30
	h.add_child(c)
	c.make_current()
	m.view.visible = false
	m.set_process(false)
	for v in 2:
		for w in range(1, 10):
			for q in h.get_children(): if q != c: q.free()
			var b := L.body([w % 2, [0, 2, 5][w % 3], 1, 0, 1], Cfg.TEAM_COL[0])
			h.add_child(b)
			b.get_meta("hand").add_child(L.gun(w))
			for k in 4: b.animate(0.0, 0.0, false, 0.0)
			var t: Vector3 = b.get_meta("hand").position + Vector3(0, 0, -0.1)
			c.position = t + [Vector3(-1.5, 0.35, -0.8), Vector3(1.5, -0.1, -0.9)][v]
			c.look_at(h.position + t)
			await snap("side%d_%d" % [v, w])

## Tour de carte à hauteur de joueur, plus chaque type d'objet vu de près sur deux faces
func tour() -> void:
	const L := preload("res://scripts/look.gd")
	ui.get_parent().get_parent().get_child(0).hide()
	for k in D.MAPS:
		if OS.get_environment("MAP") != "" and OS.get_environment("MAP") != k: continue
		Game.host(conf(D.FFA, k, 1), false)
		ui.close()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		Game.freeze = 99.0
		var m = Game.me()
		m.view.visible = false
		m.set_process(false)
		m.set_physics_process(false)
		var c := Camera3D.new()
		c.fov = 62
		Game.world.add_child(c)
		c.make_current()
		var ss = c.get_world_3d().direct_space_state
		await get_tree().physics_frame
		var seen := {}
		for b in Game.world.m.boxes:
			if not b.c.begins_with("p:") and not (b.c in ["t0"] and b.s[1] < 1.5): continue
			if seen.has(b.c) or b.p[2] < 0: continue
			seen[b.c] = true
			var o := D.v3(b.p)
			var n := 0
			for a in [35, 215, 125, 305, 80, 260]:
				if n >= 2: break
				var d := Vector3(sin(deg_to_rad(a)), 0, cos(deg_to_rad(a)))
				var e: float = maxf(b.s[0], b.s[2]) * 0.5 + 1.6
				var from := Vector3(o.x, o.y - b.s[1] * 0.5 + 1.6, o.z) + d * e
				var q := PhysicsRayQueryParameters3D.create(from, o, 1)
				var h: Dictionary = ss.intersect_ray(q)
				if h.is_empty() or h.position.distance_to(o) > e: continue
				var sp := PhysicsPointQueryParameters3D.new()
				sp.position = from
				if not ss.intersect_point(sp, 1).is_empty(): continue
				c.position = from
				c.look_at(Vector3(o.x, o.y, o.z))
				await snap("obj_%s_%s_%d" % [k, b.c.replace("p:", ""), n])
				n += 1
		# points de vue répartis, regard vers l'espace le plus dégagé puis vers le mur le plus proche
		seed(3)
		var pts := []
		for t in 400:
			var p: Vector3 = Game.world.astar.get_point_position(randi() % Game.world.astar.get_point_count())
			if pts.all(func(z): return z.distance_to(p) > 11.0): pts.append(p)
			if pts.size() >= 7: break
		if OS.get_environment("CAM") != "":          # CAM="x,y,z,vx,vy,vz;…" : vues choisies
			for q in OS.get_environment("CAM").split(";"):
				var f := q.split_floats(",")
				c.global_position = Vector3(f[0], f[1], f[2])
				c.look_at(Vector3(f[3], f[4], f[5]))
				await snap("cam_%s_%s" % [k, q.md5_text().left(4)])
			continue
		for i in pts.size():
			c.position = pts[i] + Vector3(0, 1.62, 0)
			var best := 0.0
			var near := 99.0
			var dirs := [Vector3.FORWARD, Vector3.FORWARD]
			for a in 16:
				var d := Vector3.FORWARD.rotated(Vector3.UP, a * TAU / 16.0)
				var h: Dictionary = ss.intersect_ray(PhysicsRayQueryParameters3D.create(c.position, c.position + d * 60.0, 1))
				var l: float = 60.0 if h.is_empty() else c.position.distance_to(h.position)
				if l > best: best = l; dirs[0] = d
				if l < near and l > 2.2: near = l; dirs[1] = d
			for j in 2:
				c.look_at(c.position + dirs[j])
				await snap("vue_%s_%d%s" % [k, i, "ab"[j]])
