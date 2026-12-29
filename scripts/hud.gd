extends Control
## Affichage en jeu, entièrement dessiné.
const D := preload("res://scripts/data.gd")
const T := preload("res://scripts/theme.gd")
var bold: Font = load("res://assets/Poppins-Bold.ttf")
var med: Font = load("res://assets/Poppins-Medium.ttf")
var feeds := []
var notes := []
var big := {"t": 0.0, "x": "", "c": Color.WHITE}
var hit_t := 0.0
var hit_kill := false
var hit_head := false
var hurts := []
var count := 0
var box_t := -99999
const CROSS := ["ffffff", "ffe14d", "4dffb8", "ff6ad5", "ff5a4a"]

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	Game.feed.connect(func(a, ca, m, b, cb):
		feeds.push_front({"a": a, "ca": ca, "m": m, "b": b, "cb": cb, "t": 6.0})
		if feeds.size() > 6: feeds.pop_back())
	Game.note.connect(func(x, bg, c):
		if bg: big = {"t": 2.6, "x": x, "c": c}
		else:
			notes.push_front({"x": x, "c": c, "t": 2.4})
			if notes.size() > 4: notes.pop_back())
	Game.hitmark.connect(func(k, h): hit_t = 0.32 if k else 0.16; hit_kill = k; hit_head = h)
	Game.hurt.connect(func(p): hurts.append({"p": p, "t": 0.9}))
	Game.box.changed.connect(func(): box_t = Time.get_ticks_msec())
	Game.started.connect(func(): feeds.clear(); notes.clear(); hurts.clear(); big.t = 0.0)

func _process(dt: float) -> void:
	visible = Game.running
	if not visible: return
	for l in [feeds, notes, hurts]:
		for e in l.duplicate():
			e.t -= dt
			if e.t <= 0.0: l.erase(e)
	big.t = maxf(0.0, big.t - dt)
	hit_t = maxf(0.0, hit_t - dt)
	if Game.freeze > 0.0 and ceili(Game.freeze) != count:
		count = ceili(Game.freeze)
		Sfx.play("beep", -6.0)
	elif Game.freeze <= 0.0 and count > 0:
		count = 0
		Sfx.play("go", -2.0)
	queue_redraw()

func txt(p: Vector2, s: String, sz: int, c: Color, al := 0, f: Font = null) -> float:
	if f == null: f = bold
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x
	var q := p - Vector2([0.0, w * 0.5, w][al], 0)
	draw_string_outline(f, q, s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, maxi(4, sz / 6), Color(0.06, 0.06, 0.14, 0.75 * c.a))
	draw_string(f, q, s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, c)
	return w
func pill(r: Rect2, c: Color, rad := 12) -> void: draw_style_box(T.sb(c, rad), r)
func bar(r: Rect2, k: float, c: Color) -> void:
	pill(r, Color(0.06, 0.07, 0.16, 0.65), int(r.size.y / 2))
	if k > 0.01: pill(Rect2(r.position, Vector2(maxf(r.size.y, r.size.x * clampf(k, 0, 1)), r.size.y)), c, int(r.size.y / 2))

func _draw() -> void:
	var s := size
	var c := s * 0.5
	var m = Game.me()
	if m == null: return
	var tm := Game.team_mode()
	var cam := get_viewport().get_camera_3d()
	# --- repères des objectifs
	if cam and not Game.over: _markers(cam, m, s)
	if m.alive:
		_cross(c, m)
		for h in hurts:
			var v: Vector3 = h.p - m.global_position
			var a: float = atan2(v.x, v.z) - m.yaw + PI
			var dir := Vector2(-sin(a), -cos(a))
			if v.length() > 0.5: draw_arc(c, 150, dir.angle() - 0.28, dir.angle() + 0.28, 14, Color(1, 0.25, 0.3, h.t), 9.0, true)
		if m.hp < 35: draw_style_box(_vig(), Rect2(Vector2.ZERO, s))
		# --- santé, bouclier
		pill(Rect2(34, s.y - 126, 330, 92), Color(0.06, 0.07, 0.16, 0.55), 22)
		var hc := T.PAPER if m.hp > 35 else Color("ff5a6a")
		txt(Vector2(56, s.y - 62), str(maxi(0, ceili(m.hp))), 54, hc)
		bar(Rect2(170, s.y - 78, 172, 14), m.hp / 100.0, Color("ff5a7a"))
		bar(Rect2(170, s.y - 102, 172, 12), m.armor / 100.0, Color("6ab8ff"))
		txt(Vector2(170, s.y - 44), "Esquive", 14, Color(1, 1, 1, 0.9 if m.dash_cd <= 0.0 else 0.35), 0, med)
		bar(Rect2(240, s.y - 55, 102, 8), 1.0 - m.dash_cd / 1.3, T.TEAL)
		# --- arme
		var w: Dictionary = D.W[m.weapon]
		pill(Rect2(s.x - 344, s.y - 126, 310, 92), Color(0.06, 0.07, 0.16, 0.55), 22)
		var am: int = m.ammo.get(m.weapon, 0)
		txt(Vector2(s.x - 56, s.y - 62), "∞" if am < 0 else str(am), 54, T.PAPER if am != 0 else Color("ff5a6a"), 2)
		txt(Vector2(s.x - 322, s.y - 84), w.n, 24, Color(w.col))
		if Game.conf.mode == D.RACE_M: txt(Vector2(s.x - 322, s.y - 54), "Arme %d / %d" % [m.rung + 1, D.RACE.size()], 18, T.PAPER, 0, med)
		else: txt(Vector2(s.x - 322, s.y - 54), "Arme %d" % m.weapon if m.weapon < 9 else "Instagib", 18, Color(1, 1, 1, 0.6), 0, med)
		var ks: Array = m.ammo.keys()
		ks.sort()
		if ks.size() > 1:
			var x: float = c.x - ks.size() * 29.0
			for k in ks:
				var on: bool = k == m.weapon
				pill(Rect2(x, s.y - (62 if on else 56), 52, 34 if on else 28), Color(D.W[k].col, 0.95 if on else 0.3 if m.ammo[k] != 0 else 0.1), 9)
				txt(Vector2(x + 26, s.y - 36), str(k), 19, T.INK if on else T.PAPER, 1) if not on else draw_string(bold, Vector2(x + 20, s.y - 38), str(k), HORIZONTAL_ALIGNMENT_LEFT, -1, 21, T.INK)
				x += 58
	elif not Game.over:
		var r := ""
		if Game.conf.mode == D.LMS and m.lives <= 0: r = "Éliminé — tu regardes la fin"
		elif Game.conf.mode == D.BOMB: r = "Éliminé — retour à la prochaine manche"
		else: r = "Retour dans un instant…"
		txt(Vector2(c.x, s.y - 120), r, 30, T.PAPER, 1)
		if Game.fighters.has(Game.spec): txt(Vector2(c.x, s.y - 86), "Vue sur %s   ·   %s : suivant" % [Game.fighters[Game.spec].info.n, Cfg.hint("fire")], 20, Color(1, 1, 1, 0.7), 1, med)
	# --- haut : scores et temps
	var tl := ceili(Game.time_left)
	var ts := "%d:%02d" % [tl / 60, tl % 60]
	if Game.conf.mode == D.BOMB and Game.bomb.st == 2: ts = "%.1f" % Game.bomb.t
	pill(Rect2(c.x - 74, 18, 148, 56), Color(0.06, 0.07, 0.16, 0.7), 16)
	txt(Vector2(c.x, 60), ts, 34, T.PAPER if tl > 30 and not (Game.conf.mode == D.BOMB and Game.bomb.st == 2) else Color("ff8b6a"), 1)
	if tm:
		for t in 2:
			var x := c.x - 210 if t == 0 else c.x + 82
			pill(Rect2(x, 18, 128, 56), Color(Cfg.TEAM_COL[t], 0.95), 16)
			draw_string(bold, Vector2(x, 61), str(Game.team_score[t]), HORIZONTAL_ALIGNMENT_CENTER, 128, 38, T.INK)
			if m.team == t: txt(Vector2(x + 64, 94), "ton équipe", 15, Cfg.TEAM_COL[t], 1, med)
		if Game.conf.mode == D.CTF:
			for t in 2:
				var st: int = Game.flags[t].st
				txt(Vector2(c.x - 226 if t == 0 else c.x + 226, 54), ["Drapeau à la base", "Drapeau volé !", "Drapeau au sol"][st], 18, Cfg.TEAM_COL[t] if st == 0 else Color("ffe14d"), 2 if t == 0 else 0)
		txt(Vector2(c.x, 116), "Objectif : %d %s" % [Game.conf.goal, D.MODES[Game.conf.mode].u], 16, Color(1, 1, 1, 0.6), 1, med)
	else:
		var l: Array = Game.fighters.values()
		l.sort_custom(func(a, b): return Game.rank(a) > Game.rank(b))
		var y := 40.0
		for i in mini(4, l.size()):
			var f = l[i]
			pill(Rect2(34, y - 24, 280, 32), Color(0.06, 0.07, 0.16, 0.75 if f.id == m.id else 0.45), 10)
			txt(Vector2(46, y), "%d" % (i + 1), 18, Color(1, 1, 1, 0.6))
			txt(Vector2(72, y), f.info.n, 18, f.color())
			txt(Vector2(300, y), str(f.lives) + " ♥" if Game.conf.mode == D.LMS else ("Arme %d" % (f.rung + 1) if Game.conf.mode == D.RACE_M else str(f.frags)), 18, T.PAPER, 2)
			y += 38
		txt(Vector2(c.x, 98), "Toi : n°%d" % (l.find(m) + 1), 18, m.color(), 1)
	# --- journal
	var fy := 48.0
	for e in feeds:
		var al := minf(1.0, e.t)
		var x := s.x - 34.0
		x -= txt(Vector2(x, fy), e.b, 19, Color(e.cb, al), 2) + 10
		x -= txt(Vector2(x, fy), e.m, 16, Color(1, 1, 1, 0.75 * al), 2, med) + 10
		if e.a != "": txt(Vector2(x, fy), e.a, 19, Color(e.ca, al), 2)
		fy += 30
	var ny := c.y + 130
	for e in notes:
		txt(Vector2(c.x, ny), e.x, 24, Color(e.c, minf(1.0, e.t)), 1)
		ny += 32
	if big.t > 0.0:
		var k: float = 1.0 + maxf(0.0, big.t - 2.4) * 2.0
		txt(Vector2(c.x, c.y - 170), big.x, int(46 * k), Color(big.c, minf(1.0, big.t * 1.5)), 1)
	if Game.freeze > 0.0 and not Game.over:
		txt(Vector2(c.x, c.y - 250), D.MODES[Game.conf.mode].n + (" · Instagib" if Game.conf.insta else ""), 44, T.PAPER, 1)
		txt(Vector2(c.x, c.y - 212), D.MODES[Game.conf.mode].d, 22, Color(1, 1, 1, 0.8), 1, med)
		txt(Vector2(c.x, c.y - 62), str(ceili(Game.freeze)), 92, T.ORANGE, 1)
	# --- bombe
	if Game.conf.mode == D.BOMB and m.alive and Game.freeze <= 0.0:
		var b: Dictionary = Game.bomb
		if Game.can_use(m):
			txt(Vector2(c.x, c.y + 92), "Maintiens %s pour %s" % [Cfg.hint("use"), "poser la bombe" if b.st == 1 else "désamorcer"], 26, Color("ffe14d"), 1)
			if m.using: bar(Rect2(c.x - 130, c.y + 104, 260, 14), b.prog, Color("ffe14d"))
		elif b.st == 1 and b.who == m.id: txt(Vector2(c.x, 146), "Tu portes la bombe : va la poser en A ou en B", 22, Color("ff8ba0"), 1)
		else: txt(Vector2(c.x, 146), ("Tu attaques" if m.team == b.atk else "Tu défends") if b.st != 2 else ("Protège la bombe !" if m.team == b.atk else "Désamorce la bombe !"), 22, Color("ff8ba0"), 1)
	if Game.conf.mode == D.CTF and Game.carries(m.id): txt(Vector2(c.x, 146), "Tu as le drapeau : ramène-le !", 24, Color("ffe14d"), 1)
	if Game.conf.mode == D.HILL: txt(Vector2(c.x, 146), "Déménagement dans %d s" % ceili(Game.zone_t), 18, Color(1, 1, 1, 0.75), 1, med)
	if Game.online and Game.box.state > 0 and Time.get_ticks_msec() - box_t < 14000: txt(Vector2(34, s.y - 146), Game.box.short(), 18, Color("8ff0ea") if Game.box.state <= 2 else Color("ffe14d"), 0, med)
	if Cfg.d.show_fps: txt(Vector2(s.x - 34, s.y - 14), "%d images/s" % Engine.get_frames_per_second(), 15, Color(1, 1, 1, 0.7), 2, med)
	if Game.over or (Input.is_action_pressed("score") and not Game.menu_open): _board(s)

func _vig() -> StyleBoxFlat:
	var b := T.sb(Color(0, 0, 0, 0), 0, 46, Color(1, 0.1, 0.2, 0.16 + 0.08 * sin(Time.get_ticks_msec() * 0.008)))
	b.border_blend = true
	return b

func _cross(c: Vector2, m) -> void:
	var col := Color(CROSS[Cfg.d.cross_col])
	if m.zoomed:
		var r := size.y * 0.42
		draw_arc(c, r + size.x * 0.5, 0, TAU, 90, Color(0.03, 0.03, 0.08, 0.96), size.x, true)
		draw_arc(c, r, 0, TAU, 90, Color(D.W[m.weapon].col), 3, true)
		draw_line(c - Vector2(r, 0), c - Vector2(14, 0), Color(col, 0.6), 1.5)
		draw_line(c + Vector2(r, 0), c + Vector2(14, 0), Color(col, 0.6), 1.5)
		draw_line(c + Vector2(0, r), c + Vector2(0, 14), Color(col, 0.6), 1.5)
	var g: float = 6.0 + D.W[m.weapon].get("spread", 0.0) * 260.0 + m.recoil * 5.0
	match int(Cfg.d.cross):
		0:
			for v in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
				draw_line(c + v * (g - 1), c + v * (g + 11), Color(0, 0, 0, 0.6), 5)
				draw_line(c + v * g, c + v * (g + 10), col, 2.5)
		1: draw_arc(c, g + 5, 0, TAU, 40, Color(0, 0, 0, 0.5), 5, true); draw_arc(c, g + 5, 0, TAU, 40, col, 2.5, true)
	draw_circle(c, 3.4, Color(0, 0, 0, 0.6))
	draw_circle(c, 2.2, col)
	if hit_t > 0.0:
		var hc := Color("ff4a5a") if hit_kill else (Color("ffe14d") if hit_head else Color.WHITE)
		for v in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			draw_line(c + v * 9, c + v * (19 if hit_kill else 15), Color(0, 0, 0, 0.5), 6)
			draw_line(c + v * 9, c + v * (19 if hit_kill else 15), hc, 3)

func _mark(cam: Camera3D, p: Vector3, t: String, col: Color, s: Vector2) -> void:
	if s.x < 300.0 or s.y < 500.0: return
	var l := cam.global_transform.affine_inverse() * p
	var q: Vector2
	var edge := false
	if l.z < -0.1: q = cam.unproject_position(p)
	else:
		q = s * 0.5 + Vector2(l.x, -l.y).normalized() * s.x
		if absf(l.x) < 0.01: q.y = s.y
	var lim := Rect2(70, 170, s.x - 140, s.y - 360)
	if not lim.has_point(q):
		edge = true
		q = q.clamp(lim.position, lim.end)
	draw_colored_polygon(PackedVector2Array([q + Vector2(0, 13), q + Vector2(11, 0), q + Vector2(0, -13), q + Vector2(-11, 0)]), Color(col, 0.55 if edge else 0.95))
	txt(q + Vector2(0, -20), t, 17, Color(col, 0.8), 1)
	txt(q + Vector2(0, 32), "%d m" % l.length(), 14, Color(1, 1, 1, 0.7), 1, med)

func _markers(cam: Camera3D, m, s: Vector2) -> void:
	match Game.conf.mode:
		D.CTF:
			for t in 2:
				var f: Dictionary = Game.flags[t]
				if f.st == 1 and f.who == m.id: continue
				var p: Vector3 = Game.fighters[f.who].global_position if f.st == 1 and Game.fighters.has(f.who) else f.pos
				if f.st == 1 and t == m.team or f.st != 1 or Game.same_team(f.who, m.id): _mark(cam, p + Vector3(0, 2.6, 0), "Défends" if t == m.team and f.st == 0 else ("Récupère" if t == m.team else ("Escorte" if f.st == 1 else "Vole")), Cfg.TEAM_COL[t], s)
			if Game.carries(m.id): _mark(cam, Game.flag_home(m.team) + Vector3(0, 2.6, 0), "Marque ici", Color("ffe14d"), s)
		D.DOM, D.HILL:
			for z in Game.zones: _mark(cam, z.pos + Vector3(0, 2.4, 0), z.n if Game.conf.mode == D.DOM else "Colline", Cfg.TEAM_COL[z.own] if z.own >= 0 else Color.WHITE, s)
		D.BOMB:
			var b: Dictionary = Game.bomb
			if b.st == 2: _mark(cam, b.pos + Vector3(0, 1.4, 0), "BOMBE", Color("ff3b62"), s)
			else:
				for i in 2: _mark(cam, D.v3(Game.world.m.sites[1 - b.atk][i]) + Vector3(0, 1.6, 0), ["A", "B"][i], Color("ff8ba0"), s)
				if m.team == b.atk and b.st == 0: _mark(cam, b.pos + Vector3(0, 1.4, 0), "Bombe", Color("ffe14d"), s)

func _board(s: Vector2) -> void:
	var l: Array = Game.fighters.values()
	l.sort_custom(func(a, b): return Game.rank(a) > Game.rank(b))
	var tm := Game.team_mode()
	var rows: int = maxi(l.filter(func(f): return f.team == 0).size(), l.filter(func(f): return f.team == 1).size()) if tm else l.size()
	var w := 1180.0 if tm else 720.0
	var h := 170.0 + rows * 40.0
	var o := Vector2((s.x - w) * 0.5, maxf(130, (s.y - h) * 0.5))
	pill(Rect2(o, Vector2(w, h)), Color(0.075, 0.08, 0.18, 0.93), 24)
	txt(o + Vector2(w * 0.5, 50), Game.result if Game.over else D.MODES[Game.conf.mode].n + " · " + Game.world.m.name, 32, T.ORANGE if Game.over else T.PAPER, 1)
	if Game.over: txt(o + Vector2(w * 0.5, h + 34), "Prochaine partie dans %d s" % ceili(maxf(0, Game.over_t)), 20, T.PAPER, 1)
	for t in (2 if tm else 1):
		var x := o.x + 36 + t * w * 0.5
		var cw := (w * 0.5 if tm else w) - 72
		if tm: txt(Vector2(x, o.y + 100), "%s — %d" % [Cfg.TEAM_NAME[t], Game.team_score[t]], 26, Cfg.TEAM_COL[t])
		var heads := [["Morts", 0.0], ["Élim.", 90.0]]
		if tm: heads.append(["Points", 180.0])
		elif Game.conf.mode == D.LMS: heads.append(["Vies", 180.0])
		for e in heads: txt(Vector2(x + cw - e[1], o.y + 100), e[0], 16, Color(1, 1, 1, 0.6), 2, med)
		var y := o.y + 138
		for f in l:
			if tm and f.team != t: continue
			if f.id == Game.my_id(): pill(Rect2(x - 12, y - 27, cw + 24, 38), Color(1, 1, 1, 0.12), 10)
			txt(Vector2(x, y), f.info.n + ("  (bot)" if f.is_bot else ""), 20, Color(f.color(), 1.0 if f.alive else 0.5))
			txt(Vector2(x + cw, y), str(f.deaths), 20, T.PAPER, 2)
			txt(Vector2(x + cw - 90, y), str(f.frags), 20, T.PAPER, 2)
			if heads.size() > 2: txt(Vector2(x + cw - 180, y), str(f.pts if tm else f.lives), 20, T.PAPER, 2)
			y += 40
