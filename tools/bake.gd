extends SceneTree
## Convertit tools/raw/*.bin en maillages Godot compresses (avec niveaux de detail).
## Usage : godot --headless --path . --script res://tools/bake.gd -- [prefixe]
func _init() -> void:
	var flt := OS.get_cmdline_user_args()
	var d := ProjectSettings.globalize_path("res://tools/raw/")
	for f in DirAccess.get_files_at(d):
		if f.ends_with(".bin") and (flt.is_empty() or f.begins_with(flt[0])): _one(d + f, f.get_basename())
	quit()
func _one(p: String, n: String) -> void:
	var f := FileAccess.open(p, FileAccess.READ)
	if n.begins_with("map_"):
		_map(f, n.trim_prefix("map_"))
		return
	var nv := f.get_32()
	var ni := f.get_32()
	var pos := f.get_buffer(nv * 12)
	var nor := f.get_buffer(nv * 12).to_float32_array()
	var c := f.get_buffer(nv * 4)
	var c0 := f.get_buffer(nv * 4)
	var ao := f.get_buffer(nv * 4).to_float32_array()
	var bo := f.get_buffer(nv * 16).to_int32_array()
	var we := f.get_buffer(nv * 16).to_float32_array()
	var ix := f.get_buffer(ni * 4).to_int32_array()
	var pf := pos.to_float32_array()
	var V := PackedVector3Array(); V.resize(nv)
	var N := PackedVector3Array(); N.resize(nv)
	var C := PackedColorArray(); C.resize(nv)
	var U := PackedVector2Array(); U.resize(nv)
	for i in nv:
		V[i] = Vector3(pf[i * 3], pf[i * 3 + 1], pf[i * 3 + 2])
		N[i] = Vector3(nor[i * 3], nor[i * 3 + 1], nor[i * 3 + 2])
		C[i] = Color8(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3])
		U[i] = Vector2(ao[i], 0)
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = V
	a[Mesh.ARRAY_NORMAL] = N
	a[Mesh.ARRAY_COLOR] = C
	a[Mesh.ARRAY_TEX_UV] = U
	a[Mesh.ARRAY_INDEX] = ix
	a[Mesh.ARRAY_CUSTOM0] = c0
	a[Mesh.ARRAY_CUSTOM1] = pf
	var fl := (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	if not n.begins_with("gun"):
		a[Mesh.ARRAY_BONES] = bo
		a[Mesh.ARRAY_WEIGHTS] = we
	_save(a, fl, null, "res://models/%s.res" % n, true)
func _save(a: Array, fl: int, _m, path: String, lod: bool) -> void:
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, null, "", fl)
	if lod: im.generate_lods(40, 60, [])
	var am := im.get_mesh()
	print(path, " ", ResourceSaver.save(am, path, ResourceSaver.FLAG_COMPRESS))
func _map(f: FileAccess, k: String) -> void:
	var out := ArrayMesh.new()
	for q in f.get_32():
		var n := f.get_buffer(f.get_32()).get_string_from_utf8()
		var nv := f.get_32()
		var ni := f.get_32()
		var p := f.get_buffer(nv * 12).to_float32_array()
		var no := f.get_buffer(nv * 12).to_float32_array()
		var u := f.get_buffer(nv * 8).to_float32_array()
		var c := f.get_buffer(nv * 4)
		var l := f.get_buffer(nv * 12).to_float32_array()
		var ix := f.get_buffer(ni * 4).to_int32_array()
		var V := PackedVector3Array(); V.resize(nv)
		var N := PackedVector3Array(); N.resize(nv)
		var C := PackedColorArray(); C.resize(nv)
		var U := PackedVector2Array(); U.resize(nv)
		for i in nv:
			V[i] = Vector3(p[i * 3], p[i * 3 + 1], p[i * 3 + 2])
			N[i] = Vector3(no[i * 3], no[i * 3 + 1], no[i * 3 + 2])
			C[i] = Color8(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3])
			U[i] = Vector2(u[i * 2], u[i * 2 + 1])
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = V
		a[Mesh.ARRAY_NORMAL] = N
		a[Mesh.ARRAY_COLOR] = C
		a[Mesh.ARRAY_TEX_UV] = U
		a[Mesh.ARRAY_CUSTOM0] = l
		a[Mesh.ARRAY_INDEX] = ix
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		out.surface_set_name(out.get_surface_count() - 1, n)
	print(k, " ", ResourceSaver.save(out, "res://models/map_%s.res" % k, ResourceSaver.FLAG_COMPRESS))
