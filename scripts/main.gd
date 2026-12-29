extends Node
const Hud := preload("res://scripts/hud.gd")
const Ui := preload("res://scripts/ui.gd")
var ui
func _ready() -> void:
	var a := CanvasLayer.new()
	a.layer = 1
	add_child(a)
	a.add_child(Hud.new())
	var b := CanvasLayer.new()
	b.layer = 2
	add_child(b)
	ui = Ui.new()
	b.add_child(ui)
	for t in ["--selftest", "--shots", "--padtest", "--boxtest", "--jumptest", "--nettest-host", "--nettest-join"]:
		if OS.get_cmdline_user_args().has(t):
			var n: Node = load("res://scripts/test.gd").new()
			n.ui = ui
			add_child(n)
func _notification(w: int) -> void:
	if w == NOTIFICATION_WM_CLOSE_REQUEST: Cfg.save()
