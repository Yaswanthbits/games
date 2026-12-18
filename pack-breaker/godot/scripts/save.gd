extends Node
## Persistent progress and the hunt-token economy (autoload "Save").
## Each hunt stakes one token; a win refunds it. Tokens refill one at a time.

signal changed

const PATH := "user://packbreaker.save"
const MAX_TOKENS := 5

var minutes_per_token := 30.0
var time_offset := 0.0    # tests can fast-forward the clock
var persist := true
var d := {}


func _ready() -> void:
	load_game()
	tick()


func defaults() -> Dictionary:
	return {
		"hunt": 1, "tokens": MAX_TOKENS, "regen_at": 0.0, "tier": 0, "best": 0, "wins": 0, "hunts": 0,
		"streak": 0, "wall": [], "tutorial": true,
		"settings": {"sound": true, "full_arc": false, "quality": -1},
	}


func now() -> float:
	return Time.get_unix_time_from_system() + time_offset


func load_game() -> void:
	d = defaults()
	if not persist or not FileAccess.file_exists(PATH):
		return
	var f := FileAccess.open(PATH, FileAccess.READ)
	if f == null:
		return
	var parsed = JSON.parse_string(f.get_as_text())
	if parsed is Dictionary:
		for k in parsed:
			if k == "settings" and parsed[k] is Dictionary:
				for s in parsed[k]:
					d["settings"][s] = parsed[k][s]
			else:
				d[k] = parsed[k]


func save_game() -> void:
	changed.emit()
	if not persist:
		return
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(d))


func reset() -> void:
	d = defaults()
	save_game()


## Refill tokens that have recharged since the last check.
func tick() -> void:
	var t := now()
	var dirty := false
	while d["tokens"] < MAX_TOKENS and d["regen_at"] > 0.0 and t >= d["regen_at"]:
		d["tokens"] += 1
		d["regen_at"] = d["regen_at"] + minutes_per_token * 60.0 if d["tokens"] < MAX_TOKENS else 0.0
		dirty = true
	if d["tokens"] >= MAX_TOKENS and d["regen_at"] != 0.0:
		d["regen_at"] = 0.0
		dirty = true
	if dirty:
		save_game()


func seconds_to_next() -> float:
	if d["tokens"] >= MAX_TOKENS or d["regen_at"] <= 0.0:
		return 0.0
	return maxf(0.0, d["regen_at"] - now())


func can_hunt() -> bool:
	tick()
	return d["tokens"] > 0


func stake() -> bool:
	tick()
	if d["tokens"] <= 0:
		return false
	if d["tokens"] >= MAX_TOKENS:
		d["regen_at"] = now() + minutes_per_token * 60.0
	d["tokens"] -= 1
	d["hunts"] += 1
	save_game()
	return true


## Returns a dictionary describing what the win unlocked.
func record_win(cfg: Dictionary) -> Dictionary:
	var out := {"tier_up": false}
	d["tokens"] = mini(MAX_TOKENS, d["tokens"] + 1)
	if d["tokens"] >= MAX_TOKENS:
		d["regen_at"] = 0.0
	d["wins"] += 1
	d["streak"] += 1
	d["best"] = maxi(d["best"], d["hunt"])
	d["wall"].append({"species": cfg["species"], "leader": cfg["leader"], "hunt": cfg["hunt"], "count": cfg["count"]})
	if cfg["leader"] and d["tier"] < Data.TIERS.size() - 1:
		d["tier"] += 1
		out["tier_up"] = true
	d["hunt"] += 1
	d["tutorial"] = false
	save_game()
	return out


func record_loss() -> void:
	d["streak"] = 0
	save_game()


func setting(key: String):
	return d["settings"].get(key)


func set_setting(key: String, value) -> void:
	d["settings"][key] = value
	save_game()


func fmt_time(sec: float) -> String:
	var s := int(ceil(sec))
	if s >= 3600:
		return "%d:%02d:%02d" % [s / 3600, (s / 60) % 60, s % 60]
	return "%d:%02d" % [s / 60, s % 60]
