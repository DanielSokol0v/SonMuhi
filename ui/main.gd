extends Control
## Экраны вне боя: меню, режимы, двери, награды, закуп, итоги. Бой живёт в fight_view.gd.

var run: Run
var book := {"music": 0.7, "fx": 0.8, "records": {}, "seen": false, "full": false, "deck": "classic", "runs": 0}
var path := "user://"
var page: Control
var front := Control.new()
var bg := TextureRect.new()
var deepster: Puppet
var hint_box: Panel
var hint_text: Label
var hint_id := 0
var fear_shown := 0.0
var choke := 0.0          # 0 воздуха хватает, 1 его нет
var veil := ColorRect.new()
var watch := Control.new()
var stare: Array = []
var dim := 1.0
var dim_wait := 4.0
var busy := false
var time := 0.0
var dot := GradientTexture2D.new()
var lamps: Array[PointLight2D] = []
var glare: Array = []
var next_lamp := 2


func _ready() -> void:
	dot.width = 48
	dot.height = 48
	dot.fill = GradientTexture2D.FILL_RADIAL
	dot.fill_from = Vector2(0.5, 0.5)
	dot.fill_to = Vector2(1.0, 0.5)
	dot.gradient = Gradient.new()
	dot.gradient.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
	dot.gradient.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.5), Color(1, 1, 1, 0)])
	theme = Kit.setup()
	add_child(Snd.new())
	var saved := _read("book.save")
	book.merge(saved, true)
	Snd.volume("Music", book.music)
	Snd.volume("Fx", book.fx)
	if book.full:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	DisplayServer.window_set_title("Сон мухи")
	bg.set_anchors_preset(PRESET_FULL_RECT)
	bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	bg.mouse_filter = MOUSE_FILTER_IGNORE
	bg.material = ShaderMaterial.new()
	bg.material.shader = load("res://ui/water.gdshader")
	bg.material.set_shader_parameter("noise", Kit.art("noise"))
	add_child(bg)
	_lights()
	Puppet.sheet("fly", true)
	deepster = Puppet.make(self, "abyss", Rect2(330, 760, 620, 620))
	watch.mouse_filter = MOUSE_FILTER_IGNORE
	watch.draw.connect(_draw_watch)
	add_child(watch)
	var bubbles := CPUParticles2D.new()
	bubbles.position = Vector2(640, 760)
	bubbles.amount = 34
	bubbles.lifetime = 11
	bubbles.preprocess = 11
	bubbles.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	bubbles.emission_rect_extents = Vector2(660, 10)
	bubbles.gravity = Vector2.ZERO
	bubbles.direction = Vector2.UP
	bubbles.spread = 8
	bubbles.initial_velocity_min = 40
	bubbles.initial_velocity_max = 110
	bubbles.scale_amount_min = 0.05
	bubbles.scale_amount_max = 0.2
	bubbles.texture = _bubble()
	bubbles.color = Color(0.7, 1, 1, 0.3)
	add_child(bubbles)
	page = Control.new()
	add_child(page)
	veil.size = Vector2(1280, 720)
	veil.mouse_filter = MOUSE_FILTER_IGNORE
	veil.z_index = 40
	veil.material = ShaderMaterial.new()
	veil.material.shader = load("res://ui/dread.gdshader")
	veil.material.set_shader_parameter("noise", Kit.art("noise"))
	add_child(veil)
	front.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(front)
	hint_box = Panel.new()
	hint_box.add_theme_stylebox_override("panel", Kit.box(Color(0.04, 0.06, 0.1, 0.96), Kit.GOLD, 1, 7))
	add_child(hint_box)
	hint_box.mouse_filter = MOUSE_FILTER_IGNORE
	hint_box.z_index = 50
	hint_text = Kit.label(hint_box, "", Rect2(12, 8, 286, 64), 17)
	hint_box.hide()
	menu()


## Лампы: 0 ходит за мышью, 1 дышит в бит сверху, 2–4 вспышки, 5 красная из глубины. Одни и те же светят и на зал, и на предметы.
func _lights() -> void:
	var g := GradientTexture2D.new()
	g.width = 256
	g.height = 256
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.gradient = Gradient.new()
	g.gradient.offsets = PackedFloat32Array([0.0, 0.25, 0.6, 1.0])
	g.gradient.colors = PackedColorArray([Color.WHITE, Color(0.55, 0.55, 0.55), Color(0.14, 0.14, 0.14), Color.BLACK])
	for i in 6:
		var l := PointLight2D.new()
		l.texture = g
		l.texture_scale = [2.6, 7.0, 4.0, 4.0, 4.0, 6.0][i]
		l.height = [70, 160, 60, 60, 60, 90][i]
		l.range_item_cull_mask = Kit.LIT
		l.range_z_max = 1000
		l.color = [Color("ffd49a"), Color("7fe8e0"), Color.WHITE, Color.WHITE, Color.WHITE, Color("ff2840")][i]
		l.energy = 0
		add_child(l)
		lamps.append(l)
	lamps[1].position = Vector2(640, 60)
	lamps[5].position = Vector2(640, 760)


## Вспышка выстрела или взрыва.
func flare(at: Vector2, c: Color, power := 2.0) -> void:
	var l := lamps[next_lamp]
	next_lamp = 2 + (next_lamp - 1) % 3
	l.position = at
	l.color = c
	l.energy = power


func _shine(delta: float) -> void:
	var beat := pow(1.0 - Snd.phase(), 3.0)
	lamps[0].position = pointer
	lamps[0].energy = 0.75 * dim
	lamps[1].energy = (0.22 + beat * 0.3) * dim * (1.0 - fear_shown / 130.0)
	lamps[5].energy = maxf(0.0, fear_shown - 25.0) / 75.0 * (1.1 + 0.5 * sin(time * 2.0))
	var pos := []
	var col := []
	for i in 6:
		var l := lamps[i]
		if i in [2, 3, 4]:
			l.energy = move_toward(l.energy, 0.0, delta * (4.0 + l.energy * 5.0))
		pos.append(Vector4(l.position.x / 1280, l.position.y / 720, [0.25, 0.1, 0.15, 0.15, 0.15, 0.2][i], [9.0, 3.0, 7.0, 7.0, 7.0, 5.0][i]))
		col.append(Vector4(l.color.r, l.color.g, l.color.b, l.energy * [0.9, 0.8, 1.0, 1.0, 1.0, 0.7][i]))
	bg.material.set_shader_parameter("lamp_pos", pos)
	bg.material.set_shader_parameter("lamp_col", col)
	var m := (pointer / Vector2(1280, 720) - Vector2(0.5, 0.5)).clampf(-0.5, 0.5)
	look = look.lerp(m, 1.0 - exp(-3.0 * delta))
	bg.material.set_shader_parameter("look", look)


var look := Vector2.ZERO
var pointer := Vector2(640, 360)


func _input(e: InputEvent) -> void:
	if e is InputEventMouse:
		pointer = e.position
	if e is InputEventMouseButton and e.pressed:
		hint_id += 1
		hint_box.hide()


func hall(n: String) -> void:
	bg.texture = load("res://art/%s.png" % n)
	bg.material.set_shader_parameter("table", 0.0 if n == "menu" else 1.0)
	bg.material.set_shader_parameter("data", load("res://art/d_%s.png" % n))
	var c: Color = {"bg0": Color(0.10, 0.50, 0.55), "bg1": Color(0.55, 0.27, 0.12), "bg2": Color(0.10, 0.32, 0.60), "bg3": Color(0.62, 0.26, 0.14), "bg4": Color(0.05, 0.28, 0.40), "menu": Color(0.14, 0.52, 0.55)}[n]
	bg.material.set_shader_parameter("water", Vector3(c.r, c.g, c.b))


## Четыре зала сменяют друг друга каждые пять этажей: хауз, двор, точка Б, дно.
func zone() -> int:
	return (run.floor_no - 1) / 5 % 4


func depth_hall() -> String:
	return ["bg0", "bg2", "bg3", "bg4"][zone()]


func _bubble() -> ImageTexture:
	var im := Image.create(48, 48, true, Image.FORMAT_RGBA8)
	for y in 48:
		for x in 48:
			var d := Vector2(x - 23.5, y - 23.5).length()
			im.set_pixel(x, y, Color(1, 1, 1, clampf(1.0 - absf(d - 20.0) / 2.5, 0, 1) + (0.8 if Vector2(x - 15, y - 15).length() < 4 else 0.0)))
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


func _process(delta: float) -> void:
	time += delta
	var f: float = run.fear if run else 12.0
	fear_shown = lerpf(fear_shown, f, 1.0 - exp(-2.0 * delta))
	bg.material.set_shader_parameter("fear", fear_shown / 100.0)
	bg.material.set_shader_parameter("pulse", pow(1.0 - Snd.phase(), 3.0))
	var short := smoothstep(0.42, 0.0, float(run.air) / run.max_air) if run and run.air < run.max_air else 0.0
	choke = lerpf(choke, short, 1.0 - exp(-1.8 * delta))
	var dread := clampf(fear_shown / 100.0, 0.0, 1.0)
	Puppet.dread = dread
	Puppet.pointer = pointer
	Snd.dread(dread, choke)
	# Свет в зале сбоит: от 45 страха лампы проседают на полсекунды.
	dim_wait -= delta
	if dim_wait < 0.0 and dread > 0.45:
		dim_wait = randf_range(4.0, 11.0) * (1.5 - dread)
		create_tween().tween_property(self, "dim", 0.12, 0.09)
		create_tween().tween_property(self, "dim", 1.0, 0.7).set_delay(randf_range(0.25, 0.7))
	bg.material.set_shader_parameter("dim", dim)
	bg.material.set_shader_parameter("deep", clampf((run.floor_no - 1) / 24.0, 0.0, 1.0) if run else 0.0)
	bg.material.set_shader_parameter("choke", choke)
	veil.material.set_shader_parameter("fear", dread)
	veil.material.set_shader_parameter("choke", choke)
	veil.material.set_shader_parameter("beat", pow(1.0 - Snd.phase(), 3.0))
	if choke > 0.25 and randf() < delta * 0.35 * choke:
		Snd.play("glug", randf_range(0.8, 1.2), -6)
	watch.queue_redraw()
	_shine(delta)
	# Чем страшнее, тем ближе то, что внизу.
	var k := clampf((fear_shown - 15.0) / 85.0, 0, 1)
	var big := 620.0 + k * k * 260.0
	deepster.size = Vector2(big, big)
	deepster.position = Vector2(640 - big / 2 + sin(time * 0.21) * 60, lerpf(780.0, 375.0 - big / 2, pow(k, 0.8)) + sin(time * 0.5) * 12)
	deepster.modulate = Color(0.75, 0.72, 0.78, minf(1.0, k * 1.25)) * Color(dim, dim, dim)
	if hint_box.visible:
		var m := pointer
		hint_box.position = Vector2(m.x + 18 if m.x < 990 else m.x - hint_box.size.x - (108 if m.y > 480 else 18), clampf(m.y + 20 if m.y < 480 else m.y - hint_box.size.y - 14, 6, 714 - hint_box.size.y))


## Глаза в темноте зала: смотрят на мышь и закрываются, если к ним приблизиться.
func _draw_watch() -> void:
	var n := int(clampf((fear_shown - 38.0) / 6.0, 0, 10)) if run and run.air > 0 else 0
	while stare.size() < 10:
		stare.append({"at": Vector2.ZERO, "open": 0.0, "till": 0.0, "s": 1.0})
	for i in 10:
		var e: Dictionary = stare[i]
		if time > e.till and e.open <= 0.01:
			e.at = Vector2(randf_range(255, 1025), randf_range(70, 440))
			e.till = time + randf_range(2.5, 8.0)
			e.s = randf_range(0.6, 1.5)
		var want: float = 1.0 if i < n and time < e.till - 0.4 and e.at.distance_to(pointer) > 95 else 0.0
		e.open = move_toward(e.open, want, get_process_delta_time() * (2.0 if want else 7.0))
		if e.open <= 0.01:
			continue
		var look_at: Vector2 = (pointer - e.at).limit_length(1.0)
		for s: int in [-1, 1]:
			watch.draw_set_transform(e.at + Vector2(s * 15 * e.s, 0), s * 0.22, Vector2(e.s, e.s * e.open * 0.62))
			watch.draw_texture_rect(dot, Rect2(-26, -30, 52, 60), false, Color(0.9, 0.12, 0.05, 0.28 * e.open))
			watch.draw_circle(Vector2.ZERO, 9.5, Color(0.95, 0.78, 0.42, 0.9 * e.open))
			watch.draw_circle(look_at * 4.0, 3.4, Color(0.02, 0, 0))
	watch.draw_set_transform(Vector2.ZERO)


## Муха с теми лапками, что остались.
func fly_id() -> String:
	return "fly" if run == null or run.legs >= 6 else "fly%d" % maxi(1, run.legs)


## Сыграть сцену поверх экрана.
func scene(act: Callable) -> void:
	hint_id += 1
	hint_box.hide()
	for old in get_children():
		if old is Scare:
			old.queue_free()
	var s := Scare.new(self)
	add_child(s)
	await act.call(s)


func _unhandled_key_input(e: InputEvent) -> void:
	if e.pressed and e.keycode == KEY_F11:
		full()


# --- общее

func _read(n: String) -> Dictionary:
	if not FileAccess.file_exists(path + n):
		return {}
	var v: Variant = str_to_var(FileAccess.get_file_as_string(path + n))
	return v if v is Dictionary else {}


func _write(n: String, d: Dictionary) -> void:
	var f := FileAccess.open(path + n, FileAccess.WRITE)
	f.store_string(var_to_str(d))


func keep() -> void:
	_write("book.save", book)


func save_run() -> void:
	_write("run.save", run.save())


func drop_run() -> void:
	if FileAccess.file_exists(path + "run.save"):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path + "run.save"))


func clear(back := "") -> void:
	hint_box.hide()
	for c in page.get_children() + front.get_children():
		c.queue_free()
	if back != "":
		hall(back)
	page.modulate.a = 0
	page.position.y = 18
	var t := create_tween().set_parallel().set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	t.tween_property(page, "modulate:a", 1.0, 0.25)
	t.tween_property(page, "position:y", 0.0, 0.35)


func tip(c: Control, f: Callable) -> void:
	c.mouse_filter = MOUSE_FILTER_STOP if c.mouse_filter == MOUSE_FILTER_IGNORE else c.mouse_filter
	c.mouse_entered.connect(func() -> void:
		var s: String = f.call()
		if s == "":
			return
		# Подсказка ждёт, пока мышь остановится: иначе она закрывает карты на ходу.
		hint_id += 1
		var mine := hint_id
		await get_tree().create_timer(0.35).timeout
		if mine != hint_id or not is_instance_valid(c):
			return
		hint_text.text = s
		var h := Kit.text.get_multiline_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, 286, 17).y + s.count("\n") + 24
		hint_box.size = Vector2(310, h)
		hint_text.size = Vector2(286, h - 14)
		hint_box.show())
	var off := func() -> void:
		hint_id += 1
		hint_box.hide()
	c.mouse_exited.connect(off)
	c.tree_exiting.connect(off)


func full() -> void:
	book.full = not book.full
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if book.full else DisplayServer.WINDOW_MODE_WINDOWED)
	keep()


## Затемнение и окно поверх страницы.
func popup(title: String, r := Rect2(190, 70, 900, 580)) -> Panel:
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0.03, 0.72)
	shade.size = Vector2(1280, 720)
	front.add_child(shade)
	var p := Kit.panel(shade, r, Color(0.05, 0.05, 0.11, 0.45))
	Kit.label(p, title, Rect2(20, 18, r.size.x - 40, 50), 34, Kit.GOLD, true, true)
	return p


func shut(p: Panel) -> void:
	hint_box.hide()
	p.get_parent().queue_free()


# --- меню

func menu() -> void:
	run = null
	Snd.hush(false)
	Snd.tune("menu")
	clear("menu")
	var fly := Puppet.make(page, "fly", Rect2(660, 100, 530, 530))
	var t := fly.create_tween().set_loops()
	t.tween_property(fly, "position:y", 112.0, 2.6).set_trans(Tween.TRANS_SINE)
	t.tween_property(fly, "position:y", 86.0, 2.6).set_trans(Tween.TRANS_SINE)
	var hem := Control.new()
	hem.clip_contents = true
	hem.position = Vector2(0, 662)
	hem.size = Vector2(1280, 58)
	page.add_child(hem)
	for i in 5:
		var strip := TextureRect.new()
		strip.texture = Kit.art("ikat%d" % i)
		strip.stretch_mode = TextureRect.STRETCH_TILE
		strip.position = Vector2(i * 256, -35)
		strip.size = Vector2(256, 256)
		hem.add_child(strip)
	Kit.pic(page, "title", Rect2(44, 48, 600, 145))
	Kit.label(page, "Карты, стволы и бездонный хауз", Rect2(84, 200, 520, 40), 24)
	var y := 268.0
	if FileAccess.file_exists(path + "run.save"):
		Kit.button(page, "ПРОДОЛЖИТЬ", Rect2(80, y, 330, 60), resume, Color("14605c"), 27)
		y += 72
	Kit.button(page, "НЫРНУТЬ", Rect2(80, y, 330, 60), modes, Color("8c1c38"), 27)
	Kit.button(page, "КАК ИГРАТЬ", Rect2(80, y + 72, 330, 48), rules, Color("28304c"), 21)
	Kit.button(page, "НАСТРОЙКИ", Rect2(80, y + 130, 330, 48), settings, Color("28304c"), 21)
	Kit.button(page, "ВЫЙТИ", Rect2(80, y + 188, 330, 48), func() -> void: get_tree().quit(), Color("28304c"), 21)


func resume() -> void:
	run = Run.restore(_read("run.save"))
	route()


## Куда идти по состоянию забега.
func route() -> void:
	match run.state:
		"shop": shop()
		"prize": prize()
		_: doors()


func settings() -> void:
	var p := popup("НАСТРОЙКИ", Rect2(390, 160, 500, 380))
	var y := 84
	for k: Array in [["Музыка", "music", "Music"], ["Звуки", "fx", "Fx"]]:
		Kit.label(p, k[0], Rect2(40, y, 140, 30), 20)
		var s := HSlider.new()
		s.max_value = 1.0
		s.step = 0.05
		s.value = book[k[1]]
		s.position = Vector2(190, y + 4)
		s.size = Vector2(270, 24)
		s.value_changed.connect(func(v: float) -> void:
			book[k[1]] = v
			Snd.volume(k[2], v)
			keep())
		p.add_child(s)
		y += 56
	Kit.button(p, "ВО ВЕСЬ ЭКРАН (F11)", Rect2(100, 208, 300, 48), full, Color("28304c"))
	Kit.button(p, "ГОТОВО", Rect2(150, 300, 200, 50), shut.bind(p))


func rules() -> void:
	var p := popup("КАК ИГРАТЬ", Rect2(90, 34, 1100, 652))
	var a := [["p_dice", "Выложите до пяти карт на пять линий. Вместе они дают покерную комбинацию: её флоу и бит усиливают каждую карту."], ["p_ak", "Карта бьёт врага на своей линии: (сила + флоу) × бит. Карты вне комбинации бьют только своей силой."],
		["p_armor", "После удара отвечают враги. Карта на линии держит урон, равный своей силе. Остальное теряете воздухом."], ["p_note", "Кольцо у кнопки «ЧИТАЙ!» сжимается под музыку. Нажали в бит: урон +20% и меньше страха."],
		["p_eye", "Страх растёт с глубиной и с каждым ходом. От 30 он закрывает карты, от 60 враги звереют, на 100 глубина хватает муху и забирает лапку."], ["p_leg", "Лапку можно оторвать: бит ×2 в этом ходу, но рука меньше на карту, пока лапка не отрастёт."],
		["p_chain", "Голоса в голове: раз за бой каждый, бросок 2к6. Провал добавляет страха."], ["p_coin", "Карта на пустой линии приносит монету. За каждые 5 монет дают ещё одну после боя."]]
	for i in a.size():
		var x := 40 + (i % 2) * 520
		var y := 80 + (i / 2) * 82
		Kit.pic(p, a[i][0], Rect2(x, y, 62, 62))
		Kit.label(p, a[i][1], Rect2(x + 74, y, 436, 78), 18)
	combos(p, 412)
	Kit.button(p, "ПОНЯТНО", Rect2(450, 594, 200, 46), shut.bind(p))


func combos(p: Control, y: float) -> void:
	var i := 0
	for id: String in Data.COMBOS:
		var k: Array = Data.COMBOS[id]
		var lv: int = run.levels[id] if run else 0
		var x := 40 + (i % 2) * 520
		var yy := y + (i / 2) * 34
		Kit.label(p, "%s%s" % [k[0], "  ур. %d" % (lv + 1) if lv else ""], Rect2(x, yy, 210, 28), 18, Kit.GOLD)
		Kit.label(p, k[5], Rect2(x + 200, yy + 1, 214, 28), 17, Kit.PALE)
		Kit.label(p, "+%d  ×%s" % [k[1] + k[3] * lv, num(k[2] + k[4] * lv)], Rect2(x + 416, yy, 100, 28), 18, Kit.TEAL)
		i += 1


static func num(v: float) -> String:
	return str(int(v)) if absf(v - roundf(v)) < 0.05 else ("%.1f" % v).replace(".", ",")


func modes() -> void:
	clear("bg2")
	Kit.label(page, "ВО ЧТО ИГРАЕМ", Rect2(0, 18, 1280, 60), 44, Kit.GOLD, true, true)
	Kit.button(page, "НАЗАД", Rect2(24, 24, 130, 42), menu, Color("28304c"), 18)
	var i := 0
	for id: String in Data.MODES:
		var m: Array = Data.MODES[id]
		var r := Rect2(40 + (i % 4) * 304, 92 + (i / 4) * 238, 288, 224)
		var p := Kit.panel(page, r, Color(Color(m[3]).darkened(0.35), 0.34), Color(m[3]).lightened(0.6))
		Kit.pic(p, m[2], Rect2(196, 14, 78, 78))
		Kit.label(p, m[0], Rect2(24, 16, 172, 70), 25, Color(m[3]).lightened(0.4), false, true)
		Kit.label(p, m[1], Rect2(24, 92, 242, 74), 18)
		var best: int = book.records.get(id, 0)
		Kit.label(p, "Рекорд: %d м" % (best * 10) if best else "Ещё не ныряли", Rect2(24, 176, 126, 26), 16, Color("d0d8e0"))
		Kit.button(p, "НЫРНУТЬ", Rect2(152, 168, 116, 38), begin.bind(id), Color(m[3]).darkened(0.35), 18)
		i += 1
	var q := Kit.panel(page, Rect2(40, 574, 1200, 128))
	Kit.label(q, "КОЛОДА", Rect2(28, 18, 180, 30), 22, Kit.GOLD, false, true)
	Kit.label(q, "Для «Спуска», «Дыхания», «Баттла» и «Дна»", Rect2(28, 48, 190, 62), 16, Color("d0d8e0"))
	i = 0
	for d: String in Data.DECKS:
		var on: bool = book.deck == d
		var b := Kit.button(q, Data.DECKS[d][0], Rect2(222 + i * 240, 20, 224, 44), func() -> void:
			book.deck = d
			keep()
			modes(), Color("a86818") if on else Color("28304c"), 19)
		b.name = "Deck_" + d
		Kit.label(q, Data.DECKS[d][1], Rect2(222 + i * 240, 66, 224, 46), 17, Kit.PALE if on else Color("d0d8e0"), true)
		i += 1


func begin(mode: String) -> void:
	var plain: bool = mode in ["descent", "breath", "bosses", "abyss"]
	var day := Time.get_date_dict_from_system()
	run = Run.start(mode, book.deck if plain else "classic", day.year * 10000 + day.month * 100 + day.day if mode == "daily" else -1)
	book.runs += 1
	keep()
	save_run()
	Snd.play("boss", 1.3, -4)
	doors()
	if not book.seen:
		book.seen = true
		keep()
		rules()


# --- верхняя полоса забега

func bar() -> void:
	Kit.panel(page, Rect2(-30, -40, 1340, 102))
	Kit.label(page, "%d М" % (run.floor_no * 10), Rect2(20, 6, 130, 46), 32, Kit.TEAL, false, true)
	var x := 150
	for s: Array in [["p_heart", "%d/%d" % [run.air, run.max_air], "Воздух. Кончится: проснётесь."], ["p_eye", "%d" % run.fear, "Страх. На 100 глубина хватает муху."], ["p_leg", "%d/6" % run.legs, "Лапки. Карт в руке: лапки и ещё две."], ["p_coin", str(run.money), "Монеты. Каждые 5 дают ещё одну после боя, до пяти."]]:
		var ic := Kit.pic(page, s[0], Rect2(x, 10, 38, 38))
		tip(ic, func() -> String: return s[2])
		Kit.label(page, s[1], Rect2(x + 42, 12, 90, 34), 22, Kit.PALE, false, true)
		x += 122
	Kit.button(page, "КОЛОДА %d" % run.deck.size(), Rect2(880, 9, 150, 40), show_deck, Color("28304c"), 17)
	Kit.button(page, "КОМБО", Rect2(1040, 9, 100, 40), show_combos, Color("28304c"), 17)
	Kit.button(page, "МЕНЮ", Rect2(1150, 9, 110, 40), menu, Color("28304c"), 17)


func show_combos() -> void:
	var p := popup("КОМБИНАЦИИ", Rect2(90, 180, 1100, 330))
	combos(p, 74)
	Kit.button(p, "ЗАКРЫТЬ", Rect2(450, 270, 200, 46), shut.bind(p))


func show_deck() -> void:
	pick_card("КОЛОДА", Callable(), "ЗАКРЫТЬ")


## Выбор карты из колоды. done получает карту; пустой done значит просто смотреть.
func pick_card(title: String, done: Callable, cancel := "ОТМЕНА", skip := {}) -> void:
	var p := popup(title, Rect2(60, 24, 1160, 672))
	var sc := ScrollContainer.new()
	sc.position = Vector2(24, 74)
	sc.size = Vector2(1112, 530)
	p.add_child(sc)
	var g := GridContainer.new()
	g.columns = 10
	g.add_theme_constant_override("h_separation", 6)
	g.add_theme_constant_override("v_separation", 10)
	sc.add_child(g)
	var all := run.deck.filter(func(c: Dictionary) -> bool: return not is_same(c, skip))
	all.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.s < b.s if a.s != b.s else a.r > b.r)
	for c: Dictionary in all:
		c.hide = false
		var v := CardView.new(c)
		v.live = false
		v.mouse_filter = MOUSE_FILTER_PASS
		g.add_child(v)
		tip(v, v.hint)
		if done.is_valid():
			v.tapped.connect(func(_v: CardView) -> void:
				shut(p)
				done.call(c))
	Kit.button(p, cancel, Rect2(480, 616, 200, 44), shut.bind(p), Color("28304c"))


## Ряд мыслей с подсказками. В закупе по щелчку продаются.
func thought_row(at: Control, pos: Vector2, sale := false) -> Array:
	var out := []
	for i in 5:
		var p := Kit.socket(at, Rect2(pos + Vector2(i * 72, 0), Vector2(68, 68)), i < run.thoughts.size())
		out.append(p)
		if i >= run.thoughts.size():
			continue
		var k: Array = Data.THOUGHTS[run.thoughts[i]]
		Kit.pic(p, k[2], Rect2(8, 8, 52, 52))
		tip(p, func() -> String: return "%s\n%s%s%s" % [k[0], k[1], grown(k), "\nЩелчок: продать за %d" % maxi(1, k[3] / 2) if sale else ""])
		if sale:
			p.gui_input.connect(func(e: InputEvent) -> void:
				if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
					run.sell(i)
					Snd.play("coin")
					shop())
	return out


func grown(k: Array) -> String:
	for id: String in run.grown:
		if Data.THOUGHTS[id] == k:
			return "\nНакоплено: +%s" % num(run.grown[id])
	return ""


# --- двери

func doors() -> void:
	run.state = "doors"
	save_run()
	Snd.tune("doors")
	clear(depth_hall())
	bar()
	thought_row(page, Vector2(464, 74))
	Kit.label(page, "БОСС НА ГЛУБИНЕ" if run.is_boss() else "КУДА НЫРЯЕМ", Rect2(0, 146, 1280, 56), 40, Kit.GOLD, true, true)
	var n := run.doors.size()
	for i in n:
		var d: Dictionary = run.doors[i]
		var w := 520.0 if d.boss >= 0 else 370.0
		var p := Kit.panel(page, Rect2(640 - (n * (w + 24) - 24) / 2 + i * (w + 24), 214, w, 480), Color(0.6, 0.05, 0.1, 0.22) if d.boss >= 0 or d.elite else Color(0.05, 0.25, 0.35, 0.2))
		if d.boss >= 0:
			var b: Array = Data.BOSSES[d.boss]
			Puppet.make(p, b[1], Rect2(130, 20, 260, 260))
			Kit.label(p, b[0], Rect2(10, 288, w - 20, 44), 32, Kit.RED, true, true)
			Kit.label(p, b[3], Rect2(40, 332, w - 80, 50), 19, Kit.PALE, true)
			Kit.label(p, "Награда: мысль, голос +1, воздух +5, лапка", Rect2(20, 382, w - 40, 26), 17, Kit.TEAL, true)
		else:
			var dn: Array = Data.DOORS[d.bonus]
			Kit.label(p, "ЗЛОЙ ПОДЪЕЗД" if d.elite else "ПОДЪЕЗД %d" % (i + 1), Rect2(10, 18, w - 20, 38), 26, Kit.RED if d.elite else Kit.PALE, true, true)
			var kinds := {}
			for f: String in d.foes:
				kinds[f] = kinds.get(f, 0) + 1
			var j := 0
			for f: String in kinds:
				var cols := mini(4, kinds.size())
				var big := kinds.size() <= 3
				var s := 112.0 if big else 84.0
				var x := w / 2 - cols * (s + 2) / 2 + (j % 4) * (s + 2)
				var y := (82.0 if big else 52.0) + (j / 4) * 100
				var ic := Puppet.make(p, f, Rect2(x, y, s, s), 0.5 * (j % 2))
				tip(ic, func() -> String: return "%s\n%s" % [Data.FOES[f][0], Data.FOES[f][4]])
				Kit.label(p, "×%d" % kinds[f], Rect2(x, y + s - 6, s, 26), 19, Kit.PALE, true)
				j += 1
			Kit.label(p, "ЗА ПОБЕДУ", Rect2(10, 256, w - 20, 24), 17, Kit.GOLD, true)
			Kit.pic(p, dn[2], Rect2(w / 2 - 40, 280, 80, 74))
			Kit.label(p, "%s\n%s" % [dn[0], dn[1]] + ("\nи ещё 3 монеты" if d.elite else ""), Rect2(20, 350, w - 40, 62), 18, Kit.TEAL, true)
		Kit.button(p, "НЫРНУТЬ", Rect2(w / 2 - 100, 412, 200, 48), enter.bind(i), Color("8c1c38") if d.elite or d.boss >= 0 else Color("14605c"), 22).name = "Door%d" % i


func enter(i: int) -> void:
	run.door = run.doors[i]
	clear(depth_hall())
	Snd.tune("boss" if run.door.boss >= 0 else "fight")
	Puppet.keep_only(run.door.foes if run.door.boss < 0 else [Data.BOSSES[run.door.boss][1]])
	if run.door.boss >= 0:
		Snd.play("boss")
	var v := FightView.new()
	v.main = self
	page.add_child(v)


# --- после боя

func won(loot: Dictionary) -> void:
	run.heal_after()
	for v: int in loot.values():
		run.money += v
	run.state = "prize"
	if run.thoughts.has("glass") and run.rng.randi() % 6 == 0:
		run.thoughts.erase("glass")
	save_run()
	prize(loot)


func prize(loot := {}) -> void:
	Snd.tune("shop")
	clear()
	bar()
	Kit.label(page, "ВЫПЛЫЛИ", Rect2(0, 76, 1280, 60), 48, Kit.GOLD, true, true)
	var parts := []
	for k: String in loot:
		if loot[k] > 0:
			parts.append("%s +%d" % [k, loot[k]])
	if parts:
		Kit.plate(page, Rect2(290, 132, 700, 34))
	Kit.label(page, "Монеты: " + ", ".join(parts) if parts else "", Rect2(290, 134, 700, 30), 19, Kit.PALE, true)
	if run.door.boss >= 0:
		Kit.label(page, "Какой голос станет громче?", Rect2(0, 176, 1280, 40), 26, Kit.PALE, true, true)
		for i in 4:
			offer(i, 4, Data.VOICES[i][2], "%s %d → %d" % [Data.VOICES[i][0], run.voices[i], run.voices[i] + 1], Data.VOICES[i][1], func() -> void:
				run.boss_prize(i)
				Snd.play("ok")
				run.door.boss = -1
				run.door.bonus = "thought"
				save_run()
				prize())
		return
	var b: String = run.door.bonus
	Kit.label(page, Data.DOORS[b][0], Rect2(0, 176, 1280, 40), 28, Kit.TEAL, true, true)
	match b:
		"card":
			for i in 3:
				var c := run.new_card()
				offer(i, 3, "", Data.card_name(c), "%s: %s" % [Data.GEAR[c.g][0], Data.GEAR[c.g][1]], func() -> void:
					run.deck.append(c)
					shop_open(), c)
		"vinyl":
			var all: Array = Data.COMBOS.keys()
			run.shuffle(all)
			for i in 3:
				var k: Array = Data.COMBOS[all[i]]
				offer(i, 3, "p_vinyl", k[0], "%s\nФлоу +%d, бит +%s" % [k[5], k[3], num(k[4])], func() -> void:
					run.levels[all[i]] += 1
					shop_open())
		"thought":
			var ts := run.new_thoughts(2)
			for i in 2:
				var k: Array = Data.THOUGHTS[ts[i]]
				offer(i, 2, k[2], k[0], k[1] if run.thoughts.size() < 5 else k[1] + "\n(нет места: заменит последнюю)", func() -> void:
					if run.thoughts.size() >= 5:
						run.sell(4)
					run.thoughts.append(ts[i])
					shop_open())
		"items":
			for i in 2:
				if run.items.size() < 3:
					run.items.append(run.pick(Data.ITEMS.keys()))
			var names := run.items.map(func(x: String) -> String: return Data.ITEMS[x][0])
			offer(0, 1, "p_he", "Ящик", "Теперь с собой: " + ", ".join(names), shop_open)
		"oven":
			offer(0, 1, "p_bread", "Тандыр", "Выберите карту в огонь, потом карту, которая заберёт её силу и обвес", oven)
		_:
			offer(0, 1, Data.DOORS[b][2], Data.DOORS[b][0], run.take_bonus(b), shop_open)
	Kit.button(page, "ПРОПУСТИТЬ", Rect2(540, 640, 200, 46), shop_open, Color("28304c"))
	run.state = "shop"
	run.make_stock()


func offer(i: int, n: int, icon: String, title: String, about: String, f: Callable, c := {}) -> void:
	var w := 270.0
	var p := Kit.panel(page, Rect2(640 - (n * (w + 20) - 20) / 2 + i * (w + 20), 228, w, 390))
	if c:
		var v := CardView.new(c)
		v.live = false
		v.mouse_filter = MOUSE_FILTER_IGNORE
		v.position = Vector2(83, 28)
		p.add_child(v)
	else:
		Kit.pic(p, icon, Rect2(60, 20, 150, 150))
	Kit.label(p, title, Rect2(10, 184, w - 20, 40), 24, Kit.GOLD, true, true)
	Kit.label(p, about, Rect2(22, 226, w - 44, 92), 19, Kit.PALE, true)
	Kit.button(p, "БЕРУ", Rect2(55, 322, 160, 48), func() -> void:
		Snd.play("ok")
		f.call(), Color("14605c"), 22).name = "Take%d" % i


func oven() -> void:
	pick_card("ЧТО В ОГОНЬ?", func(a: Dictionary) -> void:
		pick_card("КОМУ СИЛУ?", func(b: Dictionary) -> void:
			b.b += Data.power(a)
			if a.g != "":
				b.g = a.g
			run.deck = run.deck.filter(func(c: Dictionary) -> bool: return not is_same(c, a))
			Snd.play("fire")
			shop_open(), "ОТМЕНА", a))


func shop_open() -> void:
	run.state = "shop"
	shop()


func shop() -> void:
	save_run()
	Snd.tune("shop")
	clear("bg1")
	bar()
	Kit.label(page, "ЗАКУП", Rect2(30, 70, 190, 60), 40, Kit.GOLD, false, true)
	Kit.plate(page, Rect2(222, 82, 208, 44))
	Kit.label(page, "Мысли\nщелчок: продать", Rect2(228, 83, 196, 42), 16, Kit.PALE, true)
	thought_row(page, Vector2(440, 70), true)
	Kit.plate(page, Rect2(818, 86, 90, 34))
	Kit.label(page, "С собой", Rect2(818, 87, 90, 32), 17, Kit.PALE, true)
	for i in 3:
		var q := Kit.socket(page, Rect2(916 + i * 72, 68, 68, 68), i < run.items.size())
		if i < run.items.size():
			var k: Array = Data.ITEMS[run.items[i]]
			Kit.pic(q, k[2], Rect2(4, 4, 56, 56))
			tip(q, func() -> String: return "%s\n%s" % [k[0], k[1]])
	for i in run.stock.size():
		var s: Dictionary = run.stock[i]
		var k: Array = {"thought": Data.THOUGHTS, "item": Data.ITEMS, "gear": Data.GEAR, "vinyl": Data.COMBOS}[s.k][s.id]
		var p := Kit.panel(page, Rect2(30 + i * 205, 156, 195, 330))
		Kit.label(p, {"thought": "МЫСЛЬ", "item": "РАСХОДНИК", "gear": "ОБВЕС НА КАРТУ", "vinyl": "ПЛАСТИНКА"}[s.k], Rect2(8, 17, 179, 22), 16, Kit.TEAL, true)
		Kit.pic(p, "p_vinyl" if s.k == "vinyl" else k[2], Rect2(44, 38, 106, 106))
		Kit.label(p, k[0], Rect2(18, 144, 159, 48), 20, Kit.GOLD, true, true)
		Kit.label(p, "%s\nФлоу +%d, бит +%s" % [k[5], k[3], num(k[4])] if s.k == "vinyl" else k[1], Rect2(17, 192, 161, 84), 17, Kit.PALE, true)
		var b := Kit.button(p, "%d МОНЕТ" % s.p, Rect2(27, 276, 141, 40), func() -> void:
			if s.k == "gear":
				pick_card("НА КАКУЮ КАРТУ: " + k[0].to_upper(), func(c: Dictionary) -> void: paid(s, c))
			else:
				paid(s, {}), Color("14605c"))
		b.disabled = not run.can_buy(s)
		b.name = "Buy%d" % i
	var reroll := 2 + run.rolls
	var acts := [["ВОЗДУХ +10", "air", "p_heart"], ["ПРИШИТЬ ЛАПКУ", "leg", "p_leg"], ["СЖЕЧЬ КАРТУ", "burn", "p_molotov"]]
	for i in 3:
		var a: Array = acts[i]
		var cost := run.service(a[1])
		var p := Kit.panel(page, Rect2(30 + i * 232, 504, 222, 104))
		Kit.pic(p, a[2], Rect2(16, 16, 70, 70))
		Kit.label(p, a[0], Rect2(86, 13, 122, 42), 17, Kit.PALE, true)
		var b := Kit.button(p, "%d МОНЕТ" % cost, Rect2(92, 54, 112, 36), serve.bind(a[1], cost), Color("14605c"), 17)
		b.disabled = run.money < cost or (a[1] == "air" and run.air >= run.max_air) or (a[1] == "leg" and run.legs >= 6) or (a[1] == "burn" and run.deck.size() <= 12)
	var rb := Kit.button(page, "ДРУГОЙ ТОВАР: %d" % reroll, Rect2(744, 512, 220, 80), func() -> void:
		run.money -= reroll
		run.rolls += 1
		run.make_stock()
		Snd.play("dice")
		shop(), Color("60408c"), 20)
	rb.disabled = run.money < reroll
	Kit.button(page, "ГЛУБЖЕ", Rect2(984, 512, 266, 80), func() -> void:
		run.next_floor()
		doors(), Color("8c1c38"), 34).name = "Deeper"


func paid(s: Dictionary, c: Dictionary) -> void:
	run.buy(s, c)
	Snd.play("coin")
	shop()


func serve(k: String, cost: int) -> void:
	if k == "burn":
		pick_card("КАКУЮ КАРТУ СЖЕЧЬ?", func(c: Dictionary) -> void:
			run.money -= cost
			run.served += 2
			run.deck = run.deck.filter(func(x: Dictionary) -> bool: return not is_same(x, c))
			Snd.play("fire")
			shop())
		return
	run.money -= cost
	if k == "air":
		run.air = mini(run.max_air, run.air + 10)
	else:
		run.legs += 1
	Snd.play("heal")
	shop()


func lost(cause := "") -> void:
	drop_run()
	var old: int = book.records.get(run.mode, 0)
	book.records[run.mode] = maxi(old, run.floor_no)
	keep()
	clear("bg4")
	if cause == "fear":
		# Музыки нет. Глаз во весь экран смотрит на игрока, муха маленькая перед ним.
		run.fear = 100
		run.air = run.max_air   # звук и вода уже ни при чём
		var shade := ColorRect.new()
		shade.color = Color(0.0, 0.0, 0.01, 0.78)
		shade.size = Vector2(1280, 720)
		shade.mouse_filter = MOUSE_FILTER_IGNORE
		page.add_child(shade)
		var it := Puppet.make(page, "abyss", Rect2(290, -90, 700, 700))
		it.modulate = Color(0.05, 0.0, 0.0)
		it.create_tween().tween_property(it, "modulate", Color(0.62, 0.5, 0.5), 3.5)
		it.pivot_offset = Vector2(350, 350)
		it.create_tween().tween_property(it, "scale", Vector2(1.12, 1.12), 40.0)
		var tiny := Puppet.make(page, fly_id(), Rect2(596, 330, 88, 88))
		tiny.modulate = Color(0.12, 0.05, 0.07)
		tiny.create_tween().tween_property(tiny, "position:y", 270.0, 30.0)
	else:
		Snd.tune("menu")
		Snd.play("lose", 0.8)
		var body := Puppet.make(page, fly_id(), Rect2(430, 150, 420, 420))
		body.modulate = Color(0.32, 0.5, 0.62, 0.55)
		body.pivot_offset = Vector2(210, 210)
		body.rotation = -0.5
		var w := body.create_tween().set_loops()
		w.tween_property(body, "rotation", 0.35, 5.0).set_trans(Tween.TRANS_SINE)
		w.tween_property(body, "rotation", -0.5, 5.0).set_trans(Tween.TRANS_SINE)
	for sc in get_children():
		if sc is Scare:
			var w := sc.create_tween()
			w.tween_property(sc, "modulate:a", 0.0, 1.4 if cause else 0.8)
			w.tween_callback(sc.queue_free)
			sc.mouse_filter = MOUSE_FILTER_IGNORE
	var low := 236.0 if cause == "fear" else 0.0   # глаз ничем не закрыт, надписи ниже
	Kit.plate(page, Rect2(300, 262 + low, 680, 92), 0.8)
	Kit.label(page, "МУХА НЕ ПРОСНУЛАСЬ" if cause == "fear" else "МУХА ПРОСНУЛАСЬ", Rect2(0, 150 + low, 1280, 110), 84, Kit.RED, true, true)
	Kit.label(page, "%s: глубина %d м%s" % [Data.MODES[run.mode][0], run.floor_no * 10, ". Новый рекорд!" if run.floor_no > old else ". Рекорд %d м" % (old * 10)], Rect2(300, 268 + low, 680, 42), 26, Kit.GOLD, true)
	Kit.label(page, "Убито врагов: %d. Лучший удар: %d" % [run.kills, run.best_hit], Rect2(0, 316 + low, 1280, 34), 20, Kit.PALE, true)
	if cause != "fear":
		thought_row(page, Vector2(464, 376))
	Kit.button(page, "ЕЩЁ РАЗ", Rect2(420, 616 if low else 490, 210, 64), begin.bind(run.mode), Color("8c1c38"), 28)
	Kit.button(page, "В МЕНЮ", Rect2(650, 616 if low else 490, 210, 64), menu, Color("28304c"), 28)
