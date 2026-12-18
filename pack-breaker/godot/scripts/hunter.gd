class_name Hunter
extends Node3D
## The player's hunter: aim pose (scrubbed by how long you hold), throw, cheer, hurt.

signal released

const RELEASE_AT := 0.3

var model: Node3D
var skel: Skeleton3D
var anim: AnimationPlayer
var mesh: MeshInstance3D
var held: Node3D
var hand := -1
var state := "idle"
var draw := 0.0
var yaw := 0.0
var pitch := 0.35
var has_spear := true
var _t := 0.0
var _released := false
var tier := 0


func setup(quality: int, p_tier: int) -> void:
	model = preload("res://assets/models/hunter.glb").instantiate()
	add_child(model)
	skel = Looks.find(model, "Skeleton3D")
	anim = Looks.find(model, "AnimationPlayer")
	mesh = Looks.find(model, "MeshInstance3D")
	mesh.set_surface_override_material(0, Looks.fur("hunter", {"len": 0.035, "density": 3.4, "droop": 0.6, "sheen": 0.2}, Looks.shells_for(quality)))
	mesh.set_surface_override_material(1, Looks.hard(0.62, 0.35))
	hand = skel.find_bone("hand.R")
	set_tier(p_tier)
	anim.play("idle")


func set_tier(t: int) -> void:
	tier = t
	if held:
		held.queue_free()
	held = Spear.make_model(t)
	add_child(held)


func aim_dir() -> Vector3:
	return Vector3(-sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))


func release_point() -> Vector3:
	return global_transform * Vector3(0.24, 1.72, -0.35)


func start_draw() -> void:
	if state == "idle" and has_spear:
		state = "draw"
		_t = 0.0
		anim.play("draw", 0.12)
		anim.pause()


func cancel_draw() -> void:
	if state == "draw":
		state = "idle"
		anim.play("idle", 0.25)


func throw() -> void:
	state = "throw"
	_t = 0.0
	_released = false
	anim.play("throw", 0.05)


func cheer() -> void:
	state = "cheer"
	anim.play("cheer", 0.2)


func hurt() -> void:
	state = "hurt"
	anim.play("hurt", 0.1)


func _process(dt: float) -> void:
	_t += dt
	rotation.y = lerp_angle(rotation.y, yaw, minf(1.0, dt * 10.0))
	match state:
		"draw":
			draw = minf(1.0, _t / 0.35)
			anim.seek(draw * anim.current_animation_length * 0.999, true)
		"throw":
			if not _released and _t >= RELEASE_AT:
				_released = true
				released.emit()
			if _t > anim.current_animation_length - 0.05:
				state = "idle"
				anim.play("idle", 0.3)
		"cheer", "hurt":
			if not anim.is_playing():
				state = "idle"
				anim.play("idle", 0.3)
	_place_held()


func _place_held() -> void:
	held.visible = has_spear and not (state == "throw" and _released)
	if hand < 0 or not held.visible:
		return
	var h := skel.global_transform * skel.get_bone_global_pose(hand)
	var dir: Vector3
	match state:
		"draw":
			dir = aim_dir()
		"throw":
			dir = aim_dir()
		_:
			dir = (global_transform.basis * Vector3(0.12, 0.9, -0.5)).normalized()
	var up := Vector3.UP if absf(dir.y) < 0.98 else Vector3.FORWARD
	held.global_transform = Transform3D(Basis.looking_at(dir, up), h.origin + dir * 0.05)
