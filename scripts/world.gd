extends Node3D
## Construit une carte (décor, collisions, ciel, objets) à partir de maps/*.json
const D := preload("res://scripts/data.gd")
const L := preload("res://scripts/look.gd")
var m := {}
var grav := 20.0
var fric := 1.0
var kill_y := -25.0
var env: Environment
var sun: DirectionalLight3D
var astar := AStar3D.new()
var link_kind := {}
var pick_nodes := []
var pad_nodes := []
var time := 0.0
static var texs := {}

static func tex(n: String) -> Texture2D:
	if not texs.has(n):
		var im: Image = (load("res://assets/tex/%s.png" % n) as Texture2D).get_image()
		if im.is_compressed(): im.decompress()
		im.generate_mipmaps(n.ends_with("_n"))
		texs[n] = ImageTexture.create_from_image(im)
	return texs[n]

const DECOR := preload("res://shaders/decor.gdshader")
const NEON := preload("res://shaders/neon.gdshader")
# matiere : [texture, relief, rugosite, metal, brillance]
const MATS := {"chrome": ["lisse", 0.3, 0.35, 0.85, 1.6], "vernis": ["lisse", 0.25, 0.45, 0.0, 1.1], "verre": ["lisse", 0.1, 0.12, 0.0, 1.9], "interieur": ["lisse", 0.0, 0.10, 0.0, 1.4],
	"facettes": ["panneau", 1.0, 0.15, 0.9, 2.2], "damier": ["damier", 0.8, 1.0, 0.0, 1.2], "terrazzo": ["terrazzo", 0.8, 1.0, 0.0, 1.0], "glace": ["glace", 1.0, 1.0, 0.0, 1.4], "crepi": ["crepi", 0.45, 1.0, 0.0, 0.5], "bitume": ["bitume", 1.0, 1.0, 0.0, 1.5], "piscine": ["piscine", 1.0, 1.0, 0.0, 1.0]}
var sky_mat: ShaderMaterial

func _mat(n: String) -> ShaderMaterial:
	var s := ShaderMaterial.new()
	if n == "neon":
		s.shader = NEON
		return s
	s.shader = DECOR
	var d: Array = MATS.get(n, [n, 1.0, 1.0, 0.0, 0.6])
	s.set_shader_parameter("sky_top", Color(m.env.top))
	s.set_shader_parameter("sky_hor", Color(m.env.hor))
	if n == "atlas":
		s.set_shader_parameter("tex", tex("atlas"))
		s.set_shader_parameter("nrm", tex("lisse_n"))
		s.set_shader_parameter("relief", 0.0)
		s.set_shader_parameter("self_k", 1.0)
		return s
	s.set_shader_parameter("tex", tex(d[0]))
	s.set_shader_parameter("nrm", tex(d[0] + "_n"))
	s.set_shader_parameter("relief", d[1])
	s.set_shader_parameter("rough_k", d[2])
	s.set_shader_parameter("metal", d[3])
	s.set_shader_parameter("gloss", d[4])
	if n == "interieur": s.set_shader_parameter("self_k", 1.0)
	if n == "immeuble":
		s.set_shader_parameter("emi", tex("immeuble_e"))
		s.set_shader_parameter("emi_k", 1.5)
	return s

## Terrasse du menu : seulement le visuel
func build_menu() -> void:
	m = {"env": D.map("quai").env.duplicate(), "pads": [], "pickups": []}
	m.env.sun_dir = [-24, 0]
	m.env.fogd = 0.0012
	var am: ArrayMesh = load("res://models/map_menu.res")
	var mi := MeshInstance3D.new()
	mi.mesh = am
	for i in am.get_surface_count(): mi.set_surface_override_material(i, _mat(am.surface_get_name(i)))
	add_child(mi)
	_sky(m.env)
	sky_mat.set_shader_parameter("disc_dir", Vector3(-0.30, 0.13, -1.0))
	sun.rotation_degrees = Vector3(-28, 35, 0)
	sun.light_energy = 0.9

func build(key: String) -> void:
	m = D.map(key)
	var e: Dictionary = m.env
	grav = e.grav
	fric = e.fric
	kill_y = e.kill
	var sb := StaticBody3D.new()
	sb.collision_layer = 1
	sb.collision_mask = 0
	add_child(sb)
	var nb := StaticBody3D.new() # interdit de grimper sur les murs et les toits
	nb.collision_layer = 4
	nb.collision_mask = 0
	add_child(nb)
	for i in m.boxes.size():
		var b: Dictionary = m.boxes[i]
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = D.v3(b.s)
		cs.shape = bs
		cs.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(b.r[0]), deg_to_rad(b.r[1]), 0)), D.v3(b.p))
		sb.add_child(cs)
	for i in m.noclimb:
		var b: Dictionary = m.boxes[int(i)]
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		var hh := 40.0 if b.s[1] > 6.0 else 2.5
		bs.size = Vector3(b.s[0], hh, b.s[2])
		cs.shape = bs
		cs.position = Vector3(b.p[0], b.p[1] + b.s[1] * 0.5 + hh * 0.5, b.p[2])
		nb.add_child(cs)
	var am: ArrayMesh = load("res://models/map_%s.res" % key)
	for i in am.get_surface_count():
		pass
	var mi := MeshInstance3D.new()
	mi.mesh = am
	for i in am.get_surface_count(): mi.set_surface_override_material(i, _mat(am.surface_get_name(i)))
	add_child(mi)
	for l in m.get("lampes", []):
		var o := OmniLight3D.new()
		o.position = Vector3(l[0], l[1], l[2])
		o.light_color = Color(l[3], l[4], l[5]).linear_to_srgb()
		o.light_energy = 1.5
		o.omni_range = 10.0
		o.omni_attenuation = 1.2
		o.light_specular = 0.25
		o.light_cull_mask = 2
		add_child(o)
	if e.has("lava"):
		var lm := StandardMaterial3D.new()
		lm.albedo_color = Color("ff5a10")
		lm.albedo_texture = tex("roche")
		lm.uv1_scale = Vector3(7, 7, 7)
		lm.emission_enabled = true
		lm.emission = Color("ff4a08")
		lm.emission_energy_multiplier = 0.9
		lm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		lm.albedo_color = Color(2.6, 0.75, 0.16)
		lm.disable_fog = true
		var pm := PlaneMesh.new()
		pm.size = Vector2(46, 46)
		var lv := L.add(self, pm, lm, Vector3(0, e.lava, 0))
		lv.name = "Lava"
		lv.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sky(e)
	for p in m.pads: _pad(p)
	for i in m.pickups.size(): _pick(i, m.pickups[i])
	for i in m.nodes.size(): astar.add_point(i, D.v3(m.nodes[i]))
	for k in m.links:
		var a := int(k[0])
		var b := int(k[1])
		astar.connect_points(a, b, k[2] == 0)
		if k[2] != 0: link_kind[Vector2i(a, b)] = int(k[2])

func _sky(e: Dictionary) -> void:
	var we := WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	sky_mat = ShaderMaterial.new()
	sky_mat.shader = preload("res://shaders/ciel.gdshader")
	for k in ["top", "hor", "gnd"]: sky_mat.set_shader_parameter(k, Color(e[k]))
	var dd := Basis.from_euler(Vector3(deg_to_rad(maxf(-13.0, e.sun_dir[0])), deg_to_rad(e.sun_dir[1]), 0)) * Vector3.BACK
	if e.has("disc"):
		sky_mat.set_shader_parameter("disc", Color(e.disc))
		sky_mat.set_shader_parameter("disc2", Color(e.disc2))
		sky_mat.set_shader_parameter("disc_dir", dd)
		sky_mat.set_shader_parameter("disc_k", 1.0)
	sky_mat.set_shader_parameter("stars", float(e.get("stars", 0)))
	sky_mat.set_shader_parameter("clouds", float(e.get("nuages", 0)))
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(e.hor).lerp(Color(e.top), 0.35).lerp(Color.WHITE, 0.35)
	env.ambient_light_energy = 0.48 + 0.38 * float(e.sky)
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_white = 2.2
	env.tonemap_exposure = e.get("expo", 1.0)
	env.fog_enabled = true
	env.fog_light_color = Color(e.fog)
	env.fog_density = e.fogd
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.08
	env.adjustment_contrast = 1.04
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(e.sun_dir[0], e.sun_dir[1], 0)
	sun.light_color = Color(e.sun)
	sun.light_energy = e.energy
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 80.0
	sun.shadow_blur = 1.4
	add_child(sun)
	if e.has("mer"):
		var pm := PlaneMesh.new()
		pm.size = Vector2(1400, 1400)
		var sm := ShaderMaterial.new()
		sm.shader = preload("res://shaders/mer.gdshader")
		sm.set_shader_parameter("hor", Color(e.hor))
		sm.set_shader_parameter("disc", Color(e.disc))
		sm.set_shader_parameter("dd", dd)
		var o := L.add(self, pm, sm, Vector3(0, -30, 0))
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if e.has("planete"):
		var pb := L.ball(1.0)
		pb.radial_segments = 64
		pb.rings = 32
		var pmx := StandardMaterial3D.new()
		pmx.albedo_texture = tex("roche")
		pmx.albedo_color = Color("c58cff")
		pmx.uv1_scale = Vector3(6, 4, 1)
		pmx.disable_fog = true
		var o := L.add(self, pb, pmx, Vector3(-150, -30, -70), Vector3(20, 0, 25), Vector3.ONE * 62)
		o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var a := L.add(self, L.tor(1.3, 1.9), _ring_mat(), Vector3(-150, -30, -70), Vector3(20, 0, 25), Vector3(62, 0.4, 62))
		a.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	quality()
	Cfg.changed.connect(quality)

func quality() -> void:
	var q: int = Cfg.d.quality
	env.glow_enabled = q >= 1
	env.glow_intensity = 0.7
	env.glow_bloom = 0.03
	env.glow_hdr_threshold = 1.0
	sun.shadow_enabled = q >= 1
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if q >= 2 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS

func _pad(p: Dictionary) -> void:
	var n := Node3D.new()
	n.position = D.v3(p.p)
	add_child(n)
	var c := Color(m.env.n1)
	L.add(n, L.cyl(1.15, 1.0, 0.1), L.mat(Color("2b2f45"), 0.5, 0.3), Vector3(0, 0.05, 0))
	L.add(n, L.cyl(0.6, 0.6, 0.02), L.mat(c, 0.4, 0, 1.0), Vector3(0, 0.112, 0))
	var v := D.v3(p.v)
	for i in 3:
		var r := L.add(n, L.tor(0.62, 0.7), L.mat(c, 0.4, 0, 1.0), Vector3(0, 0.3, 0))
		r.set_meta("i", i)
		r.set_meta("v", v)
		r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		pad_nodes.append(r)

func _pick(i: int, p: Dictionary) -> void:
	var n := Node3D.new()
	n.position = D.v3(p.p)
	add_child(n)
	var it := Node3D.new()
	it.name = "it"
	it.position.y = 0.95
	n.add_child(it)
	pick_nodes.append(n)
	var c := Color("ff5a7a") if p.t == "hp" else (Color("6ab8ff") if p.t == "arm" else Color(m.env.n1))
	L.add(n, L.tor(0.5, 0.58), L.mat(c, 0.4, 0, 1.0), Vector3(0, 0.03, 0))
	set_pick(i, true, 0)

func set_pick(i: int, on: bool, variant: int) -> void:
	var it: Node3D = pick_nodes[i].get_node("it")
	for c in it.get_children(): c.queue_free()
	var t: String = m.pickups[i].t
	if on:
		if t == "hp":
			var w := L.mat(Color("f7f4ff"), 0.4)
			var r := L.mat(Color("ff3b62"), 0.4, 0, 1.6)
			L.add(it, L.box(0.46, 0.46, 0.3), w)
			L.add(it, L.box(0.3, 0.1, 0.32), r)
			L.add(it, L.box(0.1, 0.3, 0.324), r)
		elif t == "arm":
			var b := L.mat(Color("4aa3ff"), 0.35, 0.3, 0.5)
			L.add(it, L.cyl(0.3, 0.3, 0.08), b, Vector3.ZERO, Vector3(90, 0, 0))
			L.add(it, L.tor(0.27, 0.35), L.mat(Color("f7f4ff"), 0.4), Vector3.ZERO, Vector3(90, 0, 0))
			L.add(it, L.ball(0.1), L.mat(Color("bfe4ff"), 0.3, 0, 2.0), Vector3.ZERO, Vector3.ZERO, Vector3(1, 1, 0.9))
		else:
			var g := L.gun(D.RACK[t][variant])
			g.scale = Vector3.ONE * 1.9
			g.position = Vector3(0, 0, 0.35)
			it.add_child(g)

func _process(dt: float) -> void:
	time += dt
	for r in pad_nodes:
		var t := fposmod(time * 0.8 + r.get_meta("i") / 3.0, 1.0)
		var v: Vector3 = r.get_meta("v")
		r.position = Vector3(v.x, v.y, v.z).normalized() * t * 1.8 + Vector3(0, 0.15, 0)
		r.scale = Vector3.ONE * (1.0 - t * 0.75)
	for n in pick_nodes:
		var it: Node3D = n.get_node("it")
		it.rotation.y = time * 1.6
		it.position.y = 0.95 + sin(time * 2.2) * 0.08
	var lv := get_node_or_null("Lava") as MeshInstance3D
	if lv: (lv.material_override as StandardMaterial3D).uv1_offset = Vector3(time * 0.02, time * 0.013, 0)

func _ring_mat() -> StandardMaterial3D:
	var r := StandardMaterial3D.new()
	r.albedo_color = Color(0.9, 0.55, 0.85, 0.38)
	r.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	r.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	r.disable_fog = true
	return r
