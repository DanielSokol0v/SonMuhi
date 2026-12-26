class_name Snd
extends Node
## Музыка и звуки. Для каждого места свой список треков: доиграл трек или сменилось место, звучит следующий.
## Музыка общая для всех, по ней считается попадание в бит и двигаются персонажи.

const BPM := {"menu": 72, "doors": 84, "shop": 80, "shop2": 86, "fight0": 90, "fight1": 95, "fight2": 76, "fight3": 82, "fight4": 88, "fight5": 102, "fight6": 71, "fight7": 93, "boss0": 112, "boss1": 100, "boss2": 118}
static var lists := {"menu": ["menu", "doors"], "doors": ["doors", "menu"], "shop": ["shop", "shop2"], "boss": ["boss0", "boss1", "boss2"],
	"fight": ["fight7", "fight0", "fight4", "fight2", "fight1", "fight6", "fight5", "fight3"]}
static var beat := 60.0 / 72.0
static var me: Snd
var music := AudioStreamPlayer.new()
var spare := AudioStreamPlayer.new()
var deep := AudioStreamPlayer.new()
var pool: Array[AudioStreamPlayer] = []
var place := ""
var now := ""
var clock := 0.0
var last := 0.0
var fade: Tween
var mute: Tween
var slow := 1.0       # от страха музыка тянется медленнее и ниже
var low := AudioEffectLowPassFilter.new()
var low_fx := AudioEffectLowPassFilter.new()
var heart := 0.0
var beat_no := 0
var next_whisper := 6.0
var quiet := false


func _ready() -> void:
	me = self
	for b: String in ["Music", "Fx", "Dread", "Heart"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	# Музыка с выстрелами вместе громче предела, без ограничителя это слышно как треск.
	var lim := AudioEffectHardLimiter.new()
	lim.ceiling_db = -1.0
	AudioServer.add_bus_effect(0, lim)
	# Под водой: без воздуха слышны одни низы.
	low.cutoff_hz = 20000
	low_fx.cutoff_hz = 20000
	low.resonance = 0.6
	low.db = AudioEffectFilter.FILTER_12DB
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Music"), low)
	AudioServer.add_bus_effect(AudioServer.get_bus_index("Fx"), low_fx)
	for p: AudioStreamPlayer in [music, spare, deep]:
		p.bus = "Music"
		add_child(p)
	for i in 14:
		var p := AudioStreamPlayer.new()
		p.bus = "Fx"
		add_child(p)
		pool.append(p)
	deep.bus = "Dread"
	deep.stream = _loop("m_abyss")
	deep.volume_db = -60
	deep.play()


func _loop(n: String) -> AudioStreamOggVorbis:
	var s: AudioStreamOggVorbis = load("res://audio/%s.ogg" % n)
	s.loop = true
	return s


func _process(delta: float) -> void:
	clock += delta * slow
	# Трек прошёл круг: следующий вступает ровно на первую долю.
	var at := music.get_playback_position() if AudioServer.get_driver_name() != "Dummy" else fposmod(clock, music.stream.get_length()) if music.stream else 0.0
	if at < last - 5.0 and lists[place].size() > 1:
		_next(0.25)
	else:
		last = at
	var b := int(beats())
	if b != beat_no:
		beat_no = b
		if heart > 0.05 and not quiet:
			play("heart", lerpf(1.08, 0.92, heart), lerpf(-26.0, 6.0, sqrt(heart)), "Heart")
	next_whisper -= delta * smoothstep(0.35, 0.9, heart_fear) * (0.0 if alone else 1.0)
	if next_whisper < 0.0:
		next_whisper = randf_range(3.5, 8.0)
		play(["whisper0", "whisper1", "whisper2", "creak"].pick_random(), randf_range(0.8, 1.05), lerpf(-12.0, 0.0, heart_fear), "Dread")


## Место: menu, doors, shop, fight, boss. На новом месте всегда новый трек.
static func tune(n: String) -> void:
	hush(false)
	dread_back()
	if me == null or me.place == n:
		return
	me.place = n
	me._next(0.5)


func _next(sec: float) -> void:
	var l: Array = lists[place]
	if l[0] == now:
		l.append(l.pop_front())
	now = l[0]
	l.append(l.pop_front())
	beat = 60.0 / BPM[now]
	var old := music
	music = spare
	spare = old
	music.stream = _loop("m_" + now)
	music.volume_db = -6.0
	music.play()
	clock = 0
	last = 0
	if fade:
		fade.kill()
	fade = create_tween()
	fade.tween_property(old, "volume_db", -60.0, sec)
	fade.tween_callback(old.stop)


var heart_fear := 0.0


## Страх (0–1) замедляет и глушит музыку, поднимает гул, сердце и шёпот. Без воздуха (choke 0–1) всё звучит из-под воды.
static func dread(f: float, choke: float) -> void:
	if me == null:
		return
	var k := smoothstep(0.25, 1.0, f)
	me.slow = lerpf(1.0, 0.72, k)
	me.music.pitch_scale = me.slow
	me.spare.pitch_scale = me.slow
	me.heart_fear = f
	me.heart = maxf(smoothstep(0.4, 1.0, f), choke)
	me.deep.volume_db = lerpf(-50.0, -1.0, pow(clampf(f, 0.0, 1.0), 0.45))
	# Чем меньше воздуха, тем тише всё, кроме сердца.
	if not me.quiet and (me.mute == null or not me.mute.is_running()):
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Music"), linear_to_db(maxf(me.level * lerpf(1.0, 0.3, choke * choke), 0.0001)))
	var top := lerpf(20000.0, 2400.0, pow(k, 0.5))
	me.low.cutoff_hz = minf(top, 20000.0 * pow(0.016, choke))
	me.low_fx.cutoff_hz = 20000.0 * pow(0.045, choke)


## Тишина на время сцены: музыка обрывается, потом возвращается.
static func hush(on: bool) -> void:
	if me == null or me.quiet == on:
		return
	me.quiet = on
	if me.mute:
		me.mute.kill()
	me.mute = me.create_tween()
	var i := AudioServer.get_bus_index("Music")
	me.mute.tween_method(func(v: float) -> void: AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * me.level, 0.0001))), 1.0 if on else 0.0, 0.0 if on else 1.0, 0.9 if on else 1.2)


var level := 0.7
var alone := false


## Остаётся одно сердце: гул и шёпот тоже замолкают.
static func only_heart(on: bool) -> void:
	hush(on)
	if me == null or me.alone == on:
		return
	me.alone = on
	var i := AudioServer.get_bus_index("Dread")
	me.create_tween().tween_method(func(v: float) -> void: AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * me.level, 0.0001))), 1.0 if on else 0.0, 0.0 if on else 1.0, 2.5 if on else 0.6)


static func dread_back() -> void:
	if me and me.alone:
		me.alone = false
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Dread"), linear_to_db(maxf(me.level, 0.0001)))




static func play(n: String, pitch := 1.0, db := 0.0, bus := "Fx") -> void:
	if me == null:
		return
	for p in me.pool:
		if not p.playing:
			p.stream = load("res://audio/%s.wav" % n)
			p.pitch_scale = pitch
			p.volume_db = db - 3.0
			p.bus = bus
			p.play()
			return


## Сколько ударов прошло с начала трека.
static func beats() -> float:
	if me == null:
		return 0.5
	var t := me.clock
	if me.music.playing and AudioServer.get_driver_name() != "Dummy":
		t = me.music.get_playback_position() + (AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency()) * me.slow
	return t / beat


## Доля удара: 0 ровно в бит, растёт до 1 к следующему.
static func phase() -> float:
	return fposmod(beats(), 1.0)


static func on_beat() -> bool:
	var p := phase()
	return p < 0.2 or p > 0.8


static func volume(bus: String, v: float) -> void:
	if bus == "Music":
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Dread"), linear_to_db(maxf(v, 0.0001)))
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Heart"), linear_to_db(sqrt(maxf(v, 0.0001))))
		if me:
			me.level = v
			if me.quiet:
				return
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index(bus), linear_to_db(maxf(v, 0.0001)))
