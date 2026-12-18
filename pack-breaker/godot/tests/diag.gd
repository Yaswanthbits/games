extends RefCounted
## Diagnostics: run with  godot --headless --path . --fixed-fps 60 -- --diag
## Prints a beast's hit volumes and traces one perfect throw at its first vital spot.

func run(game) -> void:
	printerr("diag start")
	await game.get_tree().create_timer(0.3).timeout
	game.start_hunt()
	await game.get_tree().create_timer(4.0).timeout
	var b: Beast = game.beasts[0]
	printerr("beast pos ", b.global_position, " rotY ", snapped(b.rotation.y, 0.01), " height ", b.height, " state ", b.state)
	var S := b.shapes()
	for c in S["caps"].slice(0, 3):
		printerr(" cap ", c["kind"], " a=", c["a"], " b=", c["b"], " r=", c["r"])
	for w in S["weak"]:
		printerr(" weak ", w["w"]["id"], " pos=", w["pos"], " r=", snapped(w["r"], 0.01), " open=", w["w"]["open"])
	var tgt: Vector3 = S["weak"][0]["pos"]
	var sol: Dictionary = game._solve(tgt, Vector3.ZERO)
	while sol.is_empty():
		await game.get_tree().create_timer(0.5).timeout
		S = b.shapes()
		tgt = S["weak"][0]["pos"]
		sol = game._solve(tgt, Vector3.ZERO)
	printerr("in range at z=", snapped(b.global_position.z, 0.1), " tgt ", tgt)
	printerr("solve ", sol)
	var p: Vector3 = game._release_point(sol["yaw"])
	var v: Vector3 = game._aim_dir(sol["yaw"], sol["pitch"]) * Data.SPEAR_SPEED
	var closest := 1e9
	for i in 400:
		var q := p
		p += v / 60.0 + Vector3(0, -0.5 * Data.GRAVITY / 3600.0, 0)
		v.y -= Data.GRAVITY / 60.0
		closest = minf(closest, Geometry3D.get_closest_point_to_segment(tgt, q, p).distance_to(tgt))
		var h := b.hit_test(q, p)
		if not h.is_empty():
			printerr("HIT ", h["kind"], " at ", h["point"])
			break
		if p.y < 0.0:
			printerr("ground at ", p)
			break
	printerr("closest approach to target ", snapped(closest, 0.001))
	game.get_tree().quit()
