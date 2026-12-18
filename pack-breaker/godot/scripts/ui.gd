class_name GameUI
extends CanvasLayer
## Every screen of the game, built in code with one shared look.

signal action(name: String)
signal setting_changed(key: String, value: Variant)

const OCHRE := Color(0.93, 0.62, 0.26)
const BONE := Color(0.96, 0.91, 0.8)
const INK := Color(0.07, 0.05, 0.04)
const RED := Color(0.85, 0.3, 0.2)

var root: Control
var screens := {}
var bold: FontVariation
var title_info: Label
var title_detail: Label
var token_row: TokenRow
var token_timer: Label
var hunt_btn: Button
var hud_spears: Label
var hud_pack: Label
var hud_wind: Label
var hud_tier: Label
var hint_label: Label
var banner_label: Label
var bars: Control
var result_title: Label
var result_body: Label
var result_next: Button
var wall_art: WallArt
var wall_stats: Label
var settings_box: VBoxContainer
var _banner_t := 0.0
var _bar_nodes := {}


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	bold = FontVariation.new()
	bold.base_font = ThemeDB.fallback_font
	bold.variation_embolden = 0.9
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = _theme()
	add_child(root)
	_build_title()
	_build_hud()
	_build_result()
	_build_wall()
	_build_settings()
	_build_pause()
	show_screen("title")


# ------------------------------------------------------------------ look

func _box(bg: Color, border := Color(0, 0, 0, 0), radius := 16, pad := 18) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(2 if border.a > 0 else 0)
	s.set_corner_radius_all(radius)
	s.set_content_margin_all(pad)
	return s


func _theme() -> Theme:
	var t := Theme.new()
	t.default_font = bold
	t.default_font_size = 22
	t.set_stylebox("normal", "Button", _box(Color(0.18, 0.12, 0.08, 0.92), OCHRE, 14, 14))
	t.set_stylebox("hover", "Button", _box(Color(0.3, 0.19, 0.1, 0.95), OCHRE.lightened(0.3), 14, 14))
	t.set_stylebox("pressed", "Button", _box(Color(0.45, 0.27, 0.11, 1.0), BONE, 14, 14))
	t.set_stylebox("disabled", "Button", _box(Color(0.15, 0.13, 0.12, 0.7), Color(0.4, 0.35, 0.3), 14, 14))
	t.set_stylebox("focus", "Button", _box(Color(0, 0, 0, 0), BONE, 14, 14))
	t.set_color("font_color", "Button", BONE)
	t.set_color("font_hover_color", "Button", Color(1, 1, 1))
	t.set_color("font_disabled_color", "Button", Color(0.6, 0.55, 0.5))
	t.set_font_size("font_size", "Button", 26)
	t.set_color("font_color", "Label", BONE)
	t.set_color("font_outline_color", "Label", INK)
	t.set_constant("outline_size", "Label", 6)
	t.set_stylebox("panel", "PanelContainer", _box(Color(0.08, 0.06, 0.05, 0.78), Color(OCHRE, 0.6), 18, 22))
	t.set_color("font_color", "CheckButton", BONE)
	t.set_font_size("font_size", "CheckButton", 22)
	return t


func _label(text: String, size := 22, color := BONE, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = align
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _button(text: String, act: String, min_w := 260) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(min_w, 62)
	b.pressed.connect(func():
		Sfx.play("click", -6.0)
		action.emit(act))
	return b


func _screen(name: String) -> Control:
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(c)
	screens[name] = c
	return c


func _center_panel(parent: Control, width := 620) -> VBoxContainer:
	var cc := CenterContainer.new()
	cc.set_anchors_preset(Control.PRESET_FULL_RECT)
	cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(cc)
	var p := PanelContainer.new()
	p.custom_minimum_size = Vector2(width, 0)
	cc.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	p.add_child(v)
	return v


func show_screen(name: String) -> void:
	for k in screens:
		screens[k].visible = k == name or (k == "hud" and name == "pause")


# ------------------------------------------------------------------ title

func _build_title() -> void:
	var s := _screen("title")
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.0)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var grad := TextureRect.new()
	var g := GradientTexture2D.new()
	g.gradient = Gradient.new()
	g.gradient.set_color(0, Color(0.03, 0.02, 0.01, 0.82))
	g.gradient.set_color(1, Color(0.03, 0.02, 0.01, 0.0))
	g.fill_to = Vector2(1, 0)
	grad.texture = g
	grad.stretch_mode = TextureRect.STRETCH_SCALE
	grad.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	grad.custom_minimum_size = Vector2(760, 0)
	grad.offset_right = 760
	grad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s.add_child(grad)
	var v := VBoxContainer.new()
	v.position = Vector2(64, 48)
	v.add_theme_constant_override("separation", 10)
	s.add_child(v)
	v.add_child(_label("PACK BREAKER", 78, OCHRE))
	v.add_child(_label("Hold the line. Break the pack.", 26, BONE))
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 18)
	v.add_child(gap)
	title_info = _label("", 30, BONE)
	v.add_child(title_info)
	title_detail = _label("", 21, Color(0.86, 0.8, 0.7))
	v.add_child(title_detail)
	var tr := HBoxContainer.new()
	tr.add_theme_constant_override("separation", 14)
	token_row = TokenRow.new()
	token_row.custom_minimum_size = Vector2(5 * 40, 40)
	tr.add_child(token_row)
	token_timer = _label("", 21, Color(0.86, 0.8, 0.7))
	tr.add_child(token_timer)
	v.add_child(tr)
	var gap2 := Control.new()
	gap2.custom_minimum_size = Vector2(0, 10)
	v.add_child(gap2)
	hunt_btn = _button("HUNT", "hunt", 340)
	hunt_btn.custom_minimum_size = Vector2(340, 76)
	hunt_btn.add_theme_font_size_override("font_size", 34)
	v.add_child(hunt_btn)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	row.add_child(_button("Cave Wall", "wall", 164))
	row.add_child(_button("Settings", "settings", 164))
	v.add_child(row)


func set_title(cfg: Dictionary) -> void:
	var tier: Dictionary = Data.TIERS[Save.d["tier"]]
	title_info.text = "Hunt %d  ·  %s" % [cfg["hunt"], Data.describe(cfg)]
	var bits := ["%d spears" % cfg["spears"], "%s tips" % tier["name"]]
	if absf(cfg["wind"]) > 0.01:
		bits.append("wind %s" % ("→" if cfg["wind"] > 0 else "←"))
	if cfg["leader"]:
		bits.append("bring down the leader to scatter the pack")
	title_detail.text = "  ·  ".join(bits)
	update_tokens()


func update_tokens() -> void:
	Save.tick()
	var t: int = Save.d["tokens"]
	token_row.count = t
	token_row.queue_redraw()
	if t >= Save.MAX_TOKENS:
		token_timer.text = "Tokens full"
	else:
		token_timer.text = "%d/%d · next in %s" % [t, Save.MAX_TOKENS, Save.fmt_time(Save.seconds_to_next())]
	hunt_btn.disabled = t <= 0
	hunt_btn.text = "HUNT  (1 token)" if t > 0 else "Rest · %s" % Save.fmt_time(Save.seconds_to_next())


# ------------------------------------------------------------------ hud

func _build_hud() -> void:
	var s := _screen("hud")
	bars = Control.new()
	bars.set_anchors_preset(Control.PRESET_FULL_RECT)
	bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s.add_child(bars)
	var top := HBoxContainer.new()
	top.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top.offset_left = 24
	top.offset_right = -24
	top.offset_top = 16
	top.add_theme_constant_override("separation", 28)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	s.add_child(top)
	hud_spears = _label("", 30, BONE)
	top.add_child(hud_spears)
	hud_tier = _label("", 20, Color(0.85, 0.78, 0.66))
	hud_tier.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top.add_child(hud_tier)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(sp)
	hud_pack = _label("", 26, BONE, HORIZONTAL_ALIGNMENT_CENTER)
	top.add_child(hud_pack)
	var sp2 := Control.new()
	sp2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sp2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(sp2)
	hud_wind = _label("", 24, Color(0.75, 0.88, 1.0))
	top.add_child(hud_wind)
	var pause := _button("II", "pause", 64)
	pause.custom_minimum_size = Vector2(64, 56)
	top.add_child(pause)
	hint_label = _label("", 24, BONE, HORIZONTAL_ALIGNMENT_CENTER)
	hint_label.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	hint_label.offset_top = -86
	hint_label.offset_bottom = -40
	hint_label.offset_left = -500
	hint_label.offset_right = 500
	s.add_child(hint_label)
	banner_label = _label("", 64, OCHRE, HORIZONTAL_ALIGNMENT_CENTER)
	banner_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	banner_label.offset_top = 110
	banner_label.offset_left = -600
	banner_label.offset_right = 600
	banner_label.add_theme_constant_override("outline_size", 12)
	s.add_child(banner_label)


func hud_update(spears: int, beasts: Array, wind: float, tier: int) -> void:
	hud_spears.text = "Spears %d" % spears
	hud_tier.text = Data.TIERS[tier]["name"] + " tip"
	var alive := 0
	var leader_alive := false
	for b in beasts:
		if b.alive():
			alive += 1
			leader_alive = leader_alive or b.leader
	hud_pack.text = "%d left%s" % [alive, "  ·  leader standing" if leader_alive else ""]
	if absf(wind) < 0.01:
		hud_wind.text = "Calm"
	else:
		var arrows := "›" if wind > 0 else "‹"
		hud_wind.text = "Wind " + arrows.repeat(clampi(int(round(absf(wind) / 0.6)), 1, 4))


func hint(text: String) -> void:
	hint_label.text = text


func banner(text: String, color := OCHRE, dur := 1.6) -> void:
	banner_label.text = text
	banner_label.add_theme_color_override("font_color", color)
	banner_label.modulate.a = 1.0
	_banner_t = dur


func _process(dt: float) -> void:
	if _banner_t > 0.0:
		_banner_t -= dt
		banner_label.modulate.a = clampf(_banner_t * 2.0, 0.0, 1.0)


func update_bars(beasts: Array, cam: Camera3D) -> void:
	var seen := {}
	for b in beasts:
		var id: int = b.get_instance_id()
		seen[id] = true
		var bar: Control = _bar_nodes.get(id)
		if bar == null:
			bar = _make_bar(b.leader)
			bars.add_child(bar)
			_bar_nodes[id] = bar
		var show: bool = b.alive() and not cam.is_position_behind(b.top())
		bar.visible = show
		if show:
			var p := cam.unproject_position(b.top())
			bar.position = p - Vector2(bar.size.x / 2, bar.size.y)
			var fill: ColorRect = bar.get_child(0).get_child(0)
			fill.size.x = (bar.size.x - 4) * clampf(b.hp / b.max_hp, 0.0, 1.0)
	for id in _bar_nodes.keys():
		if not seen.has(id):
			_bar_nodes[id].queue_free()
			_bar_nodes.erase(id)


func _make_bar(is_leader: bool) -> Control:
	var c := Control.new()
	c.size = Vector2(110 if is_leader else 86, 26 if is_leader else 14)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var bg := ColorRect.new()
	bg.color = Color(0, 0, 0, 0.6)
	bg.position = Vector2(0, c.size.y - 12)
	bg.size = Vector2(c.size.x, 12)
	c.add_child(bg)
	var fill := ColorRect.new()
	fill.color = RED if is_leader else OCHRE
	fill.position = Vector2(2, 2)
	fill.size = Vector2(c.size.x - 4, 8)
	bg.add_child(fill)
	if is_leader:
		var l := _label("LEADER", 13, RED.lightened(0.3), HORIZONTAL_ALIGNMENT_CENTER)
		l.size = Vector2(c.size.x, 14)
		l.add_theme_constant_override("outline_size", 4)
		c.add_child(l)
	return c


func clear_bars() -> void:
	for id in _bar_nodes:
		_bar_nodes[id].queue_free()
	_bar_nodes.clear()


# ------------------------------------------------------------------ results

func _build_result() -> void:
	var s := _screen("result")
	var v := _center_panel(s, 640)
	result_title = _label("", 48, OCHRE, HORIZONTAL_ALIGNMENT_CENTER)
	v.add_child(result_title)
	result_body = _label("", 23, BONE, HORIZONTAL_ALIGNMENT_CENTER)
	result_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(result_body)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	result_next = _button("Next hunt", "next", 230)
	row.add_child(result_next)
	row.add_child(_button("Back to camp", "camp", 230))
	v.add_child(row)


func show_result(won: bool, lines: Array, can_continue: bool) -> void:
	result_title.text = "HUNT WON" if won else "THE PACK BROKE THROUGH"
	result_title.add_theme_color_override("font_color", OCHRE if won else RED)
	result_body.text = "\n".join(lines)
	result_next.text = "Next hunt" if won else "Try again"
	result_next.disabled = not can_continue
	show_screen("result")


# ------------------------------------------------------------------ cave wall

func _build_wall() -> void:
	var s := _screen("wall")
	var bg := TextureRect.new()
	bg.texture = preload("res://assets/textures/cave_wall.png")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.stretch_mode = TextureRect.STRETCH_SCALE
	bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	s.add_child(bg)
	wall_art = WallArt.new()
	wall_art.set_anchors_preset(Control.PRESET_FULL_RECT)
	wall_art.offset_top = 110
	wall_art.offset_bottom = -100
	wall_art.offset_left = 50
	wall_art.offset_right = -50
	s.add_child(wall_art)
	var t := _label("THE CAVE WALL", 46, OCHRE)
	t.position = Vector2(50, 30)
	s.add_child(t)
	wall_stats = _label("", 21, BONE)
	wall_stats.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	wall_stats.offset_left = 50
	wall_stats.offset_top = -78
	wall_stats.offset_bottom = -40
	wall_stats.offset_right = 900
	s.add_child(wall_stats)
	var back := _button("Back", "back", 160)
	back.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	back.offset_left = -200
	back.offset_top = -94
	back.offset_right = -40
	back.offset_bottom = -32
	s.add_child(back)


func show_wall() -> void:
	wall_art.entries = Save.d["wall"]
	wall_art.queue_redraw()
	var d: Dictionary = Save.d
	wall_stats.text = "Hunts won %d of %d  ·  best hunt %d  ·  streak %d  ·  %s tips" % [
		d["wins"], d["hunts"], d["best"], d["streak"], Data.TIERS[d["tier"]]["name"]]
	show_screen("wall")


# ------------------------------------------------------------------ settings & pause

func _build_settings() -> void:
	var s := _screen("settings")
	var v := _center_panel(s, 560)
	v.add_child(_label("SETTINGS", 40, OCHRE, HORIZONTAL_ALIGNMENT_CENTER))
	settings_box = VBoxContainer.new()
	settings_box.add_theme_constant_override("separation", 10)
	v.add_child(settings_box)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 14)
	row.add_child(_button("Back", "back", 180))
	row.add_child(_button("Reset progress", "reset", 240))
	v.add_child(row)


func show_settings() -> void:
	for c in settings_box.get_children():
		c.queue_free()
	_toggle("Sound", "sound")
	_toggle("Full aiming arc (easier)", "full_arc")
	var q := HBoxContainer.new()
	q.add_child(_label("Graphics", 22))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	q.add_child(sp)
	var opt := OptionButton.new()
	for name in ["Low", "Medium", "High"]:
		opt.add_item(name)
	opt.selected = clampi(Save.setting("quality"), 0, 2) if Save.setting("quality") >= 0 else 1
	opt.item_selected.connect(func(i): setting_changed.emit("quality", i))
	opt.custom_minimum_size = Vector2(180, 52)
	q.add_child(opt)
	settings_box.add_child(q)
	show_screen("settings")


func _toggle(text: String, key: String) -> void:
	var c := CheckButton.new()
	c.text = text
	c.button_pressed = bool(Save.setting(key))
	c.toggled.connect(func(on): setting_changed.emit(key, on))
	settings_box.add_child(c)


func _build_pause() -> void:
	var s := _screen("pause")
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.45)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	s.add_child(dim)
	var v := _center_panel(s, 460)
	v.add_child(_label("PAUSED", 40, OCHRE, HORIZONTAL_ALIGNMENT_CENTER))
	v.add_child(_button("Resume", "resume"))
	v.add_child(_button("Give up this hunt", "forfeit"))


# ------------------------------------------------------------------ custom drawing

class TokenRow:
	extends Control
	var count := 5

	func _draw() -> void:
		for i in Save.MAX_TOKENS:
			var c := Vector2(20 + i * 40, 20)
			if i < count:
				draw_circle(c, 15, Color(0.93, 0.62, 0.26))
				draw_circle(c, 7, Color(0.45, 0.25, 0.08))
			else:
				draw_arc(c, 14, 0, TAU, 24, Color(0.75, 0.65, 0.5, 0.7), 3.0)


class WallArt:
	extends Control
	var entries := []

	func _draw() -> void:
		var paint := Color(0.78, 0.32, 0.16, 0.92)
		var dark := Color(0.12, 0.07, 0.05, 0.85)
		if entries.is_empty():
			var f := ThemeDB.fallback_font
			draw_string(f, Vector2(0, 60), "No trophies yet. Win a hunt and it gets painted here.",
				HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Color(0.95, 0.88, 0.75, 0.85))
			return
		var cols: int = maxi(4, int(size.x / 190))
		var cell := Vector2(size.x / cols, 150)
		for i in entries.size():
			var e: Dictionary = entries[i]
			var c := Vector2((i % cols + 0.5) * cell.x, (i / cols + 0.5) * cell.y)
			if c.y > size.y:
				break
			var col := dark if e.get("leader", false) else paint
			_glyph(e["species"], c, 58.0 if e.get("leader", false) else 46.0, col)
			if e.get("leader", false):
				_hand(c + Vector2(48, -30), paint)

	func _glyph(sp: String, c: Vector2, s: float, col: Color) -> void:
		var w := 5.0
		match sp:
			"goat":
				draw_polyline(PackedVector2Array([c + Vector2(-s, -0.1 * s), c + Vector2(0.7 * s, -0.25 * s), c + Vector2(1.0 * s, -0.6 * s)]), col, w)
				for x in [-0.8, -0.5, 0.35, 0.6]:
					draw_line(c + Vector2(x * s, -0.15 * s), c + Vector2(x * s, 0.6 * s), col, w)
				draw_polyline(PackedVector2Array([c + Vector2(0.95 * s, -0.6 * s), c + Vector2(0.7 * s, -1.1 * s), c + Vector2(0.2 * s, -1.0 * s)]), col, w)
			"tiger":
				draw_polyline(PackedVector2Array([c + Vector2(-1.1 * s, -0.3 * s), c + Vector2(-s, -0.1 * s), c + Vector2(0.7 * s, -0.2 * s)]), col, w + 2)
				draw_circle(c + Vector2(0.9 * s, -0.3 * s), 0.25 * s, col)
				draw_line(c + Vector2(0.95 * s, -0.15 * s), c + Vector2(0.95 * s, 0.25 * s), col, 3.0)
				for x in [-0.85, -0.6, 0.4, 0.62]:
					draw_line(c + Vector2(x * s, -0.15 * s), c + Vector2(x * s + 0.1 * s, 0.6 * s), col, w)
			"mammoth":
				var pts := PackedVector2Array()
				for k in 13:
					var a := PI + PI * k / 12.0
					pts.append(c + Vector2(cos(a) * s, sin(a) * 0.8 * s))
				draw_polyline(pts, col, w + 2)
				draw_line(c + Vector2(-s, 0), c + Vector2(s, 0), col, w)
				for x in [-0.75, -0.45, 0.45, 0.75]:
					draw_line(c + Vector2(x * s, 0), c + Vector2(x * s, 0.7 * s), col, w + 2)
				draw_polyline(PackedVector2Array([c + Vector2(s, -0.3 * s), c + Vector2(1.25 * s, 0.2 * s), c + Vector2(1.15 * s, 0.6 * s)]), col, w)
				draw_arc(c + Vector2(1.25 * s, 0.05 * s), 0.35 * s, -0.3, 2.2, 10, Color(0.93, 0.88, 0.78, 0.9), 3.0)

	func _hand(c: Vector2, col: Color) -> void:
		draw_circle(c, 11, col)
		for k in 5:
			var a := -2.6 + k * 0.5
			draw_line(c, c + Vector2(cos(a), sin(a)) * 22, col, 5.0)
