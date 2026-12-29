extends Node
## Sons 2D/3D et musique
var lib := {}
var pool: Array[AudioStreamPlayer] = []
var pool3: Array[AudioStreamPlayer3D] = []
var music: AudioStreamPlayer
var cur := ""
var i2 := 0
var i3 := 0
const NAMES := ["w1", "w2", "w3", "w4", "w5", "w6", "w7", "w8", "w9", "boom", "bigboom", "hole", "hit", "head", "kill", "hurt", "die", "jump", "djump", "dash", "pad", "step", "land", "pick", "weapon", "spawn", "empty", "beep", "ui", "ok", "good", "bad", "go", "streak", "music1", "music2", "menu"]

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for b in ["Sfx", "Music"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	for n in NAMES: lib[n] = load("res://assets/snd/%s.wav" % n)
	for n in ["music1", "music2", "menu"]:
		var s: AudioStreamWAV = lib[n]
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = int(s.get_length() * s.mix_rate)
	for i in 14:
		var p := AudioStreamPlayer.new()
		p.bus = "Sfx"
		add_child(p)
		pool.append(p)
	for i in 28:
		var p := AudioStreamPlayer3D.new()
		p.bus = "Sfx"
		p.unit_size = 9.0
		p.max_distance = 90.0
		add_child(p)
		pool3.append(p)
	music = AudioStreamPlayer.new()
	music.bus = "Music"
	add_child(music)

func play(n: String, vol := 0.0, pitch := 1.0) -> void:
	var p := pool[i2]
	i2 = (i2 + 1) % pool.size()
	p.stream = lib[n]
	p.volume_db = vol
	p.pitch_scale = pitch
	p.play()

func at(n: String, pos: Vector3, vol := 0.0, pitch := 1.0) -> void:
	var p := pool3[i3]
	i3 = (i3 + 1) % pool3.size()
	p.stream = lib[n]
	p.global_position = pos
	p.volume_db = vol
	p.pitch_scale = pitch * randf_range(0.95, 1.05)
	p.play()

func song(n: String) -> void:
	if cur == n: return
	cur = n
	music.stream = lib[n]
	music.play()
