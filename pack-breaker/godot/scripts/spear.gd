class_name Spear
extends Node3D
## A thrown spear. The simulated point is the stone tip; the model trails behind it.

var vel := Vector3.ZERO
var tip := Vector3.ZERO
var wind := 0.0
var flying := false
var tip_len := 1.17
var age := 0.0


static func make_model(tier: int) -> Node3D:
	var root := Node3D.new()
	var shaft := MeshInstance3D.new()
	shaft.mesh = Looks.prop_mesh("Shaft")
	shaft.material_override = Looks.vcol(0.8)
	root.add_child(shaft)
	var tip_mi := MeshInstance3D.new()
	var tip_name: String = Data.TIERS[tier]["tip"]
	tip_mi.mesh = Looks.prop_mesh(tip_name)
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.12 if tip_name == "TipObsidian" else 0.55
	m.metallic_specular = 0.8 if tip_name == "TipObsidian" else 0.5
	tip_mi.material_override = m
	root.add_child(tip_mi)
	return root


func setup(tier: int, p: Vector3, v: Vector3, w: float) -> void:
	add_child(make_model(tier))
	tip_len = 0.95 + [0.2, 0.22, 0.26, 0.29][tier]
	tip = p
	vel = v
	wind = w
	flying = true
	_orient()


## Advance one step; returns the segment the tip swept this step.
func step(dt: float) -> Array:
	var p0 := tip
	var acc := Vector3(wind, -Data.GRAVITY, 0.0)
	tip += vel * dt + acc * (0.5 * dt * dt)   # exact for constant acceleration
	vel += acc * dt
	age += dt
	_orient()
	return [p0, tip]


func _orient() -> void:
	var f := vel.normalized()
	var up := Vector3.UP if absf(f.y) < 0.98 else Vector3.FORWARD
	global_transform = Transform3D(Basis.looking_at(f, up), tip - f * tip_len)


func stick(depth: float) -> void:
	flying = false
	tip += vel.normalized() * depth
	_orient()
