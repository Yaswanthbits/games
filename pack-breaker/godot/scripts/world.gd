class_name World
extends Node3D
## Builds the hunting ground for a biome: sky, sun, fog, terrain, grass, trees, rocks,
## the palisade the hunter defends and the camp behind him.

const BIOMES := {
	"meadow": {
		"sun_dir": Vector2(-35.0, 28.0), "sun": Color(1.0, 0.92, 0.8), "sun_e": 1.35, "amb_e": 0.9,
		"zenith": Color(0.22, 0.42, 0.75), "horizon": Color(0.72, 0.81, 0.9), "sky_ground": Color(0.32, 0.36, 0.3),
		"clouds": 0.42, "cloud": Color(1.0, 0.98, 0.96), "cloud_shadow": Color(0.62, 0.67, 0.74),
		"fog": Color(0.68, 0.77, 0.87), "fog_d": 0.0032,
		"ground": [Color(0.2, 0.3, 0.1), Color(0.3, 0.32, 0.15), Color(0.42, 0.42, 0.4), Color(0.4, 0.34, 0.22)],
		"snow": 70.0, "grass": [Color(0.12, 0.22, 0.06), Color(0.5, 0.62, 0.24)], "grass_h": 0.42, "grass_n": 1.0,
		"trees": ["Pine1", "Pine2", "Pine1"], "tree_n": 70, "falling": false,
	},
	"steppe": {
		"sun_dir": Vector2(-50.0, 11.0), "sun": Color(1.0, 0.7, 0.42), "sun_e": 1.45, "amb_e": 0.75,
		"zenith": Color(0.26, 0.33, 0.58), "horizon": Color(0.98, 0.7, 0.45), "sky_ground": Color(0.4, 0.3, 0.2),
		"clouds": 0.38, "cloud": Color(1.0, 0.8, 0.62), "cloud_shadow": Color(0.55, 0.45, 0.5),
		"fog": Color(0.82, 0.68, 0.58), "fog_d": 0.0024,
		"ground": [Color(0.42, 0.33, 0.18), Color(0.5, 0.4, 0.24), Color(0.48, 0.4, 0.33), Color(0.46, 0.36, 0.22)],
		"snow": 999.0, "grass": [Color(0.3, 0.24, 0.1), Color(0.86, 0.72, 0.4)], "grass_h": 0.46, "grass_n": 0.95,
		"trees": ["DeadTree", "DeadTree", "Pine2"], "tree_n": 30, "falling": false,
	},
	"tundra": {
		"sun_dir": Vector2(-20.0, 20.0), "sun": Color(0.86, 0.9, 1.0), "sun_e": 0.85, "amb_e": 1.05,
		"zenith": Color(0.5, 0.57, 0.67), "horizon": Color(0.8, 0.84, 0.88), "sky_ground": Color(0.7, 0.72, 0.75),
		"clouds": 0.82, "cloud": Color(0.9, 0.92, 0.95), "cloud_shadow": Color(0.62, 0.66, 0.72),
		"fog": Color(0.78, 0.82, 0.86), "fog_d": 0.0075,
		"ground": [Color(0.86, 0.89, 0.93), Color(0.74, 0.78, 0.83), Color(0.4, 0.4, 0.42), Color(0.62, 0.6, 0.56)],
		"snow": 25.0, "grass": [Color(0.32, 0.3, 0.22), Color(0.7, 0.66, 0.52)], "grass_h": 0.32, "grass_n": 0.35,
		"trees": ["Pine1", "Pine2", "DeadTree"], "tree_n": 45, "falling": true,
	},
}

var biome := ""
var quality := 2
var env: Environment
var world_env: WorldEnvironment
var sun: DirectionalLight3D
var noise := FastNoiseLite.new()
var mnoise := FastNoiseLite.new()
var fire_light: OmniLight3D
var _t := 0.0


func _ready() -> void:
	noise.seed = 11
	noise.frequency = 0.012
	noise.fractal_octaves = 4
	mnoise.seed = 3
	mnoise.frequency = 0.008
	mnoise.fractal_octaves = 5


func _process(dt: float) -> void:
	_t += dt
	if fire_light:
		fire_light.light_energy = 2.2 + 0.5 * sin(_t * 13.0) + 0.3 * sin(_t * 23.0 + 1.0)


func build(b: String, q: int) -> void:
	if b == biome and q == quality:
		return
	biome = b
	quality = q
	for c in get_children():
		c.queue_free()
	fire_light = null
	var B: Dictionary = BIOMES[b]
	_environment(B)
	_terrain(B)
	_grass(B)
	_scatter(B)
	_palisade()
	_camp()
	if B["falling"]:
		_snowfall()


# ------------------------------------------------------------------ height field

func height_at(x: float, z: float) -> float:
	var dx: float = maxf(0.0, absf(x) - 24.0)
	var dz: float = maxf(0.0, maxf(z - 16.0, -z - 105.0))
	var d := sqrt(dx * dx + dz * dz)
	var hills := (noise.get_noise_2d(x, z) * 0.5 + 0.5) * 16.0 * smoothstep(0.0, 60.0, d)
	var r := Vector2(x, z + 40.0).length()
	var peaks := pow(mnoise.get_noise_2d(x, z) * 0.5 + 0.5, 1.5) * 190.0 * smoothstep(200.0, 380.0, r)
	return hills + peaks


# ------------------------------------------------------------------ sky, light, fog

func _environment(B: Dictionary) -> void:
	var sky_mat := ShaderMaterial.new()
	sky_mat.shader = preload("res://shaders/sky.gdshader")
	sky_mat.set_shader_parameter("zenith", B["zenith"])
	sky_mat.set_shader_parameter("horizon", B["horizon"])
	sky_mat.set_shader_parameter("ground", B["sky_ground"])
	sky_mat.set_shader_parameter("sun_col", B["sun"])
	sky_mat.set_shader_parameter("cloud_col", B["cloud"])
	sky_mat.set_shader_parameter("cloud_shadow", B["cloud_shadow"])
	sky_mat.set_shader_parameter("cloud_cover", B["clouds"])
	var cn := NoiseTexture2D.new()
	cn.seamless = true
	cn.width = 256
	cn.height = 256
	var fn := FastNoiseLite.new()
	fn.frequency = 0.012
	fn.fractal_octaves = 5
	cn.noise = fn
	sky_mat.set_shader_parameter("clouds", cn)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_64
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = B["amb_e"]
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.05
	env.fog_enabled = true
	env.fog_light_color = B["fog"]
	env.fog_density = B["fog_d"]
	env.fog_sky_affect = 0.25
	env.fog_aerial_perspective = 0.6
	env.glow_enabled = quality > 0
	env.glow_intensity = 0.55
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.1
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.12
	env.adjustment_contrast = 1.06
	world_env = WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-B["sun_dir"].y, B["sun_dir"].x, 0)
	sun.light_color = B["sun"]
	sun.light_energy = B["sun_e"]
	sun.light_angular_distance = 0.6
	sun.shadow_enabled = quality > 0
	sun.shadow_blur = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 95.0 if quality > 1 else 60.0
	sun.directional_shadow_split_1 = 0.22
	add_child(sun)


# ------------------------------------------------------------------ terrain

func _terrain(B: Dictionary) -> void:
	var N := 150
	var size := 1000.0
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hs := PackedFloat32Array()
	hs.resize((N + 1) * (N + 1))
	var xs := PackedFloat32Array()
	for i in N + 1:
		# denser columns/rows near the playing field
		var u := float(i) / N * 2.0 - 1.0
		xs.append(signf(u) * pow(absf(u), 1.6) * size * 0.5)
	for j in N + 1:
		for i in N + 1:
			hs[j * (N + 1) + i] = height_at(xs[i], xs[j] - 40.0)
	for j in N + 1:
		for i in N + 1:
			var x := xs[i]
			var z := xs[j] - 40.0
			var h := hs[j * (N + 1) + i]
			var hx := hs[j * (N + 1) + mini(i + 1, N)] - hs[j * (N + 1) + maxi(i - 1, 0)]
			var hz := hs[mini(j + 1, N) * (N + 1) + i] - hs[maxi(j - 1, 0) * (N + 1) + i]
			var dx: float = xs[mini(i + 1, N)] - xs[maxi(i - 1, 0)]
			var dz: float = xs[mini(j + 1, N)] - xs[maxi(j - 1, 0)]
			var n := Vector3(-hx / dx, 1.0, -hz / dz).normalized()
			var rock := smoothstep(0.86, 0.7, n.y)
			var path := clampf(1.0 - Vector2(x * 0.18, (z + 2.0) * 0.3).length(), 0.0, 1.0)
			path = max(path, clampf(1.0 - abs(z - Data.CAMP_Z) * 0.35, 0.0, 1.0) * clampf(1.0 - (abs(x) - 15.0) * 0.3, 0.0, 1.0))
			var snow := smoothstep(B["snow"], B["snow"] + 25.0, h) * (1.0 - rock * 0.6)
			st.set_color(Color(rock, path, snow))
			st.set_normal(n)
			st.set_uv(Vector2(x, z) * 0.1)
			st.add_vertex(Vector3(x, h, z))
	for j in N:
		for i in N:
			var a := j * (N + 1) + i
			st.add_index(a)
			st.add_index(a + 1)
			st.add_index(a + N + 1)
			st.add_index(a + 1)
			st.add_index(a + N + 2)
			st.add_index(a + N + 1)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/terrain.gdshader")
	var det := NoiseTexture2D.new()
	det.seamless = true
	det.width = 256
	det.height = 256
	var dn := FastNoiseLite.new()
	dn.frequency = 0.03
	dn.fractal_octaves = 4
	det.noise = dn
	det.generate_mipmaps = true
	mat.set_shader_parameter("detail", det)
	var g: Array = B["ground"]
	mat.set_shader_parameter("col_a", g[0])
	mat.set_shader_parameter("col_b", g[1])
	mat.set_shader_parameter("col_c", g[2])
	mat.set_shader_parameter("col_path", g[3])
	mi.material_override = mat
	add_child(mi)


# ------------------------------------------------------------------ grass

func _clump_mesh(h: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for b in 7:
		var a := rng.randf() * TAU
		var off := Vector3(rng.randf_range(-0.12, 0.12), 0, rng.randf_range(-0.12, 0.12))
		var hh := h * rng.randf_range(0.55, 1.1)
		var w := rng.randf_range(0.025, 0.04)
		var side := Vector3(cos(a), 0, sin(a)) * w
		var lean := Vector3(-sin(a), 0, cos(a)) * rng.randf_range(0.05, 0.2) * hh
		var shade := rng.randf_range(0.8, 1.1)
		var rows := []
		for k in 3:
			var t := float(k) / 2.0
			var c := off + Vector3(0, hh * t, 0) + lean * t * t
			var ww := 1.0 - t * 0.85
			rows.append([c - side * ww, c + side * ww, t])
		for k in 2:
			var r0: Array = rows[k]
			var r1: Array = rows[k + 1]
			var quad := [[r0[0], r0[2]], [r0[1], r0[2]], [r1[1], r1[2]], [r0[0], r0[2]], [r1[1], r1[2]], [r1[0], r1[2]]]
			for q in quad:
				st.set_color(Color(shade, shade, shade))
				st.set_uv(Vector2(0, q[1]))
				st.set_normal(Vector3(cos(a + PI / 2), 0.4, sin(a + PI / 2)).normalized())
				st.add_vertex(q[0])
	return st.commit()


func _grass(B: Dictionary) -> void:
	var count := int([900, 2600, 5200][quality] * float(B["grass_n"]))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = _clump_mesh(B["grass_h"])
	mm.instance_count = count
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	for i in count:
		var x: float
		var z: float
		while true:
			z = lerpf(14.0, -115.0, pow(rng.randf(), 1.25))
			x = rng.randfn(0.0, 16.0 + absf(z) * 0.12)
			if not (absf(x) < 1.6 and absf(z) < 2.0):
				break
		var s := rng.randf_range(0.7, 1.35)
		var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s * rng.randf_range(0.8, 1.2), s))
		mm.set_instance_transform(i, Transform3D(basis, Vector3(x, height_at(x, z) - 0.02, z)))
		var v := rng.randf_range(0.82, 1.12)
		mm.set_instance_color(i, Color(v, v * rng.randf_range(0.95, 1.05), v))
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/grass.gdshader")
	var gc: Array = B["grass"]
	mat.set_shader_parameter("base_col", gc[0])
	mat.set_shader_parameter("tip_col", gc[1])
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)


# ------------------------------------------------------------------ trees, rocks

func _multi(mesh_name: String, xforms: Array, mat: Material, shadows := true) -> void:
	if xforms.is_empty():
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = Looks.prop_mesh(mesh_name)
	mm.instance_count = xforms.size()
	for i in xforms.size():
		mm.set_instance_transform(i, xforms[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)


func _scatter(B: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	var trees := {}
	var kinds: Array = B["trees"]
	for i in int(B["tree_n"]):
		var side := -1.0 if rng.randf() < 0.5 else 1.0
		var x := side * rng.randf_range(30.0, 150.0)
		var z := rng.randf_range(-230.0, 70.0)
		var kind: String = kinds[rng.randi() % kinds.size()]
		var s := rng.randf_range(0.8, 1.5)
		var t := Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), Vector3(x, height_at(x, z) - 0.2, z))
		if not trees.has(kind):
			trees[kind] = []
		trees[kind].append(t)
	for k in trees:
		_multi(k, trees[k], Looks.vcol(0.9))
	var rocks := {"Rock1": [], "Rock2": [], "Rock3": []}
	for i in 46:
		var near := i < 16
		var side := -1.0 if rng.randf() < 0.5 else 1.0
		var x := side * (rng.randf_range(15.0, 28.0) if near else rng.randf_range(25.0, 160.0))
		var z := rng.randf_range(-100.0, 12.0) if near else rng.randf_range(-240.0, 60.0)
		var s := rng.randf_range(0.4, 1.1) if near else rng.randf_range(1.0, 4.0)
		var b := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s * rng.randf_range(0.7, 1.2), s))
		rocks["Rock%d" % (1 + i % 3)].append(Transform3D(b, Vector3(x, height_at(x, z), z)))
	for k in rocks:
		_multi(k, rocks[k], Looks.vcol(0.85))


func _palisade() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	var xf := []
	var x := -16.0
	while x <= 16.0:
		var b := Basis(Vector3.UP, rng.randf_range(-0.15, 0.15)) * Basis(Vector3.RIGHT, deg_to_rad(-32.0 + rng.randf_range(-5, 5)))
		var s := rng.randf_range(0.7, 0.9)
		xf.append(Transform3D(b.scaled(Vector3(1, s, 1)), Vector3(x + rng.randf_range(-0.1, 0.1), -0.3, Data.CAMP_Z + rng.randf_range(-0.15, 0.15))))
		x += rng.randf_range(0.6, 0.85)
	_multi("Stake", xf, Looks.vcol(0.85))


func _camp() -> void:
	var tent := MeshInstance3D.new()
	tent.mesh = Looks.prop_mesh("Tent")
	tent.material_override = Looks.vcol(0.95)
	tent.position = Vector3(-5.5, 0, 9.0)
	tent.rotation.y = 0.6
	add_child(tent)
	var ring := MeshInstance3D.new()
	ring.mesh = Looks.prop_mesh("FireRing")
	ring.material_override = Looks.vcol(0.9)
	ring.position = Vector3(-2.2, 0, 5.5)
	add_child(ring)
	fire_light = OmniLight3D.new()
	fire_light.light_color = Color(1.0, 0.55, 0.22)
	fire_light.omni_range = 9.0
	fire_light.position = ring.position + Vector3(0, 0.6, 0)
	fire_light.shadow_enabled = false
	add_child(fire_light)
	var fire := GPUParticles3D.new()
	fire.amount = 40
	fire.lifetime = 0.9
	fire.position = ring.position + Vector3(0, 0.15, 0)
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.22
	pm.direction = Vector3.UP
	pm.spread = 12.0
	pm.initial_velocity_min = 0.6
	pm.initial_velocity_max = 1.3
	pm.gravity = Vector3(0, 0.6, 0)
	pm.scale_min = 0.5
	pm.scale_max = 1.0
	var curve := CurveTexture.new()
	var cv := Curve.new()
	cv.add_point(Vector2(0, 0.6))
	cv.add_point(Vector2(0.3, 1.0))
	cv.add_point(Vector2(1, 0.0))
	curve.curve = cv
	pm.scale_curve = curve
	var grad := GradientTexture1D.new()
	var gr := Gradient.new()
	gr.set_color(0, Color(1.0, 0.85, 0.4, 1.0))
	gr.set_color(1, Color(0.9, 0.2, 0.05, 0.0))
	grad.gradient = gr
	pm.color_ramp = grad
	fire.process_material = pm
	var quad := QuadMesh.new()
	quad.size = Vector2(0.35, 0.45)
	var fm := StandardMaterial3D.new()
	fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	fm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	fm.vertex_color_use_as_albedo = true
	fm.albedo_texture = preload("res://assets/textures/soft_dot.png")
	fm.albedo_color = Color(2.0, 1.4, 0.8)
	quad.material = fm
	fire.draw_pass_1 = quad
	add_child(fire)


func _snowfall() -> void:
	var p := GPUParticles3D.new()
	p.amount = [200, 500, 900][quality]
	p.lifetime = 9.0
	p.preprocess = 9.0
	p.position = Vector3(0, 14, -22)
	p.visibility_aabb = AABB(Vector3(-40, -20, -50), Vector3(80, 40, 100))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(32, 1, 40)
	pm.direction = Vector3(0.3, -1, 0)
	pm.spread = 15.0
	pm.initial_velocity_min = 0.8
	pm.initial_velocity_max = 1.6
	pm.gravity = Vector3(0.3, -0.6, 0)
	pm.turbulence_enabled = false
	p.process_material = pm
	var quad := QuadMesh.new()
	quad.size = Vector2(0.06, 0.06)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.albedo_texture = preload("res://assets/textures/soft_dot.png")
	m.albedo_color = Color(1, 1, 1, 0.85)
	quad.material = m
	p.draw_pass_1 = quad
	add_child(p)
