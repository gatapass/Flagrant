extends RefCounted
## Construit les personnages et les armes à partir de formes simples et propres.
const GENDER := ["Homme", "Femme"]
const OUTFIT := ["Laser Game", "Skate", "Survêt", "Pilote", "Fitness", "Rockeur"]
const SKIN := ["Clair", "Pêche", "Miel", "Ambre", "Brun", "Ébène"]
const SKIN_C := ["f6d7c3", "eebd9b", "d9a071", "b87a4b", "8a5633", "5a3825"]
const HAIR := ["Brosse", "Mèche", "Queue haute", "Crête", "Permanente", "Rasé"]
const HAIRC := ["Noir", "Châtain", "Blond", "Roux", "Rose", "Bleu"]
const HAIR_C := ["25222b", "6b432b", "e6c068", "c4552d", "ff7ab8", "4b7bff"]
const OUT_C := [["15161f", "f4e04a"], ["2b3350", "ffe23a"], ["2a1f4a", "ff3fa4"], ["1a1c28", "f7d038"], ["3a1b5c", "ff4fb0"], ["1f2c4d", "ffd23f"]]

static var mats := {}
static func mat(c: Color, rough := 0.6, metal := 0.0, glow := 0.0) -> StandardMaterial3D:
	var k := "%s%.2f%.2f%.2f" % [c.to_html(), rough, metal, glow]
	if mats.has(k): return mats[k]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	m.rim_enabled = true
	m.rim = 0.25
	if glow > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = glow
	mats[k] = m
	return m

static func add(p: Node3D, mesh: Mesh, m: Material, pos := Vector3.ZERO, rot := Vector3.ZERO, sc := Vector3.ONE) -> MeshInstance3D:
	var i := MeshInstance3D.new()
	i.mesh = mesh
	i.material_override = m
	i.position = pos
	i.rotation_degrees = rot
	i.scale = sc
	p.add_child(i)
	return i
static func cap(r: float, h: float) -> CapsuleMesh:
	var m := CapsuleMesh.new()
	m.radius = r
	m.height = maxf(h, r * 2.0)
	m.radial_segments = 20
	m.rings = 5
	return m
static func ball(r: float, hemi := false) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = r
	m.height = r if hemi else r * 2.0
	m.is_hemisphere = hemi
	m.radial_segments = 24
	m.rings = 12
	return m
static func cyl(r0: float, r1: float, h: float) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.bottom_radius = r0
	m.top_radius = r1
	m.height = h
	m.radial_segments = 24
	m.rings = 1
	return m
static func box(x: float, y: float, z: float) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = Vector3(x, y, z)
	return m
static func tor(a: float, b: float) -> TorusMesh:
	var m := TorusMesh.new()
	m.inner_radius = a
	m.outer_radius = b
	m.rings = 28
	m.ring_segments = 10
	return m

const AVA := preload("res://shaders/avatar.gdshader")
const Avatar := preload("res://scripts/avatar.gd")
static func grain() -> Texture2D: return preload("res://scripts/world.gd").tex("grain")
static func paint(team: Color, acc: Color, base := Color("15161f"), glow = null, weave := 1.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = AVA
	m.set_shader_parameter("team", team)
	m.set_shader_parameter("accent", acc)
	m.set_shader_parameter("base", base)
	m.set_shader_parameter("glow", glow if glow != null else team.lightened(0.25))
	m.set_shader_parameter("grain", grain())
	m.set_shader_parameter("weave", weave)
	return m
static func mesh(n: String) -> Mesh: return load("res://models/%s.res" % n)

## Personnage complet : pieds à y=0, regarde vers -Z
static func body(lk: Array, team: Color) -> Node3D:
	var a := Avatar.new()
	a.build(lk, team)
	return a
static func animate(b: Node3D, phase: float, sp: float, air: bool, pitch: float, dir := Vector2(0, -1)) -> void:
	b.animate(phase, sp, air, pitch, dir)

## Arme : origine à la poignée, canon vers -Z. Méta "tip" = bout du canon.
const TIP := {1: -0.25, 2: -0.415, 3: -0.35, 4: -0.39, 5: -0.365, 6: -0.545, 7: -0.33, 8: -0.35, 9: -0.49}
const TIPY := {1: 0.038, 2: 0.043, 3: 0.045, 4: 0.04, 5: 0.06, 6: 0.036, 7: 0.036, 8: 0.036, 9: 0.036}
## Dessous du garde-main : là où se pose la paume gauche (le pistolet se tient à deux mains sur la crosse)
const FORE := {1: Vector3(-0.036, -0.062, -0.004), 2: Vector3(0, -0.044, -0.205), 3: Vector3(0, -0.025, -0.17), 4: Vector3(0, -0.040, -0.135), 5: Vector3(0, -0.060, -0.175), 6: Vector3(0, -0.040, -0.150), 7: Vector3(0, -0.040, -0.215), 8: Vector3(0, -0.040, -0.125), 9: Vector3(0, -0.038, -0.150)}
const GUN_C := {1: ["ff4f9a", "ffe14a"], 2: ["7a3cff", "ff5a3c"], 3: ["ff3fa4", "2fd6e8"], 4: ["ff8a1f", "3a2a6a"], 5: ["ff3b3b", "ffd23f"], 6: ["5a35d6", "ffb02e"], 7: ["12b886", "ff4fb0"], 8: ["3b1f8f", "2fd6e8"], 9: ["ff2f92", "ffe14a"]}
static func gun(w: int) -> Node3D:
	var D := preload("res://scripts/data.gd")
	var g := Node3D.new()
	var i := MeshInstance3D.new()
	i.mesh = mesh("gun%d" % w)
	i.material_override = paint(Color(GUN_C[w][0]), Color(GUN_C[w][1]), Color("20222e"), Color(D.W[w].col), 0.0)
	i.layers = 2
	g.add_child(i)
	g.set_meta("tip", Vector3(0, TIPY[w], TIP[w]))
	g.set_meta("w", w)
	return g
static func arms(lk: Array, team: Color) -> Node3D:
	var a := Avatar.new()
	a.build(lk, team, true)
	return a
