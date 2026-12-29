extends Node3D
## Personnage articulé : squelette, course avec pieds posés au sol, mains sur l'arme.
const L := preload("res://scripts/look.gd")
static var rig := {}
var sk: Skeleton3D
var J := []
var par := []
var ix := {}
var R := []
var hold: Node3D
var gun_w := 0
var drop := 0.0
var airk := 0.0
var lean := Vector2.ZERO
var mat: ShaderMaterial
var idle := 0.0
var duck := 0.0  # 0 debout, 1 accroupi
var slide := 0.0

func build(lk: Array, team: Color, fp := false) -> void:
	if rig.is_empty(): rig = JSON.parse_string(FileAccess.get_file_as_string("res://models/rig.json"))
	par = rig.parents
	sk = Skeleton3D.new()
	add_child(sk)
	for i in rig.bones.size():
		var q: Array = rig.joints[lk[0]][i]
		J.append(Vector3(q[0], q[1], q[2]))
		ix[rig.bones[i]] = i
		sk.add_bone(rig.bones[i])
	var skin := Skin.new()
	for i in J.size():
		var p := int(par[i])
		if p >= 0: sk.set_bone_parent(i, p)
		var o: Vector3 = J[i] - (J[p] if p >= 0 else Vector3.ZERO)
		sk.set_bone_rest(i, Transform3D(Basis.IDENTITY, o))
		sk.set_bone_pose_position(i, o)
		skin.add_bind(i, Transform3D(Basis.IDENTITY, -J[i]))
		R.append(Basis.IDENTITY)
	var oc: Array = L.OUT_C[lk[1]]
	mat = L.paint(team, Color(oc[1]), Color(oc[0]))
	mat.set_shader_parameter("skin", Color(L.SKIN_C[lk[2]]))
	mat.set_shader_parameter("hair", Color(L.HAIR_C[lk[4]]))
	var parts := ["body%d_%d" % [lk[0], lk[1]], "head%d" % lk[0], "gear%d" % lk[1]]
	if lk[3] != 5 and not lk[1] in [1, 3]: parts.append("hair%d" % lk[3])
	if fp:
		parts = ["arms%d_%d" % [lk[0], lk[1]]]
		mat.set_shader_parameter("near", 1.0)
	for n in parts:
		var m := MeshInstance3D.new()
		m.mesh = L.mesh(n)
		m.skin = skin
		m.material_override = mat
		m.layers = 2
		m.lod_bias = 3.0
		sk.add_child(m)
		m.skeleton = NodePath("..")
	hold = Node3D.new()
	hold.child_entered_tree.connect(func(n): gun_w = n.get_meta("w", 0))
	add_child(hold)
	set_meta("hand", hold)
	animate(0.0, 0.0, false, 0.0, Vector2(0, -1))

func _bone(i: int, b: Basis) -> void:
	R[i] = b
	var p := int(par[i])
	sk.set_bone_pose_rotation(i, ((R[p] as Basis).inverse() * b if p >= 0 else b).get_rotation_quaternion())

static func _aim(a: Vector3, b: Vector3) -> Basis:
	return Basis(Quaternion(a.normalized(), b.normalized()))

## IK à deux os. o : origine, t : cible, pole : où pointe l'articulation. Renvoie [basis haut, basis bas]
func _ik(o: Vector3, t: Vector3, a: Vector3, b: Vector3, pole: Vector3) -> Array:
	var la := a.length()
	var lb := b.length()
	var d := t - o
	var l := clampf(d.length(), absf(la - lb) + 0.01, la + lb - 0.002)
	var n := d.normalized()
	var pp := (pole - n * pole.dot(n)).normalized()
	var ca := clampf((la * la + l * l - lb * lb) / (2.0 * la * l), -1.0, 1.0)
	var mid := o + n * la * ca + pp * la * sqrt(1.0 - ca * ca)
	var end := o + n * l
	# repère complet pour éviter toute torsion
	var rx := a.cross(b)
	var side := n.cross(pp).normalized()
	return [mid, end, side, rx]

func _limb(ia: int, ib: int, o: Vector3, t: Vector3, a: Vector3, b: Vector3, pole: Vector3, fwd_rest: Vector3) -> void:
	var r := _ik(o, t, a, b, pole)
	var mid: Vector3 = r[0]
	var n: Vector3 = r[2]
	for q in [[ia, a, mid - o], [ib, b, r[1] - mid]]:
		# repère au repos (axe de l'os + avant) vers repère voulu (axe + pôle)
		var y0: Vector3 = q[1].normalized()
		var x0 := y0.cross(fwd_rest).normalized()
		var y1: Vector3 = q[2].normalized()
		var x1 := n
		x1 = (x1 - y1 * x1.dot(y1)).normalized()
		var A := Basis(x0, y0, x0.cross(y0))
		var B := Basis(x1, y1, x1.cross(y1))
		_bone(q[0], B * A.inverse())

func animate(phase: float, sp: float, air: bool, pitch: float, dir := Vector2(0, -1)) -> void:
	idle += 0.016
	airk = move_toward(airk, 1.0 if air else 0.0, 0.14)
	var run := clampf(sp, 0.0, 1.1) * (1.0 - airk)
	lean = lean.lerp(dir * run, 0.18)
	var br := sin(idle * 1.9)
	# ---- jambes : appui au sol 38 % du cycle, vol le reste
	var foot := []
	for s in 2:
		var u := fposmod(phase / TAU + 0.5 * s, 1.0)
		var z := 0.0
		var y := 0.0
		var tilt := 0.0
		var S := 0.52 * clampf(sp, 0.35, 1.0)
		if u < 0.38:
			z = lerpf(-S, S, u / 0.38)
			tilt = maxf(0.0, (u / 0.38 - 0.62)) * 1.6
			y = maxf(0.0, (u / 0.38 - 0.62)) * 0.12
		else:
			var k := (u - 0.38) / 0.62
			z = lerpf(S, -S, k * k * (3.0 - 2.0 * k))
			y = sin(k * PI) * 0.30 + (1.0 - k) * 0.05
			tilt = (1.0 - k) * 0.95 - k * 0.25
		foot.append([Vector3(-dir.x * z, y, -dir.y * z) * run, tilt * run])
	var dk := duck * (1.0 - airk)
	var hy := -0.40 * dk - 0.16 * slide * dk - 0.035 - 0.075 * run + absf(cos(phase)) * 0.045 * run
	var hz := 0.0
	var hp: Vector3 = J[0] + Vector3(0, hy + br * 0.004 * (1.0 - run) + airk * 0.04, hz)
	var turn := clampf(lean.x * -lean.y * 1.2, -0.7, 0.7)
	var hb := Basis(Vector3.UP, -turn * 0.55 + sin(phase) * 0.10 * run) * Basis(Vector3.FORWARD, lean.x * 0.10) * Basis(Vector3.RIGHT, lean.y * 0.10)
	_bone(0, hb)
	sk.set_bone_pose_position(0, hp)
	var tb := Basis(Vector3.RIGHT, -0.32 * dk + 0.62 * slide * dk) * Basis(Vector3.FORWARD, lean.x * 0.06) * Basis(Vector3.RIGHT, lean.y * 0.13 - 0.05 + pitch * 0.22)
	_bone(1, hb.slerp(tb, 0.5))
	var cb := Basis(Vector3.UP, 0.30 - sin(phase) * 0.05 * run) * tb * Basis(Vector3.RIGHT, br * 0.012 + pitch * 0.18)
	_bone(2, cb)
	var pos := [hp]
	pos.resize(16)
	for i in [1, 2, 3, 4, 7]:
		var p := int(par[i])
		pos[i] = pos[p] + (R[p] as Basis) * (J[i] - J[p])
	_bone(3, Basis(Vector3.RIGHT, clampf(pitch, -0.9, 0.9) * 0.75) * Basis(Vector3.FORWARD, -0.05))
	for s in 2:
		var t := 10 + s * 3
		var o: Vector3 = hp + hb * (J[t] - J[0])
		var rest: Vector3 = J[t + 2] + Vector3((-1 if s == 0 else 1) * 0.035, 0, (-0.10 if s == 0 else 0.10)) * (1.0 - run)
		var tg: Vector3 = rest + foot[s][0]
		var up := o + Vector3((-1 if s == 0 else 1) * 0.03, -0.52 if s == 0 else -0.68, -0.30 if s == 0 else 0.16)
		tg = tg.lerp(up, airk)
		if dk > 0.01:
			var kn: Vector3 = J[t + 2] + Vector3((-1 if s == 0 else 1) * 0.05, 0.0, -0.24 if s == 0 else 0.30) + foot[s][0] * 0.6
			if s == 1: kn.y += 0.06
			kn = kn.lerp(J[t + 2] + Vector3((-1 if s == 0 else 1) * 0.04, 0.02 if s == 0 else 0.05, -0.80 if s == 0 else -0.28), slide)
			tg = tg.lerp(kn, dk)
		var fd := Vector3(0, 0, -1).rotated(Vector3.UP, -turn * 0.7 + (0.22 if s == 0 else -0.30) * (1.0 - run))
		_limb(t, t + 1, o, tg, J[t + 1] - J[t], J[t + 2] - J[t + 1], fd + Vector3((-1 if s == 0 else 1) * 0.12, 0, 0), Vector3.FORWARD)
		_bone(t + 2, Basis(Vector3.UP, fd.signed_angle_to(Vector3.FORWARD, Vector3.DOWN)) * Basis(Vector3.RIGHT, -foot[s][1] * (1.0 - airk) - airk * 0.55))
	# ---- arme tenue à deux mains, bien devant l'épaule droite
	var gb := Basis(Vector3.RIGHT, pitch)
	cb = R[2]
	var sr: Vector3 = pos[7]
	var big := gun_w in [5]
	var gp := Vector3(sr.x - 0.055, sr.y - (0.10 if not big else 0.05), sr.z) + gb * Vector3(0, -0.035 + br * 0.003, -0.30 if gun_w != 1 else -0.40)
	gp += Vector3(sin(phase) * 0.012, absf(cos(phase)) * 0.014, 0) * run
	if gun_w == 0: gp.y -= 0.05
	hold.transform = Transform3D(gb, gp)
	for s in 2:
		var a := 4 + s * 3
		var ad: Vector3 = (J[a + 1] - J[a]).normalized()
		var side := -1.0 if s == 0 else 1.0
		# main : fing = doigts, thumb = côté pouce ; la paume regarde alors vers l'arme
		var fing := Vector3(-0.04, -0.10, -1.0)
		var thumb := Vector3(0.0, 1.0, -0.22)
		var touch := Vector3(0.0165, -0.056, 0.030)
		if s == 0:
			touch = L.FORE.get(gun_w, Vector3(0, -0.04, -0.15))
			if gun_w != 1: # paume dessous, doigts qui remontent de l'autre côté
				fing = Vector3(0.90, 0.10, -0.42)
				thumb = Vector3(-0.42, 0.0, -0.90)
			else: fing = Vector3(0.10, -0.12, -1.0)
		fing = (gb * fing).normalized()
		thumb = gb * thumb
		thumb = (thumb - fing * thumb.dot(fing)).normalized()
		var A := Basis(ad, Vector3.FORWARD, ad.cross(Vector3.FORWARD))
		var B := Basis(fing, thumb, fing.cross(thumb))
		var hb2 := B * A.inverse()
		var pn := fing.cross(thumb) * -side
		# milieu de la paume à 5,2 cm du poignet, 1,4 cm d'épaisseur
		var wr: Vector3 = gp + gb * touch - fing * 0.052 - pn * 0.015
		_limb(a, a + 1, pos[a], wr, J[a + 1] - J[a], J[a + 2] - J[a + 1], Vector3(side * 0.42, -1.0, 0.2), Vector3.FORWARD)
		_bone(a + 2, hb2)
