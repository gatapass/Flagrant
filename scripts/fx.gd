extends RefCounted
## Effets visuels courts
const L := preload("res://scripts/look.gd")
static func _un(c: Color, a := 1.0, e := 2.5) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(c.r, c.g, c.b, a)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	m.disable_fog = true
	return m
static func beam(p: Node, a: Vector3, b: Vector3, c: Color, r := 0.02, life := 0.12) -> void:
	var d := b - a
	if d.length() < 0.3: return
	var m := _un(c)
	var i := MeshInstance3D.new()
	var cy := L.cyl(r, r, 1.0)
	cy.radial_segments = 6
	i.mesh = cy
	i.material_override = m
	i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.add_child(i)
	var y := d.normalized()
	var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized()
	i.global_transform = Transform3D(Basis(x, y * d.length(), x.cross(y)), (a + b) * 0.5)
	var t := i.create_tween()
	t.tween_property(m, "albedo_color:a", 0.0, life)
	t.tween_callback(i.queue_free)
static func sparks(p: Node, pos: Vector3, c: Color, n := 8, sp := 5.0, sz := 0.05, life := 0.35, up := Vector3.UP) -> void:
	var q := CPUParticles3D.new()
	q.one_shot = true
	q.explosiveness = 1.0
	q.amount = n
	q.lifetime = life
	q.direction = up
	q.spread = 80.0
	q.initial_velocity_min = sp * 0.4
	q.initial_velocity_max = sp
	q.gravity = Vector3(0, -9, 0)
	var bm := BoxMesh.new()
	bm.size = Vector3.ONE * sz
	bm.material = _un(c)
	q.mesh = bm
	var cv := Curve.new()
	cv.add_point(Vector2(0, 1))
	cv.add_point(Vector2(1, 0))
	q.scale_amount_curve = cv
	p.add_child(q)
	q.global_position = pos
	q.emitting = true
	q.get_tree().create_timer(life + 0.3).timeout.connect(q.queue_free)
static func flash(p: Node, pos: Vector3, c: Color, e: float, r: float, life: float) -> void:
	var l := OmniLight3D.new()
	l.light_color = c
	l.light_energy = e
	l.omni_range = r
	p.add_child(l)
	l.global_position = pos
	var t := l.create_tween()
	t.tween_property(l, "light_energy", 0.0, life)
	t.tween_callback(l.queue_free)
static func boom(p: Node, pos: Vector3, c: Color, r: float) -> void:
	flash(p, pos, c, 6.0, r * 3.0, 0.4)
	for k in 2:
		var m := _un(c if k == 0 else Color.WHITE, 0.75 - k * 0.1)
		var i := L.add(p, L.ball(1.0), m)
		i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		i.global_position = pos
		i.scale = Vector3.ONE * 0.2
		var t := i.create_tween().set_parallel()
		t.tween_property(i, "scale", Vector3.ONE * r * (0.85 - k * 0.4), 0.28).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
		t.tween_property(m, "albedo_color:a", 0.0, 0.34)
		t.chain().tween_callback(i.queue_free)
	sparks(p, pos, c, 26, r * 4.0, 0.12, 0.7)
