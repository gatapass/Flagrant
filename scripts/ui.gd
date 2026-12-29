extends Control
## Menus : souris, clavier et manette.
const D := preload("res://scripts/data.gd")
const T := preload("res://scripts/theme.gd")
const L := preload("res://scripts/look.gd")
var page := ""
var root: Control
var stage: Node3D
var model: Node3D
var back := Callable()
var waiting = null
var spin := 0.0
var turn := 0.0
var first: Control
var tab := 0
var in_game := false
var box_lbl: Label

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = T.make()
	Game.started.connect(func(): stage_off(); close())
	Game.ended.connect(func(m):
		in_game = false
		stage_on()
		home()
		if m != "": message(m))
	Input.joy_connection_changed.connect(func(_a, _b): if page == "Touches": options(3))
	Game.box.changed.connect(func(): if page == "Pause" and is_instance_valid(box_lbl): box_lbl.text = Game.box.text(lan_ip()))
	stage_on()
	home()

# ---------- scène de fond avec le personnage
func stage_on() -> void:
	if stage: return
	Sfx.song("menu")
	stage = Node3D.new()
	Game.add_child(stage)
	var w := preload("res://scripts/world.gd").new()
	stage.add_child(w)
	w.build_menu()
	for a in [[Vector3(-1.2, 2.2, 1.6), "ff4fb0"], [Vector3(4.2, 1.8, 1.4), "2fe6ff"], [Vector3(1.0, 2.6, 2.6), "ffe6cc"]]:
		var o := OmniLight3D.new()
		o.position = a[0]
		o.light_color = Color(a[1])
		o.light_energy = 1.3
		o.omni_range = 5.0
		o.light_cull_mask = 2
		stage.add_child(o)
	var cam := Camera3D.new()
	cam.position = Vector3(0.05, 1.32, 3.9)
	cam.rotation_degrees = Vector3(-1.5, 0, 0)
	cam.fov = 46
	stage.add_child(cam)
	cam.make_current()
	refresh_model()

func stage_off() -> void:
	in_game = true
	if stage: stage.queue_free()
	stage = null
	model = null

func refresh_model() -> void:
	if stage == null: return
	if model: model.queue_free()
	model = L.body(Cfg.d.look, T.ORANGE)
	var g := L.gun([2, 5, 6, 8, 3][randi() % 5])
	model.position = Vector3(1.55, 0.16, 0)
	stage.add_child(model)
	model.get_meta("hand").add_child(g)

func _process(dt: float) -> void:
	if stage:
		spin += dt
		if page == "Profil":
			for i in Input.get_connected_joypads():
				var a := Input.get_joy_axis(i, JOY_AXIS_RIGHT_X)
				if absf(a) > 0.2: turn += a * dt * 3.0
		if model:
			model.rotation.y = PI - 0.45 + sin(spin * 0.5) * 0.25 + turn
			L.animate(model, 0.0, 0.0, false, sin(spin * 0.8) * 0.06)

# ---------- briques
func clear(p: String) -> void:
	page = p
	if root: root.queue_free()
	root = Control.new()
	add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	first = null
	show()
	Game.menu_open = Game.running
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func close() -> void:
	page = ""
	if root: root.queue_free()
	root = null
	hide()
	Game.menu_open = false
	if not Game.testing: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func dim() -> void:
	if not Game.running: return
	var r := ColorRect.new()
	r.color = Color(0.05, 0.05, 0.13, 0.62)
	root.add_child(r)
	r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func text(p: Control, s: String, sz := 22, c := T.PAPER, bold := false) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", sz)
	l.add_theme_color_override("font_color", c)
	if bold: l.add_theme_font_override("font", load("res://assets/Poppins-Bold.ttf"))
	p.add_child(l)
	return l

func btn(p: Control, s: String, cb: Callable, main := false) -> Button:
	var b := Button.new()
	b.text = s
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size.y = 58 if main else 46
	b.add_theme_font_size_override("font_size", 27 if main else 21)
	b.pressed.connect(func(): Sfx.play("ok", -6.0); cb.call())
	b.focus_entered.connect(func(): Sfx.play("ui", -12.0))
	b.mouse_entered.connect(func(): if not Cfg.pad_used: b.grab_focus())
	p.add_child(b)
	if first == null: first = b
	return b

func panel(title: String, w: float, x := 70.0) -> VBoxContainer:
	var pc := PanelContainer.new()
	pc.position = Vector2(x, 34)
	pc.custom_minimum_size = Vector2(w, 0)
	root.add_child(pc)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	pc.add_child(v)
	if title != "": text(v, title, 38, T.ORANGE, true)
	return v

## Ligne à choix : gauche/droite (clavier, manette) ou clic
func choice(p: Control, name: String, opts: Array, cur: int, cb: Callable) -> Button:
	var h := HBoxContainer.new()
	p.add_child(h)
	var l := text(h, name, 20)
	l.custom_minimum_size.x = 350
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var b := Button.new()
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.custom_minimum_size = Vector2(320, 44)
	b.add_theme_font_size_override("font_size", 20)
	b.clip_text = true
	h.add_child(b)
	b.set_meta("i", clampi(cur, 0, opts.size() - 1))
	var up := func(dv: int):
		var i: int = posmod(b.get_meta("i") + dv, opts.size())
		b.set_meta("i", i)
		b.text = "‹   %s   ›" % opts[i]
		if dv != 0:
			Sfx.play("ui", -6.0)
			cb.call(i)
	up.call(0)
	b.gui_input.connect(func(e: InputEvent):
		if e.is_action_pressed("ui_left", true): up.call(-1); b.accept_event()
		elif e.is_action_pressed("ui_right", true): up.call(1); b.accept_event()
		elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			up.call(-1 if e.position.x < b.size.x * 0.35 else 1)
			b.grab_focus()
			b.accept_event()
		elif e.is_action_pressed("ui_accept"): up.call(1); b.accept_event())
	b.focus_entered.connect(func(): Sfx.play("ui", -12.0))
	if first == null: first = b
	return b

func slider(p: Control, name: String, lo: float, hi: float, st: float, key: String, fmt: String) -> void:
	var n := int(round((hi - lo) / st)) + 1
	var o := []
	for i in n:
		var v := lo + i * st
		o.append(fmt % (v * 100.0 if fmt.contains("%%") else v))
	choice(p, name, o, int(round((Cfg.d[key] - lo) / st)), func(i):
		Cfg.d[key] = lo + i * st
		Cfg.apply()
		Cfg.save())
func toggle(p: Control, name: String, key: String) -> void:
	choice(p, name, ["Non", "Oui"], int(Cfg.d[key]), func(i):
		Cfg.d[key] = i == 1
		Cfg.apply()
		Cfg.save())
func pickopt(p: Control, name: String, opts: Array, key: String, vals = null) -> void:
	choice(p, name, opts, vals.find(Cfg.d[key]) if vals else Cfg.d[key], func(i):
		Cfg.d[key] = vals[i] if vals else i
		Cfg.apply()
		Cfg.save())

func ready_focus(b: Callable) -> void:
	back = b
	var f := first
	if f: (func(): if is_instance_valid(f) and f.is_inside_tree(): f.grab_focus()).call_deferred()

func message(m: String) -> void:
	clear("Message")
	dim()
	var v := panel("Oups", 760)
	var l := text(v, m, 24)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 700
	btn(v, "OK", home, true)
	ready_focus(home)

# ---------- pages
func home() -> void:
	clear("Accueil")
	var v := VBoxContainer.new()
	v.position = Vector2(90, 90)
	v.custom_minimum_size.x = 430
	v.add_theme_constant_override("separation", 12)
	root.add_child(v)
	var t := text(v, "FLAGRANT", 116, Color("fff3fb"))
	t.add_theme_font_override("font", load("res://assets/ArchivoBlack.ttf"))
	t.add_theme_color_override("font_outline_color", Color("ff2fa0"))
	t.add_theme_constant_override("outline_size", 14)
	t.add_theme_color_override("font_shadow_color", Color("18e0e0"))
	t.add_theme_constant_override("shadow_offset_x", 7)
	t.add_theme_constant_override("shadow_offset_y", 7)
	t.add_theme_constant_override("shadow_outline_size", 14)
	var bars := HBoxContainer.new()
	v.add_child(bars)
	for c in [Color("ff2fa0"), T.ORANGE, Color("ffe135"), T.TEAL, Color("8a4dff")]:
		var r := ColorRect.new()
		r.color = c
		r.custom_minimum_size = Vector2(84, 8)
		bars.add_child(r)
	var sl := text(v, "Attrape le drapeau. Et cours.", 26, Color.WHITE, true)
	sl.add_theme_color_override("font_outline_color", Color("2a0f52"))
	sl.add_theme_constant_override("outline_size", 12)
	var sp := Control.new()
	sp.custom_minimum_size.y = 26
	v.add_child(sp)
	btn(v, "Jouer", play.bind(false), true)
	btn(v, "Héberger pour les copains", play.bind(true), true)
	btn(v, "Rejoindre une partie", join, true)
	btn(v, "Mon personnage", profile, true)
	btn(v, "Réglages", options.bind(0), true)
	btn(v, "Comment jouer", help, true)
	btn(v, "Quitter", func(): get_tree().quit(), true)
	var vl := text(root, "Version " + Cfg.VERSION, 16, Color.WHITE)
	vl.add_theme_color_override("font_outline_color", Color("2a0f52"))
	vl.add_theme_constant_override("outline_size", 8)
	vl.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT, Control.PRESET_MODE_MINSIZE, 24)
	ready_focus(Callable())

func play(net: bool) -> void:
	clear("Partie")
	var h: Dictionary = Cfg.d.host
	var v := panel("Héberger une partie" if net else "Nouvelle partie", 760)
	v.add_theme_constant_override("separation", 5)
	var go := btn(v, "C'est parti !", func(): launch(net), true)
	go.add_theme_stylebox_override("normal", T.sb(T.ORANGE))
	go.add_theme_color_override("font_color", T.INK)
	go.add_theme_color_override("font_focus_color", T.INK)
	go.add_theme_stylebox_override("focus", T.sb(Color(0, 0, 0, 0), 14, 4, T.PAPER))
	choice(v, "Mode", D.MODES.map(func(m): return m.n), h.mode, func(i): h.mode = i; Cfg.save(); play(net); (func(): _focus_choice(0)).call_deferred())
	var d := text(v, D.MODES[h.mode].d, 17, Color(1, 1, 1, 0.7))
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var md := Label.new()
	choice(v, "Carte", D.MAPS.map(func(k): return D.map(k).name), h.map, func(i): h.map = i; Cfg.save(); md.text = D.map(D.MAPS[i]).env.desc)
	md.text = D.map(D.MAPS[h.map]).env.desc
	md.add_theme_font_size_override("font_size", 17)
	md.modulate.a = 0.7
	v.add_child(md)
	var lim: Array = D.MODES[h.mode].lim
	choice(v, "Objectif", lim.map(func(x): return "%d %s" % [x, D.MODES[h.mode].u]), h.limit, func(i): h.limit = i; Cfg.save())
	if h.mode != D.BOMB:
		var tv := [5, 10, 15, 20]
		choice(v, "Durée", tv.map(func(x): return "%d minutes" % x), tv.find(h.time), func(i): h.time = tv[i]; Cfg.save())
	var sz := range(0, 12)
	choice(v, "Nombre de bots", sz.map(func(x): return "Aucun bot" if x == 0 else str(x)), h.bots, func(i): h.bots = i; Cfg.save())
	choice(v, "Difficulté des bots", D.SKILLS, h.skill, func(i): h.skill = i; Cfg.save())
	if net: choice(v, "Quand un copain arrive", ["Les bots restent", "Il remplace un bot"], h.swap, func(i): h.swap = i; Cfg.save())
	choice(v, "Instagib : un tir, un mort", ["Non", "Oui"], int(h.insta), func(i): h.insta = i == 1; Cfg.save())
	if net: choice(v, "Ouvrir le port tout seul", ["Non", "Oui"], int(h.upnp), func(i): h.upnp = i == 1; Cfg.save(); play(net); (func(): _focus_choice(8 if h.mode != D.BOMB else 7)).call_deferred())
	btn(v, "Règles avancées…", advanced.bind(net))
	if net:
		var t := text(v, ("Au lancement, le jeu demande à ta box d'ouvrir le port %d (UDP). L'adresse à donner sera dans le menu Pause.\nSur le même réseau, tes copains tapent %s." if h.upnp else "Port à ouvrir sur ta box : %d en UDP (pas TCP), vers ce PC : %s.") % [Cfg.PORT, lan_ip()], 17, Color("8ff0ea"))
		t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	btn(v, "Retour", home)
	ready_focus(home)

func advanced(net: bool) -> void:
	clear("Règles")
	var h: Dictionary = Cfg.d.host
	var v := panel("Règles avancées", 760)
	choice(v, "Carte suivante", ["Rejouer la même", "Changer de carte"], int(h.rotate), func(i): h.rotate = i == 1; Cfg.save())
	choice(v, "Vitesse des joueurs", ["Tranquille", "Normale", "Rapide", "Survoltée"], h.speed, func(i): h.speed = i; Cfg.save())
	choice(v, "Gravité", ["Légère", "Normale", "Lourde"], h.gravity, func(i): h.gravity = i; Cfg.save())
	choice(v, "Retour en jeu", ["1 seconde", "2,5 secondes", "5 secondes", "8 secondes"], h.respawn, func(i): h.respawn = i; Cfg.save())
	choice(v, "Armes et bonus au sol", ["Non", "Oui"], int(h.pickups), func(i): h.pickups = i == 1; Cfg.save())
	choice(v, "Tirs entre coéquipiers", ["Sans effet", "Demi-dégâts"], int(h.ff), func(i): h.ff = i == 1; Cfg.save())
	text(v, "Gravité lourde : on saute moins haut, certaines hauteurs ne se prennent plus que par les rampes.", 16, Color(1, 1, 1, 0.6)).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	btn(v, "Remettre les règles d'origine", func():
		for k in ["speed", "gravity", "respawn", "pickups", "ff"]: h[k] = Cfg.DEF.host[k]
		Cfg.save()
		advanced(net))
	btn(v, "Retour", play.bind(net))
	ready_focus(play.bind(net))

func _focus_choice(n: int) -> void:
	var l := root.find_children("*", "Button", true, false).filter(func(b): return b.has_meta("i") and not b.is_queued_for_deletion())
	if l.size() > n: l[n].grab_focus()

func lan_ip() -> String:
	for z in ["192.168.", "10.", "172."]:
		for a in IP.get_local_addresses():
			if a.begins_with(z): return a
	return "127.0.0.1"

func launch(net: bool) -> void:
	var h: Dictionary = Cfg.d.host
	var e := Game.host({"mode": h.mode, "map": D.MAPS[h.map], "bots": h.bots, "swap": h.swap == 1, "speed": [0.8, 1.0, 1.2, 1.4][h.speed], "grav": [0.6, 1.0, 1.25][h.gravity], "respawn": [1.0, 2.6, 5.0, 8.0][h.respawn], "pickups": h.pickups, "ff": h.ff, "skill": h.skill, "goal": D.MODES[h.mode].lim[h.limit], "time": h.time * 60.0, "insta": h.insta, "rotate": h.rotate}, net)
	if e != "": message(e)

func join() -> void:
	clear("Rejoindre")
	var v := panel("Rejoindre une partie", 640)
	text(v, "Adresse IP de l'hôte", 20)
	var le := LineEdit.new()
	le.text = Cfg.d.last_ip
	le.placeholder_text = "ex. 82.64.12.34"
	le.custom_minimum_size.y = 50
	v.add_child(le)
	first = le
	var st := Label.new()
	var go := func():
		Cfg.d.last_ip = le.text
		Cfg.save()
		var e := Game.join(le.text)
		st.text = e if e != "" else "Connexion en cours…"
	le.text_submitted.connect(func(_t): go.call())
	btn(v, "Se connecter", go, true)
	text(v, "À la manette : la croix directionnelle tape les chiffres ci-dessous", 16, Color(1, 1, 1, 0.6))
	var g := GridContainer.new()
	g.columns = 6
	v.add_child(g)
	for k in "123456789.0":
		btn(g, k, func(): le.text += k).custom_minimum_size.x = 62
	btn(g, "⌫", func(): le.text = le.text.left(-1)).custom_minimum_size.x = 62
	v.add_child(st)
	var bk := func(): Game.leave("", true); home()
	btn(v, "Retour", bk)
	ready_focus(bk)

func profile() -> void:
	clear("Profil")
	var v := panel("Mon personnage", 700)
	text(v, "Pseudo", 20)
	var le := LineEdit.new()
	le.text = Cfg.d.name
	le.max_length = 16
	le.custom_minimum_size.y = 46
	le.text_changed.connect(func(t): Cfg.d.name = t.strip_edges() if t.strip_edges() != "" else "Joueur"; Cfg.save())
	v.add_child(le)
	var names := [["Silhouette", L.GENDER], ["Tenue", L.OUTFIT], ["Peau", L.SKIN], ["Coiffure", L.HAIR], ["Couleur des cheveux", L.HAIRC]]
	for i in 5:
		choice(v, names[i][0], names[i][1], Cfg.d.look[i], func(x): Cfg.d.look[i] = x; Cfg.save(); refresh_model())
	btn(v, "Au hasard", func():
		Cfg.d.look = [randi() % 2, randi() % 6, randi() % 6, randi() % 6, randi() % 6]
		Cfg.save()
		profile()
		refresh_model())
	text(v, "La couleur de la tenue suit ton équipe pendant la partie.", 16, Color(1, 1, 1, 0.6))
	btn(v, "Tourner", func(): turn += 0.8)
	btn(v, "Retour", func(): turn = 0.0; home())
	ready_focus(func(): turn = 0.0; home())

func options(t: int) -> void:
	tab = t
	clear("Touches" if t == 3 else "Réglages")
	dim()
	var v := panel("Réglages", 820)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	v.add_child(h)
	for i in 4:
		var b := btn(h, ["Jeu", "Image", "Son", "Touches"][i], options.bind(i))
		if i == t: b.add_theme_stylebox_override("normal", T.sb(Color(T.TEAL, 0.55)))
		if i == t: first = b
	match t:
		0:
			slider(v, "Champ de vision", 70, 120, 5, "fov", "%d°")
			slider(v, "Sensibilité souris", 0.1, 4.0, 0.1, "sens", "%.1f")
			slider(v, "Sensibilité manette", 0.3, 2.5, 0.1, "pad_sens", "%.1f")
			toggle(v, "Inverser haut / bas", "invert")
			toggle(v, "Aide à la visée (manette)", "assist")
			toggle(v, "Vibrations", "rumble")
			pickopt(v, "Se baisser", ["Maintenir la touche", "Appuyer une fois"], "duck_toggle", [false, true])
			toggle(v, "Secousses de l'écran", "shake")
			toggle(v, "Pseudos au-dessus des amis", "names")
			pickopt(v, "Viseur", ["Croix", "Cercle", "Point"], "cross")
			pickopt(v, "Couleur du viseur", ["Blanc", "Jaune", "Vert", "Rose", "Rouge"], "cross_col")
		1:
			pickopt(v, "Affichage", ["Fenêtre", "Plein écran", "Plein écran exclusif"], "window")
			pickopt(v, "Qualité", ["Basse", "Moyenne", "Haute", "Ultra"], "quality")
			slider(v, "Finesse du rendu 3D", 0.5, 1.0, 0.1, "scale", "%d %%")
			toggle(v, "Synchro verticale", "vsync")
			pickopt(v, "Images par seconde max", ["Sans limite", "60", "120", "144", "165", "240"], "fps_cap", [0, 60, 120, 144, 165, 240])
			toggle(v, "Afficher les images/s", "show_fps")
		2:
			slider(v, "Volume général", 0.0, 1.0, 0.05, "vol", "%d %%")
			slider(v, "Effets", 0.0, 1.0, 0.05, "vol_sfx", "%d %%")
			slider(v, "Musique", 0.0, 1.0, 0.05, "vol_music", "%d %%")
		3:
			text(v, "Choisis une case puis appuie sur la nouvelle touche. À gauche clavier/souris, à droite manette (%s)." % ["Xbox", "PlayStation", "Switch"][Cfg.pad_style()], 16, Color(1, 1, 1, 0.7))
			var sc := ScrollContainer.new()
			sc.custom_minimum_size = Vector2(760, 480)
			sc.follow_focus = true
			sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
			v.add_child(sc)
			var g := GridContainer.new()
			g.columns = 3
			g.add_theme_constant_override("h_separation", 10)
			sc.add_child(g)
			for a in Cfg.ACTIONS:
				text(g, Cfg.ACTIONS[a][0], 18).custom_minimum_size.x = 330
				for i in 2:
					var b := btn(g, Cfg.label(Cfg.binds[a][i], i == 1), Callable(self, "_noop"))
					b.custom_minimum_size = Vector2(195, 40)
					b.disabled = i == 1 and Cfg.binds[a][1] < 0
					b.focus_mode = Control.FOCUS_NONE if b.disabled else Control.FOCUS_ALL
					b.pressed.connect(func(): b.text = "…"; waiting = [a, i, b, Time.get_ticks_msec()])
			btn(v, "Remettre les touches d'origine", func():
				for a in Cfg.ACTIONS: Cfg.binds[a] = [Cfg.ACTIONS[a][1], Cfg.ACTIONS[a][2]]
				Cfg.apply_binds()
				Cfg.save()
				options(3))
	var bk := pause if in_game else home
	btn(v, "Retour", bk)
	ready_focus(bk)
func _noop() -> void: pass

func help() -> void:
	clear("Aide")
	var v := panel("Comment jouer", 900)
	for s in [
		["Bouger", "%s saute, et une deuxième fois en l'air pour le double saut. %s fait une esquive éclair. %s te baisse ; en pleine course, tu glisses. Les ronds lumineux te propulsent." % [Cfg.hint("jump"), Cfg.hint("dash"), Cfg.hint("duck")]],
		["Viser", "Dans la tête : dégâts doublés. Dans les jambes : 40 % de moins."],
		["S'équiper", "Les armes, la santé (rose) et le bouclier (bleu) réapparaissent toujours au même endroit."]]:
		var l := text(v, s[0] + " — " + s[1], 19)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = 840
	text(v, "Les armes", 24, T.TEAL, true)
	for w in range(1, 10): text(v, "%d. %s — %s" % [w, D.W[w].n, D.W[w].desc], 18, Color(D.W[w].col).lerp(Color.WHITE, 0.35))
	btn(v, "Retour", home)
	ready_focus(home)

func pause() -> void:
	clear("Pause")
	dim()
	var v := panel("Pause", 680)
	btn(v, "Reprendre", close, true)
	btn(v, "Réglages", options.bind(0), true)
	btn(v, "Quitter la partie", func(): Game.leave(""), true)
	if multiplayer.is_server():
		choice(v, "Bots", range(0, 12).map(func(x): return str(x)), Game.conf.bots, func(i): Game.set_bots(i, Game.conf.skill))
		choice(v, "Difficulté", D.SKILLS, Game.conf.skill, func(i): Game.set_bots(Game.conf.bots, i))
	text(v, "Le jeu continue derrière.", 16, Color(1, 1, 1, 0.6))
	if Game.online and multiplayer.is_server():
		box_lbl = text(v, Game.box.text(lan_ip()), 18, Color("8ff0ea"))
		box_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		box_lbl.custom_minimum_size.x = 620
		btn(v, "Copier l'adresse", func(): DisplayServer.clipboard_set(Game.box.ip if Game.box.state == 2 else lan_ip()))
		btn(v, "Réessayer d'ouvrir le port", func(): Game.box.ask(true))
	ready_focus(close)

func _input(e: InputEvent) -> void:
	if waiting != null:
		if Time.get_ticks_msec() - waiting[3] < 180: return
		var code := -1
		var pad: bool = waiting[1] == 1
		if e is InputEventKey and e.pressed and e.physical_keycode == KEY_ESCAPE:
			waiting = null
			get_viewport().set_input_as_handled()
			options(3)
			return
		if pad:
			if e is InputEventJoypadButton and e.pressed: code = e.button_index
			elif e is InputEventJoypadMotion and e.axis_value > 0.6 and e.axis >= 4: code = 100 + e.axis
		else:
			if e is InputEventKey and e.pressed: code = e.physical_keycode
			elif e is InputEventMouseButton and e.pressed: code = 1000 + e.button_index
		if code >= 0:
			# échange si la touche sert déjà ailleurs
			for a in Cfg.binds:
				if Cfg.binds[a][waiting[1]] == code: Cfg.binds[a][waiting[1]] = Cfg.binds[waiting[0]][waiting[1]]
			Cfg.binds[waiting[0]][waiting[1]] = code
			waiting = null
			Cfg.apply_binds()
			Cfg.save()
			get_viewport().set_input_as_handled()
			options(3)
		return
	if e.is_action_pressed("pause") or (e.is_action_pressed("ui_cancel") and page != "" and not (e is InputEventKey and e.physical_keycode == KEY_BACKSPACE)):
		if page == "" and Game.running and e.is_action_pressed("pause"): pause()
		elif page != "" and back.is_valid(): Sfx.play("ui"); back.call()
		get_viewport().set_input_as_handled()
	elif page == "" and Game.running and e.is_action_pressed("fire"):
		var m = Game.me()
		if m and not m.alive: Game.spec_next()
	elif page != "" and (e is InputEventJoypadButton or e is InputEventKey) and e.is_pressed() and get_viewport().gui_get_focus_owner() == null and first and is_instance_valid(first): first.grab_focus()
