extends Node
## Sound effects (autoload "Sfx"). All sounds are synthesised by tools/make_assets.py.

const NAMES := ["whoosh", "thud", "vital", "ground", "goat", "tiger", "mammoth", "win", "lose", "click", "horn"]

var streams := {}
var pool: Array[AudioStreamPlayer] = []
var ambience: AudioStreamPlayer


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n in NAMES:
		streams[n] = load("res://assets/audio/%s.wav" % n)
	for i in 10:
		var p := AudioStreamPlayer.new()
		add_child(p)
		pool.append(p)
	ambience = AudioStreamPlayer.new()
	var wind: AudioStreamWAV = load("res://assets/audio/wind.wav")
	wind.loop_mode = AudioStreamWAV.LOOP_FORWARD
	wind.loop_end = wind.data.size() / 2
	ambience.stream = wind
	ambience.volume_db = -16.0
	add_child(ambience)


func enabled() -> bool:
	return Save.setting("sound") != false


func play(name: String, volume_db := 0.0, pitch := 1.0) -> void:
	if not enabled() or not streams.has(name):
		return
	for p in pool:
		if not p.playing:
			p.stream = streams[name]
			p.volume_db = volume_db
			p.pitch_scale = pitch
			p.play()
			return


func set_ambience(on: bool) -> void:
	if on and enabled():
		if not ambience.playing:
			ambience.play()
	else:
		ambience.stop()
