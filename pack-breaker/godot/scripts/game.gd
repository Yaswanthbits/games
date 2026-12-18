extends Node3D
## Pack Breaker: title, hunts, aiming, spear flight, hits, results.
##
## Command-line options (after "--"), used for testing:
##   --hunt=N          start from hunt N           --quality=0|1|2   graphics level
##   --bot=N           auto-play N hunts and print a summary (pair with --headless --fixed-fps 60)
##   --skill=steady|average   bot aim noise          --shots=DIR       scripted screenshots

const CAM_BACK := Vector3(0.95, 2.5, 4.3)
const CAM_LOOK := Vector3(0.3, 0.9, -26.0)
const FOV := 40.0
const FOV_AIM := 26.0
const TITLE_CAM := Vector3(-2.6, 1.55, 3.2)
const TITLE_LOOK := Vector3(1.8, 1.9, -8.0)
const HOLD_MIN := 0.18
const ARC_DOTS := 44

var world: World
var hunter: Hunter
var cam: Camera3D
var ui: GameUI
var cfg := {}
var beasts: Array = []
var flying: Array = []
var stuck: Array = []
var spears_left := 0
var state := "title"
var quality := 2
var aim_yaw := 0.0
var aim_pitch := deg_to_rad(14.0)
var cam_yaw := 0.0
var cam_blend := 0.0
var shake := 0.0
var stats := {}
var rng := RandomNumberGenerator.new()
var arc: MultiMeshInstance3D
var marker: MeshInstance3D
var _drag := false
var _drag_start := Vector2.ZERO
var _drag_yaw0 := 0.0
var _drag_pitch0 := 0.0
var _drag_t := 0.0
var _token_tick := 0.0
var _end_t := 0.0
var _slowmo := 0.0
var args := {}
var bot := false
var bot_skill := "steady"
var bot_log := []
var _bot_cool := 0.0
var _bot_plan := {}
var _diag: RefCounted
var _bot_last := ""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=")
		args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if args.has("bot") or args.has("shots") or args.has("diag"):
		Save.persist = false
		Save.d = Save.defaults()
	if args.has("hunt"):
		Save.d["hunt"] = int(args["hunt"])
		Save.d["tier"] = clampi((int(args["hunt"]) - 1) / 5, 0, 3)
	bot = args.has("bot")
	bot_skill = args.get("skill", "steady")
	var qs = Save.setting("quality")
	quality = int(args.get("quality", qs if qs >= 0 else (1 if OS.has_feature("mobile") else 2)))
	rng.randomize()
	world = World.new()
	add_child(world)
	hunter = Hunter.new()
	add_child(hunter)
	hunter.setup(quality, Save.d["tier"])
	hunter.released.connect(_on_release)
	cam = Camera3D.new()
	cam.fov = FOV
	cam.far = 1500.0
	add_child(cam)
	cam.make_current()
	_build_aim_visuals()
	ui = GameUI.new()
	add_child(ui)
	ui.action.connect(_on_action)
	ui.setting_changed.connect(_on_setting)
	go_title()
	if args.has("diag"):
		_diag = load("res://tests/diag.gd").new()
		_diag.run(self)
	elif args.has("shots"):
		_run_shots(args["shots"])
	elif bot:
		_bot_next()


# ------------------------------------------------------------------ flow

func go_title() -> void:
	state = "title"
	get_tree().paused = false
	Engine.time_scale = 1.0
	_clear_hunt()
	cfg = Data.level_config(Save.d["hunt"])
	world.build(cfg["biome"], quality)
	hunter.set_tier(Save.d["tier"])
	hunter.has_spear = true
	aim_yaw = 0.0
	hunter.yaw = 0.0
	hunter.state = "idle"
	hunter.anim.play("idle")
	cam_blend = 0.0
	_spawn_pack(true)
	ui.set_title(cfg)
	ui.show_screen("title")
	Sfx.set_ambience(true)


func start_hunt() -> void:
	if not Save.stake():
		ui.update_tokens()
		return
	_clear_hunt()
	cfg = Data.level_config(Save.d["hunt"])
	world.build(cfg["biome"], quality)
	state = "intro"
	spears_left = cfg["spears"]
	stats = {"thrown": 0, "vital": 0, "hits": 0, "t": 0.0}
	hunter.set_tier(Save.d["tier"])
	hunter.has_spear = true
	aim_yaw = 0.0
	aim_pitch = deg_to_rad(14.0)
	rng.seed = cfg["seed"] * 31 + Save.d["hunts"]
	_spawn_pack()
	ui.show_screen("hud")
	ui.hud_update(spears_left, beasts, cfg["wind"], Save.d["tier"])
	ui.banner("HUNT %d" % cfg["hunt"], GameUI.OCHRE, 2.0)
	ui.hint(Data.describe(cfg))
	Sfx.play("horn", -4.0)
	var t := get_tree().create_timer(0.1 if bot else 1.6)
	t.timeout.connect(func():
		if state != "intro":
			return
		state = "hunt"
		for b in beasts:
			b.set_physics_process(true)
		Sfx.play(Data.SPECIES[cfg["species"]]["cry"], -3.0)
		ui.hint("Drag to aim · drag down to throw farther · release to throw" if Save.d["tutorial"] else ""))


func _spawn_pack(preview := false) -> void:
	var sp: Dictionary = Data.SPECIES[cfg["species"]]
	var animals: Array = cfg["animals"]
	var n := animals.size()
	var spacing: float = sp["spacing"]
	for i in n:
		var a: Dictionary = animals[i]
		var x := (i - (n - 1) / 2.0) * spacing + rng.randf_range(-1.0, 1.0)
		var z := Data.SPAWN_Z - (9.0 if a["role"] == "L" else rng.randf_range(0.0, 4.0)) - (4.0 if n == 1 else 0.0) - (5.0 if cfg["leader"] else 0.0)
		if preview:
			z = -34.0 - (6.0 if a["role"] == "L" else rng.randf_range(0.0, 3.0))
			x = 7.0 + (i - (n - 1) / 2.0) * spacing * 0.8
		var b := Beast.new()
		add_child(b)
		b.setup(cfg["species"], a, cfg, Vector3(x, 0, z), quality, rng)
		b.set_physics_process(false)
		if preview:
			b.rotation.y = rng.randf_range(0.6, 2.4) * (1.0 if i % 2 == 0 else -1.0)
			b.play("idle", 0.0)
			b.anim.seek(rng.randf() * 2.0, true)
			for w in b.weak:
				w["decal"].visible = false
		b.died.connect(_on_beast_died)
		b.reached_camp.connect(_on_reached_camp)
		b.special.connect(_on_special)
		beasts.append(b)


func _clear_hunt() -> void:
	for b in beasts:
		b.queue_free()
	beasts.clear()
	for s in flying + stuck:
		if is_instance_valid(s):
			s.queue_free()
	flying.clear()
	stuck.clear()
	ui.clear_bars()
	_drag = false
	arc.visible = false
	marker.visible = false


func finish(won: bool, reason := "") -> void:
	if state != "hunt":
		return
	state = "over"
	_drag = false
	arc.visible = false
	marker.visible = false
	var unlock := {}
	if won:
		hunter.cheer()
		Sfx.play("win", -2.0)
		unlock = Save.record_win(cfg)
		ui.banner("HUNT WON", GameUI.OCHRE, 2.0)
	else:
		hunter.hurt()
		Sfx.play("lose", -2.0)
		Save.record_loss()
		ui.banner(reason.to_upper() if reason != "" else "THE LINE IS BROKEN", GameUI.RED, 2.4)
		shake = 0.6
	var lines := []
	if reason != "" and not won:
		lines.append(reason)
	lines.append("Spears thrown %d of %d  ·  vital hits %d" % [stats["thrown"], cfg["spears"], stats["vital"]])
	lines.append("Your token comes back." if won else "The token is spent.")
	if unlock.get("tier_up", false):
		lines.append("New spear tip: %s (x%.1f damage)" % [Data.TIERS[Save.d["tier"]]["name"], Data.TIERS[Save.d["tier"]]["mult"]])
	if bot and not args.has("shots"):
		bot_log.append({"hunt": cfg["hunt"], "species": cfg["species"], "form": cfg["form"], "won": won,
			"thrown": stats["thrown"], "spears": cfg["spears"], "vital": stats["vital"], "t": snapped(stats["t"], 0.1), "reason": reason})
		print("[bot] hunt %d %s %s -> %s  spears %d/%d vital %d  %.1fs %s" % [cfg["hunt"], cfg["species"], cfg["form"],
			"WIN" if won else "LOSS", stats["thrown"], cfg["spears"], stats["vital"], stats["t"], reason])
		get_tree().create_timer(0.5).timeout.connect(_bot_next)
		return
	get_tree().create_timer(2.4).timeout.connect(func():
		if state == "over":
			state = "result"
			Save.tick()
			ui.show_result(won, lines, Save.d["tokens"] > 0))


func _on_action(a: String) -> void:
	match a:
		"hunt":
			start_hunt()
		"next":
			start_hunt()
		"camp", "back":
			go_title()
		"wall":
			ui.show_wall()
		"settings":
			ui.show_settings()
		"reset":
			Save.reset()
			go_title()
		"pause":
			if state == "hunt":
				get_tree().paused = true
				ui.show_screen("pause")
		"resume":
			get_tree().paused = false
			ui.show_screen("hud")
		"forfeit":
			get_tree().paused = false
			ui.show_screen("hud")
			finish(false, "You gave up the hunt")


func _on_setting(key: String, value) -> void:
	Save.set_setting(key, value)
	if key == "quality":
		quality = int(value)
		Looks._cache.clear()
		world.biome = ""
		hunter.queue_free()
		hunter = Hunter.new()
		add_child(hunter)
		hunter.setup(quality, Save.d["tier"])
		hunter.released.connect(_on_release)
	if key == "sound":
		Sfx.set_ambience(bool(value))


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		if state == "hunt" and not bot:
			_on_action("pause")


# ------------------------------------------------------------------ aiming

func _build_aim_visuals() -> void:
	var dot := SphereMesh.new()
	dot.radius = 0.045
	dot.height = 0.09
	dot.radial_segments = 8
	dot.rings = 4
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.no_depth_test = false
	dot.material = m
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = dot
	mm.instance_count = ARC_DOTS
	arc = MultiMeshInstance3D.new()
	arc.multimesh = mm
	arc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arc.visible = false
	add_child(arc)
	var ring := TorusMesh.new()
	ring.inner_radius = 0.42
	ring.outer_radius = 0.55
	var rm := StandardMaterial3D.new()
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.albedo_color = Color(1.0, 0.85, 0.5, 0.85)
	rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ring.material = rm
	marker = MeshInstance3D.new()
	marker.mesh = ring
	marker.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	marker.visible = false
	add_child(marker)


func _aim_dir(yaw: float, pitch: float) -> Vector3:
	return Vector3(-sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))


func _release_point(yaw: float) -> Vector3:
	return Transform3D(Basis(Vector3.UP, yaw), hunter.global_position) * Vector3(0.24, 1.72, -0.35)


## Points along the flight path (no wind) until it lands or `frac` of the flight has passed.
func _trajectory(yaw: float, pitch: float, frac: float) -> Array:
	var p := _release_point(yaw)
	var v := _aim_dir(yaw, pitch) * Data.SPEAR_SPEED
	var pts := [p]
	var dt := 1.0 / 30.0
	for i in 300:
		p += v * dt + Vector3(0, -0.5 * Data.GRAVITY * dt * dt, 0)
		v.y -= Data.GRAVITY * dt
		pts.append(p)
		if p.y <= world.height_at(p.x, p.z):
			break
	var keep: int = maxi(2, int(pts.size() * frac))
	return pts.slice(0, keep)


func _update_arc() -> void:
	var full := bool(Save.setting("full_arc"))
	var pts := _trajectory(aim_yaw, aim_pitch, 1.0 if full else 0.5)
	var mm := arc.multimesh
	var total := 0.0
	for i in range(1, pts.size()):
		total += pts[i].distance_to(pts[i - 1])
	var start := minf(2.5, total * 0.2)
	var step := (total - start) / ARC_DOTS
	var acc := -start
	var k := 0
	for i in range(1, pts.size()):
		var a: Vector3 = pts[i - 1]
		var b: Vector3 = pts[i]
		var seg := a.distance_to(b)
		while acc + seg >= step * k and k < ARC_DOTS:
			var t := (step * k - acc) / maxf(seg, 1e-5)
			var p := a.lerp(b, clampf(t, 0.0, 1.0))
			var s := lerpf(0.8, 1.3, float(k) / ARC_DOTS)
			mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ONE * s), p))
			mm.set_instance_color(k, Color(1.0, 0.9, 0.62, lerpf(0.85, 0.25, float(k) / ARC_DOTS)))
			k += 1
		acc += seg
	for j in range(k, ARC_DOTS):
		mm.set_instance_transform(j, Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO))
	arc.visible = true
	marker.visible = full
	if full:
		var land: Vector3 = pts[-1]
		marker.global_position = Vector3(land.x, world.height_at(land.x, land.z) + 0.05, land.z)


func _unhandled_input(e: InputEvent) -> void:
	if state != "hunt" or bot:
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			if hunter.state == "idle" and spears_left > 0:
				_drag = true
				_drag_start = e.position
				_drag_yaw0 = aim_yaw
				_drag_pitch0 = aim_pitch
				_drag_t = 0.0
				hunter.start_draw()
		elif _drag:
			_drag = false
			arc.visible = false
			marker.visible = false
			if _drag_t >= HOLD_MIN:
				_throw()
			else:
				hunter.cancel_draw()
	elif e is InputEventMouseMotion and _drag:
		var vs := get_viewport().get_visible_rect().size
		var d: Vector2 = (e.position - _drag_start) / vs
		aim_yaw = clampf(_drag_yaw0 - d.x * 1.5, -0.75, 0.75)
		aim_pitch = clampf(_drag_pitch0 + d.y * 1.4, deg_to_rad(1.0), deg_to_rad(72.0))


func _throw() -> void:
	hunter.yaw = aim_yaw
	hunter.pitch = aim_pitch
	hunter.throw()
	Sfx.play("whoosh", -4.0, rng.randf_range(0.92, 1.08))
	if Save.d["tutorial"]:
		ui.hint("Glowing marks are vital spots. Body hits barely scratch.")


func _on_release() -> void:
	if spears_left <= 0 or not (state == "hunt" or state == "over"):
		return
	var s := Spear.new()
	add_child(s)
	s.setup(Save.d["tier"], _release_point(hunter.yaw), _aim_dir(hunter.yaw, hunter.pitch) * Data.SPEAR_SPEED, cfg["wind"])
	flying.append(s)
	spears_left -= 1
	stats["thrown"] += 1
	hunter.has_spear = spears_left > 0
	ui.hud_update(spears_left, beasts, cfg["wind"], Save.d["tier"])


# ------------------------------------------------------------------ simulation

func _physics_process(dt: float) -> void:
	if state == "hunt" or state == "over":
		stats["t"] = stats.get("t", 0.0) + dt
		for s in flying.duplicate():
			_step_spear(s, dt)
		if state == "hunt":
			_check_end()
	if bot and state == "hunt":
		_bot_step(dt)


func _step_spear(s: Spear, dt: float) -> void:
	var seg: Array = s.step(dt)
	var best := {}
	var best_d := INF
	for b in beasts:
		var h: Dictionary = b.hit_test(seg[0], seg[1])
		if not h.is_empty():
			var d: float = h["point"].distance_to(seg[0])
			if d < best_d:
				best_d = d
				best = h
	if not best.is_empty():
		_on_hit(s, best)
		return
	var g := world.height_at(s.tip.x, s.tip.z)
	if s.tip.y <= g:
		s.tip.y = g
		s.stick(0.35)
		flying.erase(s)
		stuck.append(s)
		Sfx.play("ground", -8.0, rng.randf_range(0.9, 1.1))
		if args.has("verbose") and not beasts.is_empty():
			var near: Beast = beasts[0]
			for b in beasts:
				if b.global_position.distance_to(s.tip) < near.global_position.distance_to(s.tip):
					near = b
			printerr("miss: landed ", s.tip.snapped(Vector3.ONE * 0.01), " nearest beast ", near.global_position.snapped(Vector3.ONE * 0.01), " ", near.state, " age ", snapped(s.age, 0.01))
		_burst(s.tip, Color(0.55, 0.45, 0.32), 14, 0.6)
	elif s.age > 8.0:
		flying.erase(s)
		s.queue_free()


func _on_hit(s: Spear, h: Dictionary) -> void:
	var b: Beast = h["beast"]
	var res := b.apply_hit(h, Data.TIERS[Save.d["tier"]]["mult"])
	s.tip = h["point"]
	s.stick(0.3)
	flying.erase(s)
	stuck.append(s)
	s.reparent(b.attachment(h["bone"]), true)
	stats["hits"] += 1
	var p: Vector3 = h["point"]
	if args.has("verbose"):
		printerr("hit: ", res["kind"], " ", res.get("label", ""), " at y=", snapped(p.y, 0.01), " beast z=", snapped(b.global_position.z, 0.1), " state ", b.state, " intended ", _bot_last)
	if res["kind"] == "vital":
		stats["vital"] += 1
		Sfx.play("vital", -1.0)
		shake = maxf(shake, 0.35)
		_burst(p, Color(1.0, 0.75, 0.3), 26, 1.2)
		_float_text(p, "%s  -%d" % [res["label"].to_upper(), int(res["dmg"])], Color(1.0, 0.8, 0.35), 1.25)
	else:
		Sfx.play("thud", -5.0, rng.randf_range(0.9, 1.1))
		_burst(p, Color(0.8, 0.7, 0.6), 10, 0.5)
		var txt := "-%d" % int(res["dmg"])
		if res["kind"] == "leg":
			txt = "HOBBLED  " + txt
		_float_text(p, txt, Color(0.95, 0.9, 0.82), 0.85)
	ui.hud_update(spears_left, beasts, cfg["wind"], Save.d["tier"])


func _on_beast_died(b: Beast) -> void:
	Sfx.play(Data.SPECIES[b.species]["cry"], -6.0, 0.8)
	if b.leader:
		for o in beasts:
			if o != b:
				o.flee()
		ui.banner("PACK BROKEN!", GameUI.OCHRE, 2.2)
		Sfx.play("horn", -3.0)
	elif _alive_count() > 0:
		ui.banner("DOWN!", GameUI.BONE, 1.0)
	if _alive_count() == 0 and not bot:
		_slowmo = 0.9


func _on_reached_camp(_b: Beast) -> void:
	finish(false, "A beast reached the camp")


func _on_special(b: Beast, kind: String) -> void:
	if kind == "rear":
		shake = maxf(shake, 0.25)
	Sfx.play(Data.SPECIES[b.species]["cry"], -6.0 if kind != "charge" else -9.0, rng.randf_range(0.95, 1.08))


func _alive_count() -> int:
	var n := 0
	for b in beasts:
		if b.alive():
			n += 1
	return n


func _check_end() -> void:
	if _alive_count() == 0 and flying.is_empty():
		finish(true)
	elif spears_left <= 0 and flying.is_empty() and hunter.state != "throw" and _alive_count() > 0:
		finish(false, "Out of spears")


# ------------------------------------------------------------------ frame

func _process(dt: float) -> void:
	_token_tick -= dt
	if _token_tick <= 0.0:
		_token_tick = 1.0
		if state == "title":
			ui.update_tokens()
	if _slowmo > 0.0:
		_slowmo -= dt / maxf(Engine.time_scale, 0.01)
		Engine.time_scale = 0.35 if _slowmo > 0.0 else 1.0
	if _drag:
		_drag_t += dt
		hunter.yaw = aim_yaw
		hunter.pitch = aim_pitch
		_update_arc()
	if state in ["hunt", "over", "intro"]:
		ui.update_bars(beasts, cam)
	_update_camera(dt)


func _update_camera(dt: float) -> void:
	var title := Transform3D().looking_at(TITLE_LOOK - TITLE_CAM, Vector3.UP)
	title.origin = TITLE_CAM
	var want_blend := 0.0 if state == "title" else 1.0
	cam_blend = move_toward(cam_blend, want_blend, dt / 1.4)
	cam_yaw = lerp_angle(cam_yaw, aim_yaw * 0.4, minf(1.0, dt * 4.0))
	var rot := Basis(Vector3.UP, cam_yaw)
	var aimk := hunter.draw if hunter.state == "draw" else 0.0
	var off := CAM_BACK + Vector3(0.6, 0.15, 0.0) * aimk     # slide over the shoulder while aiming
	var back := Transform3D().looking_at(rot * CAM_LOOK - rot * off, Vector3.UP)
	back.origin = hunter.global_position + rot * off
	var k := smoothstep(0.0, 1.0, cam_blend)
	var t := title.interpolate_with(back, k)
	if k > 0.0 and k < 1.0:
		t.origin += Vector3(-4.0, 1.5, 2.0) * sin(k * PI)
		t = t.looking_at(t.origin - t.basis.z, Vector3.UP)
	if shake > 0.0:
		shake = maxf(0.0, shake - dt * 1.6)
		t.origin += Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), 0) * shake * 0.12
	cam.global_transform = t
	var zoom := hunter.draw if hunter.state == "draw" else 0.0
	cam.fov = lerpf(cam.fov, lerpf(FOV if state != "title" else 50.0, FOV_AIM, zoom), minf(1.0, dt * 6.0))


# ------------------------------------------------------------------ effects

func _burst(p: Vector3, col: Color, n: int, size: float) -> void:
	var ps := GPUParticles3D.new()
	ps.one_shot = true
	ps.explosiveness = 0.95
	ps.amount = n
	ps.lifetime = 0.7
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3.UP
	pm.spread = 75.0
	pm.initial_velocity_min = 1.5 * size
	pm.initial_velocity_max = 4.5 * size
	pm.gravity = Vector3(0, -7, 0)
	pm.scale_min = 0.5
	pm.scale_max = 1.2
	var grad := GradientTexture1D.new()
	var g := Gradient.new()
	g.set_color(0, col)
	g.set_color(1, Color(col, 0.0))
	grad.gradient = g
	pm.color_ramp = grad
	ps.process_material = pm
	var q := QuadMesh.new()
	q.size = Vector2(0.12, 0.12) * size
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = preload("res://assets/textures/soft_dot.png")
	q.material = m
	ps.draw_pass_1 = q
	add_child(ps)
	ps.global_position = p
	ps.emitting = true
	get_tree().create_timer(1.2).timeout.connect(ps.queue_free)


func _float_text(p: Vector3, text: String, col: Color, size: float) -> void:
	var l := Label3D.new()
	l.text = text
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.fixed_size = true
	l.pixel_size = 0.0005 * size
	l.font_size = 64
	l.outline_size = 16
	l.modulate = col
	l.outline_modulate = Color(0.05, 0.03, 0.02, 0.9)
	l.font = ui.bold
	add_child(l)
	l.global_position = p + Vector3(0, 0.4, 0)
	var tw := create_tween()
	tw.tween_property(l, "global_position", p + Vector3(0, 1.6, 0), 1.1).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 1.1).set_delay(0.5)
	tw.tween_callback(l.queue_free)


# ------------------------------------------------------------------ practice bot

## Pick a target, lead it, solve the throw, add human-like error.
func _bot_step(dt: float) -> void:
	_bot_cool -= dt
	if not _bot_plan.is_empty():
		_bot_plan["t"] -= dt
		if _bot_plan["t"] <= 0.0:
			aim_yaw = _bot_plan["yaw"]
			aim_pitch = _bot_plan["pitch"]
			_throw()
			_bot_plan = {}
			_bot_cool = 0.25
		return
	if hunter.state != "idle" or spears_left <= 0 or _bot_cool > 0.0:
		return
	var target: Beast = null
	var best := -INF
	for b in beasts:
		if not b.alive():
			continue
		var urgency: float = b.global_position.z
		if cfg["leader"] and b.leader:
			urgency += 25.0
		if urgency > best:
			best = urgency
			target = b
	if target == null:
		return
	var pts: Array = target.open_targets()
	if pts.is_empty():
		_bot_cool = 0.2
		return
	var me := hunter.global_position + Vector3(0, 1.7, 0)
	for p in pts:
		var face: float = p["normal"].dot((me - p["pos"]).normalized())
		p["score"] = p["dmg"] * clampf(face + 0.35, 0.05, 1.35)
	pts.sort_custom(func(a, b): return a["score"] > b["score"])
	var aim: Vector3 = pts[0]["pos"]
	_bot_last = pts[0]["id"]
	var sol := _solve(aim, target.velocity)
	if sol.is_empty():
		_bot_cool = 0.3
		return
	var dist := target.global_position.distance_to(hunter.global_position)
	if dist > 42.0 and target.global_position.z < -30.0 and _alive_count() <= spears_left:
		_bot_cool = 0.2
		return
	var sy: float = {"perfect": 0.0, "steady": 0.35}.get(bot_skill, 0.7)   # sideways error (deg): pointing the arc is easy
	var sp: float = {"perfect": 0.0, "steady": 0.6}.get(bot_skill, 1.2)    # elevation error (deg): judging distance is the skill
	hunter.yaw = sol["yaw"]
	hunter.pitch = sol["pitch"]
	hunter.start_draw()
	_bot_plan = {"t": 0.3, "yaw": sol["yaw"] + deg_to_rad(rng.randfn(0.0, sy)),
		"pitch": sol["pitch"] + deg_to_rad(rng.randfn(0.0, sp))}


func _solve(target: Vector3, vel: Vector3) -> Dictionary:
	var t_flight := 1.0
	var out := {}
	var yaw := 0.0
	for it in 4:
		var aim := target + vel * (t_flight + 0.62)
		var p0 := _release_point(yaw)
		yaw = atan2(-(aim.x - p0.x), -(aim.z - p0.z))
		p0 = _release_point(yaw)
		var d := Vector2(aim.x - p0.x, aim.z - p0.z).length()
		var h := aim.y - p0.y
		var v := Data.SPEAR_SPEED
		var g := Data.GRAVITY + 0.0
		var disc := v * v * v * v - g * (g * d * d + 2.0 * h * v * v)
		if disc < 0.0:
			return {}
		var pitch := atan((v * v - sqrt(disc)) / (g * d))
		t_flight = d / (v * cos(pitch))
		out = {"yaw": yaw, "pitch": pitch}
	return out


func _bot_next() -> void:
	var limit := int(args.get("bot", "1"))
	if bot_log.size() >= limit:
		var wins := 0
		for r in bot_log:
			if r["won"]:
				wins += 1
		print("[bot] done: %d/%d hunts won" % [wins, bot_log.size()])
		get_tree().quit()
		return
	Save.d["tokens"] = Save.MAX_TOKENS
	if args.has("fixed"):
		Save.d["hunt"] = int(args.get("hunt", "1"))   # replay the same hunt every time
	start_hunt()


# ------------------------------------------------------------------ screenshots

func _shot(dir: String, name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png("%s/%s.png" % [dir, name])
	print("[shot] ", name)


func _wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout


func _nearest_z() -> float:
	var z := -999.0
	for b in beasts:
		if b.alive():
			z = maxf(z, b.global_position.z)
	return z


## Close-up aim, a vital hit and the wide view, for one hunt.
func _showcase(dir: String, tag: String) -> void:
	start_hunt()
	for i in 900:
		await _wait(0.1)
		if _nearest_z() > -30.0:
			break
	var b: Beast = beasts[0]
	for o in beasts:
		if o.alive() and o.global_position.z > b.global_position.z:
			b = o
	var pts: Array = b.open_targets()
	var sol := _solve(pts[0]["pos"] if not pts.is_empty() else b.global_position + Vector3(0, 1, 0), b.velocity)
	_drag = true
	_drag_t = 0.5
	hunter.start_draw()
	if not sol.is_empty():
		aim_yaw = sol["yaw"]
		aim_pitch = sol["pitch"]
	await _wait(0.7)
	await _shot(dir, "aim_" + tag)
	_drag = false
	arc.visible = false
	_throw()
	bot = true
	var vit: int = stats["vital"]
	for i in 300:
		await _wait(0.05)
		if stats["vital"] > vit:
			await _wait(0.1)
			await _shot(dir, "vital_" + tag)
			break
	await _wait(1.0)
	await _shot(dir, "wide_" + tag)


func _run_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	var plan: String = args.get("plan", "full")
	var tag: String = cfg["species"]
	await _wait(2.5)
	await _shot(dir, "title_" + tag)
	if plan == "title":
		get_tree().quit()
		return
	if plan == "showcase":
		await _showcase(dir, tag)
		get_tree().quit()
		return
	start_hunt()
	await _wait(5.0)
	_drag = true
	_drag_t = 0.5
	hunter.start_draw()
	var b: Beast = beasts[0]
	var sol := _solve(b.open_targets()[0]["pos"] if not b.open_targets().is_empty() else b.global_position + Vector3(0, 1, 0), b.velocity)
	if not sol.is_empty():
		aim_yaw = sol["yaw"]
		aim_pitch = sol["pitch"]
	await _wait(0.6)
	await _shot(dir, "aim")
	_drag = false
	arc.visible = false
	_throw()
	await _wait(0.75)
	await _shot(dir, "flight")
	bot = true
	var vit: int = stats["vital"]
	for i in 120:
		await _wait(0.1)
		if stats["vital"] > vit:
			await _wait(0.12)
			await _shot(dir, "vital")
			break
	for i in 400:
		await _wait(0.1)
		if state == "result" or state == "over":
			break
	await _wait(3.0)
	if state == "over":
		state = "result"
		ui.show_result(true, ["Spears thrown %d of %d  ·  vital hits %d" % [stats["thrown"], cfg["spears"], stats["vital"]], "Your token comes back."], true)
	await _wait(0.5)
	await _shot(dir, "result")
	ui.show_wall()
	await _wait(0.5)
	await _shot(dir, "wall")
	get_tree().quit()
