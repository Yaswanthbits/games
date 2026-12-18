class_name Beast
extends Node3D
## One animal in a pack: movement, special moves, vital spots, damage, death and fleeing.
## Hit volumes come from the model's .json (written by the Blender build) and ride on its bones.

signal died(beast: Beast)
signal reached_camp(beast: Beast)
signal fled(beast: Beast)
signal special(beast: Beast, kind: String)

const LOOK := 0.75          # a spear that touches the hide can still find a vital spot this far ahead
const FLEE_SPEED := 6.5
const WEAK_SIZE := 1.7      # vital spots are drawn and tested this much larger than modelled
const WEAVE_DEG := 14.0
const GIANT := 1.25          # every beast is this much bigger than its modern cousin
const CAPSULE_PAD := 1.15   # hit capsules include the fur
const MARK: Texture2D = preload("res://assets/textures/vital_mark.png")

static var _meta := {}

var species := ""
var sp := {}
var cfg := {}
var role := "A"
var leader := false
var max_hp := 100.0
var hp := 100.0
var base_hp := 100.0
var speed := 1.0
var scale_f := 1.0
var state := "walk"
var state_t := 0.0
var clock := 0.0
var special_in := 5.0
var hobble := 0
var hobble_t := 0.0
var knock_left := 0.0
var seed_f := 0.0
var target := Vector3.ZERO
var velocity := Vector3.ZERO
var front := 1.0
var height := 1.0
var meta := {}

var model: Node3D
var skel: Skeleton3D
var anim: AnimationPlayer
var mesh: MeshInstance3D
var caps := []
var weak := []
var attach := {}
var _flash := 0.0
var _bound := 3.0
var _last_pos := Vector3.ZERO


static func load_meta(sp_name: String) -> Dictionary:
	if not _meta.has(sp_name):
		var f := FileAccess.open("res://assets/models/%s.json" % sp_name, FileAccess.READ)
		_meta[sp_name] = JSON.parse_string(f.get_as_text())
	return _meta[sp_name]


static func _v(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func setup(p_species: String, animal: Dictionary, p_cfg: Dictionary, pos: Vector3, quality: int, rng: RandomNumberGenerator) -> void:
	species = p_species
	sp = Data.SPECIES[species]
	cfg = p_cfg
	role = animal["role"]
	leader = role == "L"
	scale_f = animal["scale"] * GIANT
	max_hp = animal["hp"]
	hp = max_hp
	base_hp = sp["hp"]
	speed = cfg["speed"] * (1.1 if role == "Y" else 1.0) * rng.randf_range(0.95, 1.05)
	meta = load_meta(species)
	model = load("res://assets/models/%s.glb" % species).instantiate()
	add_child(model)
	model.scale = Vector3.ONE * scale_f
	skel = Looks.find(model, "Skeleton3D")
	anim = Looks.find(model, "AnimationPlayer")
	mesh = Looks.find(model, "MeshInstance3D")
	Looks.dress(mesh, species, sp["fur"], quality)
	mesh.layers = 2
	var tint := Color(1, 1, 1)
	if role == "L":
		tint = Color(0.6, 0.53, 0.48)
	elif role == "Y":
		tint = Color(1.12, 1.08, 1.04)
	mesh.set_instance_shader_parameter("tint", tint)
	position = pos
	_last_pos = pos
	target = Vector3(pos.x * 0.6, 0.0, Data.CAMP_Z)
	_face((target - pos).normalized(), 1.0)
	height = float(meta["height"]) * scale_f
	_bound = height * 1.6 + 1.0
	seed_f = rng.randf() * 10.0
	special_in = rng.randf_range(2.5, float(sp["every"]))
	clock = rng.randf() * 10.0
	for c in meta["capsules"]:
		var bi := skel.find_bone(c["bone"])
		var inv := skel.get_bone_global_rest(bi).affine_inverse()
		caps.append({"bone": bi, "a": inv * _v(c["a"]), "b": inv * _v(c["b"]), "r": float(c["r"]), "kind": c["kind"]})
		front = maxf(front, maxf(-_v(c["a"]).z + float(c["r"]), -_v(c["b"]).z + float(c["r"])))
	front *= scale_f
	for w in meta["weak"]:
		if not sp["weak"].has(w["id"]):
			continue
		var wd: Dictionary = sp["weak"][w["id"]]
		var bi := skel.find_bone(w["bone"])
		var rest := skel.get_bone_global_rest(bi)
		var p := _v(w["p"])
		var n := _v(w["n"]).normalized()
		var r: float = float(w["r"]) * float(cfg["wp_scale"]) * WEAK_SIZE * float(sp.get("weak_size", 1.0))
		weak.append({"id": w["id"], "label": w["label"], "bone": bi, "p": rest.affine_inverse() * p,
			"r": r, "dmg": float(wd["dmg"]), "mode": wd["mode"], "open": true, "decal": _decal(bi, rest, p, n, r)})
	play("walk")


func _decal(bi: int, rest: Transform3D, p: Vector3, n: Vector3, r: float) -> Decal:
	var d := Decal.new()
	d.texture_albedo = MARK
	d.texture_emission = MARK
	d.modulate = Color(1.0, 0.72, 0.26, 1.0)
	d.emission_energy = 2.0
	d.size = Vector3(r * 2.3, r * 3.0, r * 2.3)
	d.cull_mask = 2
	d.upper_fade = 0.25
	d.lower_fade = 0.25
	d.normal_fade = 0.2
	var x := n.cross(Vector3.FORWARD)
	if x.length() < 0.1:
		x = n.cross(Vector3.RIGHT)
	x = x.normalized()
	var z := x.cross(n).normalized()
	d.transform = rest.affine_inverse() * Transform3D(Basis(x, n, z), p)
	attachment(bi).add_child(d)
	return d


func attachment(bi: int) -> BoneAttachment3D:
	if not attach.has(bi):
		var a := BoneAttachment3D.new()
		skel.add_child(a)
		a.bone_idx = bi
		attach[bi] = a
	return attach[bi]


func play(name: String, blend := 0.25) -> void:
	if anim.has_animation(name) and anim.current_animation != name:
		anim.play(name, blend)


func alive() -> bool:
	return state != "dead" and state != "fled" and state != "flee"


func _face(dir: Vector3, k: float) -> void:
	dir.y = 0
	if dir.length() < 0.01:
		return
	var want := atan2(-dir.x, -dir.z)
	rotation.y = lerp_angle(rotation.y, want, k)


func _set_state(s: String) -> void:
	state = s
	state_t = 0.0
	match s:
		"walk":
			play("walk")
		"charge":
			play("charge", 0.15)
		"roar":
			play("roar", 0.2)
		"rear":
			play("rear", 0.3)
		"stun":
			play("idle", 0.12)
			anim.speed_scale = 1.0
		"flee":
			play("run", 0.3)
		"camp":
			play("idle", 0.3)
			anim.speed_scale = 1.0
		"dead":
			play("die", 0.15)
			anim.speed_scale = 1.0


func _physics_process(dt: float) -> void:
	if state == "dead" or state == "fled":
		return
	clock += dt
	state_t += dt
	if hobble > 0:
		hobble_t -= dt
		if hobble_t <= 0.0:
			hobble = 0
	var hob := 1.0 - Data.HOBBLE_SLOW * hobble
	match state:
		"walk":
			_advance(dt, speed * hob, "walk")
			if cfg["specials"]:
				special_in -= dt
				if special_in <= 0.0:
					_start_special()
		"charge":
			_advance(dt, speed * float(sp["special_speed"]) * hob, "charge")
			if state_t > float(sp["special_time"]):
				_set_state("walk")
		"roar", "rear":
			if state_t > float(sp["special_time"]):
				_set_state("walk")
		"stun":
			var step := knock_left * minf(1.0, dt * 6.0)
			knock_left -= step
			var back := (global_position - target)
			back.y = 0
			position += back.normalized() * step
			if state_t > Data.STUN_TIME:
				_set_state("walk")
		"flee":
			_face(Vector3(0, 0, -1), minf(1.0, dt * 5.0))
			if state_t > 0.35:
				position += Vector3(0, 0, -1) * FLEE_SPEED * dt
				anim.speed_scale = FLEE_SPEED / float(meta["anim_speed"]["run"])
			if position.z < -100.0:
				state = "fled"
				visible = false
				fled.emit(self)
	velocity = (position - _last_pos) / maxf(dt, 1e-4)
	_last_pos = position
	_update_weak(dt)


func _process(dt: float) -> void:
	if _flash > 0.0:
		_flash = maxf(0.0, _flash - dt * 4.5)
		mesh.set_instance_shader_parameter("flash", _flash)


func _advance(dt: float, v: float, gait: String) -> void:
	var dir := target - position
	dir.y = 0
	dir = dir.normalized()
	if gait == "walk":
		# packs weave as they come, turning a flank to the hunter now and then
		var weave := deg_to_rad(WEAVE_DEG) * sin(clock * 0.62 + seed_f)
		if absf(position.x) > 12.0:
			weave = -signf(position.x) * absf(weave)
		dir = dir.rotated(Vector3.UP, weave)
	position += dir * v * dt
	_face(dir, minf(1.0, dt * 4.0))
	var ref: float = float(meta["anim_speed"].get(gait, meta["anim_speed"]["walk"]))
	anim.speed_scale = clampf(v / ref, 0.4, 2.5)
	if position.z + front >= Data.CAMP_Z - 0.3:
		_set_state("camp")
		reached_camp.emit(self)


func _start_special() -> void:
	special_in = float(sp["every"]) * randf_range(0.85, 1.2) * (1.5 if cfg["leader"] and not leader else 1.0)
	var kind: String = sp["special"]
	_set_state(kind)
	special.emit(self, kind)


func _special_open() -> bool:
	match state:
		"roar":
			return state_t > 0.2 and state_t < 1.45
		"rear":
			return state_t > 0.45 and state_t < 2.05
	return false


func _update_weak(dt: float) -> void:
	for i in weak.size():
		var w: Dictionary = weak[i]
		var open := true
		if w["mode"] == "special":
			open = _special_open()
		elif cfg["flicker"] or leader:
			open = sin(clock * 1.75 + i * 2.2 + seed_f * 3.0) > (-0.6 if leader else -0.3)
		if species == "goat" and w["id"] == "skull" and state == "charge":
			open = false
		if not alive():
			open = false
		w["open"] = open
		var d: Decal = w["decal"]
		var e := (2.4 + 1.0 * sin(clock * 7.0 + i)) if open else 0.0
		d.emission_energy = lerpf(d.emission_energy, e, minf(1.0, dt * 10.0))
		d.modulate.a = lerpf(d.modulate.a, 1.0 if open else 0.25, minf(1.0, dt * 8.0))
		d.visible = alive()


# ------------------------------------------------------------------ hits

func _pose(bi: int) -> Transform3D:
	return skel.global_transform * skel.get_bone_global_pose(bi)


## World-space hit volumes for the current pose.
func shapes() -> Dictionary:
	var poses := {}
	var wc := []
	for c in caps:
		var bi: int = c["bone"]
		if not poses.has(bi):
			poses[bi] = _pose(bi)
		var t: Transform3D = poses[bi]
		wc.append({"a": t * c["a"], "b": t * c["b"], "r": c["r"] * scale_f * CAPSULE_PAD, "kind": c["kind"], "bone": bi})
	var ww := []
	for w in weak:
		var bi: int = w["bone"]
		if not poses.has(bi):
			poses[bi] = _pose(bi)
		ww.append({"pos": poses[bi] * w["p"], "r": w["r"] * scale_f, "w": w, "bone": bi})
	return {"caps": wc, "weak": ww}


func hit_test(p0: Vector3, p1: Vector3) -> Dictionary:
	if not alive() and state != "flee":
		return {}
	var center := global_position + Vector3(0, height * 0.5, 0)
	if Geometry3D.get_closest_point_to_segment(center, p0, p1).distance_to(center) > _bound:
		return {}
	var S := shapes()
	var seg := p1 - p0
	var L := seg.length()
	if L < 1e-5:
		return {}
	var dir := seg / L
	var steps: int = maxi(1, int(ceil(L / 0.06)))
	for s in steps + 1:
		var q := p0 + seg * (float(s) / steps)
		for w in S["weak"]:
			if w["w"]["open"] and q.distance_to(w["pos"]) < w["r"]:
				return {"kind": "vital", "w": w["w"], "point": q, "bone": w["bone"], "beast": self}
		for c in S["caps"]:
			if Geometry3D.get_closest_point_to_segment(q, c["a"], c["b"]).distance_to(q) < c["r"]:
				var ahead := q + dir * LOOK
				for w in S["weak"]:
					if w["w"]["open"] and Geometry3D.get_closest_point_to_segment(w["pos"], q, ahead).distance_to(w["pos"]) < w["r"]:
						return {"kind": "vital", "w": w["w"], "point": q, "bone": w["bone"], "beast": self}
				return {"kind": c["kind"], "point": q, "bone": c["bone"], "beast": self}
	return {}


func apply_hit(h: Dictionary, mult: float) -> Dictionary:
	var kind: String = h["kind"]
	var dmg := 0.0
	var label := ""
	match kind:
		"vital":
			dmg = float(h["w"]["dmg"]) * mult
			label = h["w"]["label"]
			knock_left = float(sp["knock"]) * (0.6 if leader else 1.0)
			_set_state("stun")
		"leg":
			dmg = base_hp * Data.LEG_PCT * mult
			hobble = mini(2, hobble + 1)
			hobble_t = Data.HOBBLE_TIME
			label = "Hobbled"
		_:
			dmg = base_hp * float(sp.get("body_pct", Data.BODY_PCT)) * mult
	hp -= dmg
	_flash = 1.0 if kind == "vital" else 0.45
	mesh.set_instance_shader_parameter("flash", _flash)
	var killed := hp <= 0.0
	if killed:
		hp = 0.0
		_set_state("dead")
		died.emit(self)
	return {"dmg": dmg, "kind": kind, "label": label, "killed": killed}


func flee() -> void:
	if alive():
		_set_state("flee")


func top() -> Vector3:
	return global_position + Vector3(0, height + 0.35, 0)


## Open vital spots in world space, for the practice bot and aim assists.
func open_targets() -> Array:
	var out := []
	if not alive():
		return out
	for w in shapes()["weak"]:
		if w["w"]["open"]:
			var n: Vector3 = w["w"]["decal"].global_transform.basis.y.normalized()
			out.append({"pos": w["pos"], "dmg": w["w"]["dmg"], "id": w["w"]["id"], "normal": n})
	return out
