extends Node
## Réglages, touches et profil du joueur (sauvegardés dans user://config.json)

const VERSION := "0.2.1"
const PORT := 24570
const TEAM_COL := [Color("ff8a2b"), Color("19c8c0")]
const TEAM_NAME := ["Orange", "Turquoise"]
const DEF := {
	"name": "Joueur", "look": [0, 0, 1, 0, 1], "fov": 100.0, "sens": 1.0, "pad_sens": 1.0, "invert": false,
	"assist": true, "rumble": true, "vol": 0.8, "vol_sfx": 0.9, "vol_music": 0.45, "window": 1, "scale": 1.0,
	"vsync": true, "fps_cap": 0, "quality": 2, "cross": 0, "cross_col": 0, "show_fps": false, "shake": true, "duck_toggle": false, "names": false, "last_ip": "",
	"host": {"mode": 2, "map": 0, "size": 8, "bots": 7, "swap": 1, "upnp": true, "skill": 1, "ff": false, "speed": 1, "gravity": 1, "respawn": 1, "pickups": true, "limit": 1, "time": 10, "insta": false, "rotate": true},
}
const ACTIONS := {
	"fwd": ["Avancer", KEY_W, -1], "back": ["Reculer", KEY_S, -1], "left": ["Gauche", KEY_A, -1], "right": ["Droite", KEY_D, -1],
	"jump": ["Sauter (deux fois : double saut)", KEY_SPACE, JOY_BUTTON_A], "dash": ["Esquive éclair", KEY_SHIFT, JOY_BUTTON_B],
	"fire": ["Tirer", 1000 + MOUSE_BUTTON_LEFT, 100 + JOY_AXIS_TRIGGER_RIGHT], "zoom": ["Viser / zoom", 1000 + MOUSE_BUTTON_RIGHT, 100 + JOY_AXIS_TRIGGER_LEFT],
	"duck": ["Se baisser / glisser", KEY_CTRL, JOY_BUTTON_RIGHT_STICK],
	"use": ["Poser / désamorcer la bombe", KEY_E, JOY_BUTTON_X],
	"next": ["Arme suivante", 1000 + MOUSE_BUTTON_WHEEL_DOWN, JOY_BUTTON_RIGHT_SHOULDER], "prev": ["Arme précédente", 1000 + MOUSE_BUTTON_WHEEL_UP, JOY_BUTTON_LEFT_SHOULDER],
	"last": ["Dernière arme", KEY_Q, JOY_BUTTON_Y], "score": ["Tableau des scores", KEY_TAB, JOY_BUTTON_BACK], "pause": ["Pause", KEY_ESCAPE, JOY_BUTTON_START],
}
var d := {}
var binds := {}
var pad_used := false
signal changed

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	d = DEF.duplicate(true)
	for a in ACTIONS:
		binds[a] = [ACTIONS[a][1], ACTIONS[a][2]]
	var t := FileAccess.get_file_as_string("user://config.json") if FileAccess.file_exists("user://config.json") else ""
	var j = JSON.parse_string(t) if t != "" else null
	if j is Dictionary:
		for k in j.get("d", {}):
			if d.has(k) and (typeof(d[k]) == typeof(j.d[k]) or (d[k] is int and j.d[k] is float)):
				if d[k] is Dictionary:
					for q in j.d[k]:
						if d[k].has(q): d[k][q] = j.d[k][q] if d[k][q] is bool else int(j.d[k][q])
				elif d[k] is int: d[k] = int(j.d[k])
				elif d[k] is Array:
					if j.d[k].size() == d[k].size():
						d[k] = j.d[k].map(func(v): return int(v))
				else: d[k] = j.d[k]
		for a in j.get("binds", {}):
			if binds.has(a): binds[a] = [int(j.binds[a][0]), int(j.binds[a][1])]
	for x in [["ui_accept", JOY_BUTTON_A], ["ui_cancel", JOY_BUTTON_B]]:
		InputMap.action_add_event(x[0], ev(x[1], true))
	apply_binds()
	apply.call_deferred()

func save() -> void:
	var f := FileAccess.open("user://config.json", FileAccess.WRITE)
	if f: f.store_string(JSON.stringify({"d": d, "binds": binds}))

func _input(e: InputEvent) -> void:
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.5): pad_used = true
	elif e is InputEventKey or e is InputEventMouseButton or (e is InputEventMouseMotion and e.relative.length() > 3): pad_used = false

func ev(code: int, pad: bool) -> InputEvent:
	if code < 0: return null
	if pad:
		if code >= 100:
			var m := InputEventJoypadMotion.new()
			m.axis = (code - 100) as JoyAxis
			m.axis_value = 1.0
			m.device = -1
			return m
		var b := InputEventJoypadButton.new()
		b.button_index = code as JoyButton
		b.device = -1
		return b
	if code >= 1000 and code < 1100:
		var mb := InputEventMouseButton.new()
		mb.button_index = (code - 1000) as MouseButton
		mb.device = -1
		return mb
	var k := InputEventKey.new()
	k.physical_keycode = code as Key
	k.device = -1
	return k

func apply_binds() -> void:
	for a in ACTIONS:
		if not InputMap.has_action(a): InputMap.add_action(a, 0.4)
		InputMap.action_erase_events(a)
		for i in 2:
			var e := ev(binds[a][i], i == 1)
			if e: InputMap.action_add_event(a, e)
	for i in 8:
		var n := "w%d" % (i + 1)
		if not InputMap.has_action(n):
			InputMap.add_action(n)
			InputMap.action_add_event(n, ev(KEY_1 + i, false))

func pad_style() -> int:
	for i in Input.get_connected_joypads():
		var n := Input.get_joy_name(i).to_lower()
		if n.contains("ps") or n.contains("dual") or n.contains("sony") or n.contains("playstation") or n == "wireless controller": return 1
		if n.contains("switch") or n.contains("nintendo"): return 2
	return 0

func label(code: int, pad: bool) -> String:
	if code < 0: return "—" if not pad else "Stick"
	if pad:
		var s := pad_style()
		if code >= 100:
			return {4: ["LT", "L2", "ZL"][s], 5: ["RT", "R2", "ZR"][s]}.get(code - 100, "Axe %d" % (code - 100))
		return {0: ["A", "Croix", "B"][s], 1: ["B", "Rond", "A"][s], 2: ["X", "Carré", "Y"][s], 3: ["Y", "Triangle", "X"][s],
			4: ["Vue", "Create", "-"][s], 6: ["Menu", "Options", "+"][s], 7: "Stick G", 8: "Stick D", 9: ["LB", "L1", "L"][s], 10: ["RB", "R1", "R"][s],
			11: "Haut", 12: "Bas", 13: "Gauche", 14: "Droite"}.get(code, "Bouton %d" % code)
	if code >= 1000 and code < 1100:
		return {1: "Clic gauche", 2: "Clic droit", 3: "Clic molette", 4: "Molette haut", 5: "Molette bas"}.get(code - 1000, "Souris %d" % (code - 1000))
	var kc := code
	if DisplayServer.get_name() != "headless": kc = DisplayServer.keyboard_get_keycode_from_physical(code as Key)
	return {KEY_SPACE: "Espace", KEY_SHIFT: "Maj", KEY_ESCAPE: "Échap", KEY_CTRL: "Ctrl"}.get(code, OS.get_keycode_string(kc if kc != 0 else code))

func hint(a: String) -> String:
	return label(binds[a][1 if pad_used else 0], pad_used)

func apply() -> void:
	for b in [["Master", "vol"], ["Sfx", "vol_sfx"], ["Music", "vol_music"]]:
		var i := AudioServer.get_bus_index(b[0])
		if i >= 0:
			AudioServer.set_bus_volume_db(i, linear_to_db(maxf(0.0001, d[b[1]])))
	if DisplayServer.get_name() != "headless" and not OS.get_cmdline_user_args().has("--shots"):
		var m: int = [DisplayServer.WINDOW_MODE_WINDOWED, DisplayServer.WINDOW_MODE_FULLSCREEN, DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN][clampi(d.window, 0, 2)]
		if DisplayServer.window_get_mode() != m: DisplayServer.window_set_mode(m)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if d.vsync else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = d.fps_cap
	var vp := get_viewport()
	vp.scaling_3d_scale = clampf(d.scale, 0.5, 1.0)
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X, Viewport.MSAA_4X][d.quality]
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 4096, 8192][d.quality], true)
	changed.emit()
