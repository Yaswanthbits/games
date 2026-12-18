class_name Looks
extends RefCounted
## Builds and caches materials: fur shell chains for coats, glossy vertex-colour for hard parts.

static var _cache := {}


static func shells_for(quality: int) -> int:
	return [0, 5, 9][clampi(quality, 0, 2)]


static func fur(key: String, p: Dictionary, shells: int) -> ShaderMaterial:
	var ck := "%s/%d" % [key, shells]
	if _cache.has(ck):
		return _cache[ck]
	var shader: Shader = preload("res://shaders/fur.gdshader")
	var strands: Texture2D = preload("res://assets/textures/fur_strands.png")
	var base: ShaderMaterial
	var prev: ShaderMaterial
	for i in shells + 1:
		var m := ShaderMaterial.new()
		m.shader = shader
		m.set_shader_parameter("shell_t", float(i) / maxi(shells, 1) if i > 0 else 0.0)
		m.set_shader_parameter("fur_len", p.get("len", 0.04))
		m.set_shader_parameter("density", p.get("density", 2.5))
		m.set_shader_parameter("droop", p.get("droop", 0.3))
		m.set_shader_parameter("sheen", p.get("sheen", 0.25))
		m.set_shader_parameter("base_dark", 0.62 if shells > 0 else 0.85)
		m.set_shader_parameter("strands", strands)
		if prev:
			prev.next_pass = m
		else:
			base = m
		prev = m
	_cache[ck] = base
	return base


static func hard(rough := 0.45, spec := 0.5) -> ShaderMaterial:
	var ck := "hard/%s/%s" % [rough, spec]
	if not _cache.has(ck):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/hard.gdshader")
		m.set_shader_parameter("rough", rough)
		m.set_shader_parameter("spec", spec)
		_cache[ck] = m
	return _cache[ck]


static func vcol(rough := 0.9) -> StandardMaterial3D:
	var ck := "vcol/%s" % rough
	if not _cache.has(ck):
		var m := StandardMaterial3D.new()
		m.vertex_color_use_as_albedo = true
		m.roughness = rough
		_cache[ck] = m
	return _cache[ck]


## Give a creature mesh its coat (surface 0) and hard parts (surface 1).
static func dress(mi: MeshInstance3D, key: String, fur_params: Dictionary, quality: int, hard_rough := 0.45) -> void:
	mi.set_surface_override_material(0, fur(key, fur_params, shells_for(quality)))
	if mi.mesh.get_surface_count() > 1:
		mi.set_surface_override_material(1, hard(hard_rough))


static func find(root: Node, cls: String) -> Node:
	if root.is_class(cls):
		return root
	for c in root.get_children():
		var r := find(c, cls)
		if r:
			return r
	return null


static func prop_mesh(name: String) -> Mesh:
	var ck := "prop/" + name
	if not _cache.has(ck):
		var scene: Node = preload("res://assets/models/props.glb").instantiate()
		for c in scene.get_children():
			if c is MeshInstance3D:
				_cache["prop/" + c.name] = c.mesh
		scene.free()
	return _cache.get(ck)
