extends RefCounted
## Style des menus
const INK := Color("14162e")
const PAPER := Color("f6f2ff")
const ORANGE := Color("ff8a2b")
const TEAL := Color("19c8c0")
static func sb(c: Color, r := 14, bw := 0, bc := Color.WHITE, pad := 14) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(r)
	s.set_border_width_all(bw)
	s.border_color = bc
	s.content_margin_left = pad + 6
	s.content_margin_right = pad + 6
	s.content_margin_top = pad * 0.6
	s.content_margin_bottom = pad * 0.6
	return s
static func make() -> Theme:
	var t := Theme.new()
	t.default_font = load("res://assets/Poppins-Medium.ttf")
	t.default_font_size = 22
	var bold: Font = load("res://assets/Poppins-Bold.ttf")
	for k in ["Button", "OptionButton"]:
		t.set_font("font", k, bold)
		t.set_stylebox("normal", k, sb(Color(0.10, 0.05, 0.24, 0.80), 6, 2, Color(1.0, 0.18, 0.63, 0.55)))
		t.set_stylebox("hover", k, sb(Color(0.30, 0.08, 0.42, 0.9), 6, 2, Color("ff2fa0")))
		t.set_stylebox("pressed", k, sb(TEAL))
		t.set_stylebox("disabled", k, sb(Color(1, 1, 1, 0.04)))
		t.set_stylebox("focus", k, sb(Color(1.0, 0.18, 0.63, 0.30), 6, 4, Color("18e0e0")))
		t.set_color("font_color", k, PAPER)
		t.set_color("font_hover_color", k, PAPER)
		t.set_color("font_focus_color", k, PAPER)
		t.set_color("font_pressed_color", k, INK)
	t.set_stylebox("panel", "PanelContainer", sb(Color(0.06, 0.035, 0.16, 0.92), 10, 3, Color("ff2fa0"), 26))
	t.set_stylebox("normal", "LineEdit", sb(Color(1, 1, 1, 0.1)))
	t.set_stylebox("focus", "LineEdit", sb(Color(0, 0, 0, 0), 14, 4, ORANGE))
	t.set_color("font_color", "LineEdit", PAPER)
	t.set_color("font_color", "Label", PAPER)
	return t
