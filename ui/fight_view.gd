class_name FightView
extends Control
## Экран боя: рука, пять линий, кнопка «Читай!» под бит и показ всего, что случилось.

const X0 := 242.0
const STEP := 160.0
var main: Control
var f: Fight
var foes: Array[FoeView] = []
var cards := {}
var chosen: Array = []
var aim := ""
var busy := false
var loot := {}
var hud := {}
var thoughts: Array = []
var go: Button
var ring := Control.new()
var breath := 0.0
var shake := 0.0
var speed := 1.0
var info: Control
var side: Control
var slot_box := Control.new()
var face: Puppet


func _ready() -> void:
	size = Vector2(1280, 720)
	mouse_filter = MOUSE_FILTER_IGNORE
	f = Fight.new(main.run)
	slot_box.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(slot_box)
	for i in 5:
		var z := Control.new()
		z.position = Vector2(X0 + i * STEP, 84)
		z.size = Vector2(STEP - 6, 366)
		z.light_mask = Kit.LIT
		slot_box.add_child(z)
		z.draw.connect(_draw_lane.bind(z, i))
		z.gui_input.connect(func(e: InputEvent) -> void:
			if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
				lane_tap(i))
		var v := FoeView.new()
		v.size = Vector2(STEP - 6, 200)
		v.mouse_filter = MOUSE_FILTER_PASS
		v.off = 0.5 * (i % 2)
		z.add_child(v)
		foes.append(v)
		main.tip(z, func() -> String: return v.hint())
	_side()
	info = Control.new()
	info.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(info)
	hud.strip = Kit.plate(info, Rect2(X0 - 4, 454, 802, 42))
	for k: Array in [["combo", Rect2(X0 + 12, 455, 290, 40), 25, Kit.GOLD], ["flow", Rect2(X0 + 300, 455, 110, 40), 26, Color("8cc4ff")], ["beat", Rect2(X0 + 410, 455, 140, 40), 26, Kit.RED], ["note", Rect2(X0 + 560, 455, 226, 40), 19, Kit.PALE]]:
		hud[k[0]] = Kit.label(info, "", k[1], k[2], k[3], false, k[0] != "note")
		hud[k[0]].vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hud.note.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	thoughts = main.thought_row(self, Vector2(X0, 6))
	refresh()


func _draw_lane(z: Control, i: int) -> void:
	var well := Rect2(20, 208, 114, 156)
	# Пятно света под врагом и колодец для карты.
	z.draw_set_transform(Vector2(77, 178), 0, Vector2(1, 0.3))
	z.draw_texture_rect(main.dot, Rect2(-92, -92, 184, 184), false, Color(Kit.TEAL, 0.10))
	z.draw_set_transform(Vector2.ZERO)
	var hot: bool = aim in ["he", "molotov"] or (chosen.size() > 0 and f.slots[i] == null)
	if hot:
		for k in 3:
			z.draw_style_box(Kit.box(Color(Kit.TEAL, 0.16), Color.TRANSPARENT, 0, 10), well.grow(3 + k * 3))
	z.draw_texture_rect(Kit.art("slot"), well, false, Color.WHITE if hot else Color(0.8, 0.8, 0.85))
	if f.web == i:
		for k in 8:
			var a := k * PI / 8 + 0.1
			z.draw_line(Vector2(77, 286) + Vector2.from_angle(a) * 74, Vector2(77, 286) - Vector2.from_angle(a) * 74, Color(1, 1, 1, 0.75), 1.6, true)
		for k in 5:
			z.draw_arc(Vector2(77, 286), 13 + k * 13, 0, TAU, 17, Color(1, 1, 1, 0.65), 1.6, true)


func _side() -> void:
	side = Control.new()
	side.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(side)
	Kit.panel(side, Rect2(6, 6, 222, 708))
	hud.depth = Kit.label(side, "%d М" % (f.run.floor_no * 10), Rect2(28, 18, 100, 40), 28, Kit.TEAL, false, true)
	hud.money = Kit.label(side, "", Rect2(156, 20, 56, 36), 22, Kit.GOLD, false, true)
	Kit.pic(side, "p_coin", Rect2(122, 18, 34, 34))
	face = Puppet.make(side, "fly", Rect2(31, 50, 172, 166))
	var gauge := Control.new()
	gauge.position = Vector2(17, 220)
	gauge.size = Vector2(202, 122)
	gauge.light_mask = Kit.LIT
	side.add_child(gauge)
	gauge.draw.connect(_draw_gauge.bind(gauge))
	main.tip(gauge, func() -> String: return "Воздух кончится: муха проснётся.\nСтрах от 30 закрывает карты, от 60 враги звереют и бьют на четверть сильнее, на 100 глубина хватает муху: минус лапка и много воздуха.")
	hud.gauge = gauge
	hud.leg = Kit.button(side, "", Rect2(24, 352, 186, 42), func() -> void:
		if not busy and f.over == "":
			tear(), Color("8c1420"), 17)
	main.tip(hud.leg, func() -> String: return "Бит ×2 в этом ходу. Рука меньше на карту, пока лапка не отрастёт.")
	for i in 4:
		var b := Kit.button(side, "", Rect2(24, 404 + i * 43, 186, 38), voice.bind(i), Color("3c2860"), 18)
		hud["v%d" % i] = b
		main.tip(b, func() -> String: return "%s (сила %d): %s\nНужно 2к6 + сила не меньше %d. Провал: страх +8. Один раз за бой." % [Data.VOICES[i][0], f.run.voices[i], Data.VOICES[i][1], f.difficulty()])
	hud.rest = Kit.label(side, "", Rect2(28, 578, 180, 74), 16, Kit.PALE)
	Kit.button(side, "КОМБО", Rect2(20, 656, 95, 36), main.show_combos, Color("28304c"), 16)
	Kit.button(side, "МЕНЮ", Rect2(119, 656, 95, 36), func() -> void:
		if not busy:
			main.menu(), Color("28304c"), 16)
	Kit.panel(side, Rect2(1052, 6, 222, 708))
	Kit.label(side, "С СОБОЙ", Rect2(1074, 20, 176, 24), 17, Kit.GOLD, false, true)
	for i in 3:
		var p := Kit.socket(side, Rect2(1070 + i * 62, 46, 60, 60), true)
		hud["i%d" % i] = p
		p.gui_input.connect(func(e: InputEvent) -> void:
			if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
				item(i))
		main.tip(p, func() -> String: return "%s\n%s" % [Data.ITEMS[f.run.items[i]][0], Data.ITEMS[f.run.items[i]][1]] if i < f.run.items.size() else "")
	hud.rule = Kit.label(side, "", Rect2(1077, 112, 178, 92), 16, Kit.PALE)
	_table()
	hud.log = Kit.label(side, "", Rect2(1074, 399, 180, 24), 16, Kit.GOLD)
	hud.toss = Kit.button(side, "", Rect2(1072, 424, 182, 50), toss, Color("28405c"), 19)
	main.tip(hud.toss, func() -> String: return "Выберите карты в руке и сбросьте их: придут новые.")
	ring.position = Vector2(1163, 592)
	ring.mouse_filter = MOUSE_FILTER_IGNORE
	ring.light_mask = Kit.LIT
	side.add_child(ring)
	ring.draw.connect(_draw_ring)
	go = Kit.button(side, "ЧИТАЙ!", Rect2(1093, 552, 140, 80), play, Color("a01c3c"), 32)
	main.tip(go, func() -> String: return "Пробел. Нажмите, когда кольцо сомкнётся: урон +20%, страх −2. Без карт это пропуск хода.")


## Памятка комбинаций: сыгранная сейчас светится.
func _table() -> void:
	var y := 208
	for id: String in Data.COMBOS:
		var k: Array = Data.COMBOS[id]
		var lv: int = f.run.levels[id]
		var a := Kit.label(side, k[0].replace("Золотая", "Золот."), Rect2(1077, y, 122, 20), 16)
		var b := Kit.label(side, "%d×%s" % [k[1] + k[3] * lv, main.num(k[2] + k[4] * lv)], Rect2(1194, y, 62, 20), 16)
		b.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		hud["c_" + id] = [a, b]
		main.tip(a, func() -> String: return "%s: %s\nФлоу +%d, бит ×%s" % [k[0], k[5], k[1] + k[3] * lv, main.num(k[2] + k[4] * lv)])
		y += 19


func _draw_gauge(g: Control) -> void:
	var glass := g
	var r := f.run
	for k: Array in [[0, "ВОЗДУХ", float(r.air) / r.max_air, Color("52c8e0"), "%d/%d" % [maxi(0, r.air), r.max_air]], [52, "СТРАХ", r.fear / 100.0, Color("d078ff").lerp(Kit.RED, r.fear / 100.0), "%d" % r.fear]]:
		var y: int = k[0]
		g.draw_string(Kit.big, Vector2(12, y + 16), k[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Kit.PALE)
		g.draw_string(Kit.big, Vector2(0, y + 16), k[4], HORIZONTAL_ALIGNMENT_RIGHT, 189, 19, k[3])
		g.draw_rect(Rect2(6, y + 23, 188, 20), Color(0.02, 0.02, 0.06, 0.95))
		var w: float = 176 * clampf(k[2], 0, 1)
		var c: Color = k[3]
		for i in 6:
			g.draw_rect(Rect2(12, y + 24 + i * 3, w, 3), c.lightened(0.4 - i * 0.18) if i < 2 else c.darkened((i - 2) * 0.17))
		# Поверхность жидкости и пузырьки.
		g.draw_rect(Rect2(10 + w, y + 24, 3, 18), c.lightened(0.6))
		for i in 5:
			var u := fposmod(main.time * (0.1 + i * 0.03) + i * 0.37, 1.0)
			if u < clampf(k[2], 0, 1):
				g.draw_circle(Vector2(12 + 176 * u, y + 33 + sin(main.time * 3 + i * 2) * 5), 1.6, Color(1, 1, 1, 0.5))
	for t: int in [30, 60]:
		g.draw_rect(Rect2(12 + t * 1.76, 76, 2, 19), Color(1, 1, 1, 0.55))
	for y: int in [0, 52]:
		glass.draw_texture_rect(Kit.art("tube"), Rect2(0, y + 17, 200, 33), false)
	for i in 6:
		g.draw_texture_rect(Kit.art("p_leg"), Rect2(i * 33, 101, 30, 27), false, Color.WHITE if i < r.legs else Color(0, 0, 0, 0.55))


func _draw_ring() -> void:
	var p := Snd.phase()
	var near := p < 0.2 or p > 0.8
	ring.draw_texture_rect(Kit.art("dial"), Rect2(-98, -98, 196, 196), false, Color(1.25, 1.2, 1.1) if near else Color(0.85, 0.85, 0.9))
	var c := Kit.TEAL if near else Color("d8e8f0")
	var q := 82 + (1.0 - p) * 26
	for i in 3:
		ring.draw_arc(Vector2.ZERO, q, 0, TAU, 72, Color(c, (0.12 + p * 0.25) / (i + 1)), 14.0 - i * 5, true)
	ring.draw_arc(Vector2.ZERO, q, 0, TAU, 72, Color(c.lightened(0.4), 0.3 + p * 0.7), 3.0, true)


func _process(d: float) -> void:
	ring.queue_redraw()
	hud.gauge.queue_redraw()
	face.self_modulate = Color.WHITE.lerp(Color(0.5, 0.68, 1.0), main.choke)
	hud.gauge.position = Vector2(17, 220) + (Vector2(randf_range(-1, 1), randf_range(-1, 1)) * (f.run.fear - 60) / 28.0 if f.run.fear > 60 else Vector2.ZERO)
	shake = maxf(0, shake - d * 40)
	position = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * shake
	if f.run.mode == "breath" and not busy and f.over == "" and main.front.get_child_count() == 0:
		breath += d
		if breath > 2.5:
			breath = 0
			f.run.air -= 1
			Snd.play("tick", 0.6, -10)
			if f.run.air <= 0:
				f.over = "lose"
				ended()


func _unhandled_key_input(e: InputEvent) -> void:
	if e.pressed and not e.echo and main.front.get_child_count() == 0:
		if e.keycode == KEY_SPACE or e.keycode == KEY_ENTER:
			play()
		elif e.keycode >= KEY_1 and e.keycode <= KEY_9 and e.keycode - KEY_1 < f.hand.size():
			tap(cards[key(f.hand[e.keycode - KEY_1])])


# --- карты

## Словари сравниваются по содержимому, а в колоде бывают одинаковые карты, поэтому у каждой свой номер.
func key(c: Dictionary) -> int:
	if not c.has("n"):
		c.n = randi()
	return c.n


func refresh() -> void:
	var keepers := {}
	var n := f.hand.size()
	for i in n:
		var c: Dictionary = f.hand[i]
		var v := view(c)
		keepers[key(c)] = true
		var gap := minf(100, 790.0 / maxi(n, 1))
		var u := (i - (n - 1) / 2.0)
		v.home = Vector2(640 + u * gap - 52, 548 + u * u * 1.4)
		v.tilt = u * 0.018
		v.chosen = chosen.has(v)
		v.z_index = 0
		move_child(v, -1)  # щелчок достаётся верхней карте, поэтому порядок узлов как на экране
	var c := f.count()
	var any: bool = c.hits.size() > 0
	for i in 5:
		var s: Variant = f.slots[i]
		if s != null:
			var v := view(s)
			keepers[key(s)] = true
			v.home = Vector2(X0 + i * STEP + 25, 298)
			v.tilt = 0
			v.chosen = false
			v.glow = Color(Kit.GOLD, 0.85) if c.score.has(i) else Color.TRANSPARENT
		var w := foes[i]
		if not is_same(w.foe, f.foes[i]):
			w.foe = f.foes[i]
			w.night = Puppet.Night.new()
			w.pop = 0.3
			if w.foe != null:
				w.shown_hp = w.foe.hp
		w.threat = 0 if f.stunned else f.threat(i)
		w.blocked = 0 if w.foe != null and w.foe.trait == "snipe" and not (s != null and s.g == "armor") else f.cover(i)
	for k: int in cards.keys():
		if not keepers.has(k):
			var v: CardView = cards[k]
			cards.erase(k)
			chosen.erase(v)
			v.live = false
			var t := v.create_tween().set_parallel()
			t.tween_property(v, "position", v.position + Vector2(randf_range(-40, 40), 260), 0.35).set_ease(Tween.EASE_IN)
			t.tween_property(v, "modulate:a", 0.0, 0.35)
			t.chain().tween_callback(v.queue_free)
	hud.strip.visible = true
	hud.combo.text = Data.COMBOS[c.id][0] if any else "Выложите карты"
	hud.flow.text = "+%d" % c.flow if any else ""
	hud.beat.text = "× %s" % main.num(c.beat) if any else ""
	for id: String in Data.COMBOS:
		for l: Label in hud["c_" + id]:
			l.modulate = Color(1.0, 0.8, 0.35) if any and c.id == id else Color(0.9, 0.93, 0.96)
	var total := 0
	for h: int in c.hits.values():
		total += h
	hud.note.text = "Всего урона: %d" % total if any else ""
	hud.money.text = str(f.run.money)
	face.id = main.fly_id()
	if f.run.legs > 1:
		Puppet.sheet("tear%d" % (f.run.legs - 1))
	hud.leg.text = "ОТОРВАТЬ ЛАПКУ"
	hud.leg.disabled = f.torn or f.run.legs <= 1
	for i in 4:
		hud["v%d" % i].text = "%s  %d%%" % [Data.VOICES[i][0], f.chance(i)]
		hud["v%d" % i].disabled = f.voiced[i]
	hud.toss.text = "СБРОС: %d" % f.discards
	hud.toss.disabled = f.discards <= 0 or chosen.is_empty()
	hud.rest.text = "Ход %d\nКолода %d, сброс %d\nЕщё врагов: %d" % [f.turn, f.pile.size(), f.used.size(), f.reserve.size()]
	hud.rule.text = "%s\n%s%s" % [f.boss[0].to_upper(), f.boss[3], "\nСейчас: " + Data.SUITS[f.ban][0] if f.ban >= 0 else ""] if f.boss else "Число над врагом: его атака. Голубое: карта удержит."
	hud.rule.add_theme_font_size_override("font_size", Kit.fit(Kit.text, hud.rule.text, Vector2(178, 92), 16))
	for i in 3:
		for ch: Node in hud["i%d" % i].get_children().slice(1):
			ch.queue_free()
		if i < f.run.items.size():
			Kit.pic(hud["i%d" % i], Data.ITEMS[f.run.items[i]][2], Rect2(7, 7, 46, 46))
	for z in slot_box.get_children():
		z.queue_redraw()


func view(c: Dictionary) -> CardView:
	var k := key(c)
	if cards.has(k):
		cards[k].queue_redraw()
		return cards[k]
	var v := CardView.new(c)
	cards[k] = v
	v.position = Vector2(1300, 600)
	v.tapped.connect(tap)
	v.dropped.connect(drop)
	add_child(v)
	main.tip(v, v.hint)
	Snd.play("card", randf_range(0.9, 1.15), -10)
	return v


func tap(v: CardView) -> void:
	if busy or f.over:
		return
	var lane := f.slots.find_custom(func(s: Variant) -> bool: return s != null and is_same(s, v.card))
	if aim != "" and lane >= 0:
		lane_tap(lane)
		return
	if lane >= 0:
		f.take(lane)
		sort_hand()
		v.glow = Color.TRANSPARENT
	elif chosen.has(v):
		chosen.erase(v)
	else:
		chosen.append(v)
	Snd.play("card", 1.2, -6)
	refresh()


func sort_hand() -> void:
	f.hand.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.r > b.r if a.r != b.r else a.s < b.s)


func drop(v: CardView, at: Vector2) -> void:
	if busy or f.over:
		return
	var p := at - global_position
	var i := int(floor((p.x - X0) / STEP))
	var from := f.slots.find_custom(func(s: Variant) -> bool: return s != null and is_same(s, v.card))
	if from >= 0:
		f.take(from)
		v.glow = Color.TRANSPARENT
	if i >= 0 and i < 5 and p.y < 470:
		put(v, i)
	sort_hand()
	refresh()


func put(v: CardView, i: int) -> bool:
	if f.slots[i] != null:
		var old := view(f.slots[i])
		old.glow = Color.TRANSPARENT
	if not f.place(v.card, i):
		Snd.play("bad", 1.0, -6)
		return false
	chosen.erase(v)
	Snd.play("card")
	return true


## Щелчок по линии: выбранные карты ложатся сюда и дальше по свободным линиям.
func lane_tap(i: int) -> void:
	if busy or f.over:
		return
	if aim != "":
		var id := aim
		aim = ""
		await spend(id, i)
		return
	if chosen.is_empty():
		return
	var order := [i]
	for d: int in [1, -1, 2, -2, 3, -3, 4, -4]:
		if i + d >= 0 and i + d < 5 and f.slots[i + d] == null:
			order.append(i + d)
	order = order.filter(func(k: int) -> bool: return k != f.web)
	for v: CardView in chosen.duplicate():
		if order.is_empty():
			break
		put(v, order.pop_front())
	refresh()


func toss() -> void:
	if busy or chosen.is_empty():
		return
	var list := chosen.map(func(v: CardView) -> Dictionary: return v.card)
	chosen.clear()
	if f.toss(list):
		Snd.play("smoke", 1.6, -8)
	refresh()


func item(i: int) -> void:
	if busy or f.over or i >= f.run.items.size():
		return
	var id: String = f.run.items[i]
	if id in ["he", "molotov"]:
		aim = "" if aim == id else id
		say("Выберите линию" if aim else "")
		refresh()
		return
	await spend(id)


func spend(id: String, lane := -1) -> void:
	busy = true
	say("")
	f.use(id, lane)
	main.flare(spot(lane) if lane >= 0 else Vector2(640, 300), {"he": Color("ff9030"), "molotov": Color("ff6020"), "flash": Color.WHITE, "smoke": Color("90a0b0")}.get(id, Kit.TEAL), 6.0 if id in ["he", "flash"] else 3.0)
	Snd.play({"he": "boom", "molotov": "fire", "flash": "flash", "smoke": "smoke", "wash": "dice"}.get(id, "heal"))
	if lane >= 0:
		shake = 12
	else:
		float_text(Data.ITEMS[id][0], Vector2(640, 380), Kit.TEAL, 40)
	await show_events()
	busy = false
	refresh()
	if f.over:
		ended()


func tear() -> void:
	if not f.tear():
		return
	busy = true
	await main.scene(func(s: Scare) -> void: await s.tear(f.run.legs))
	float_text("БИТ ×2", Vector2(640, 400), Kit.RED, 54)
	busy = false
	refresh()


func voice(i: int) -> void:
	if busy or f.over or f.voiced[i]:
		return
	busy = true
	var need := f.difficulty()
	var r := f.voice(i)
	Snd.play("dice")
	var p := Kit.panel(self, Rect2(430, 190, 420, 226), Color(0.35, 0.15, 0.7, 0.22))
	p.z_index = 30
	Kit.label(p, Data.VOICES[i][0].to_upper(), Rect2(20, 22, 380, 40), 28, Color("c8b0ff"), true, true)
	var a := Kit.label(p, "", Rect2(20, 62, 380, 74), 58, Kit.PALE, true, true)
	for k in 9:
		a.text = "%d   %d" % [randi_range(1, 6), randi_range(1, 6)]
		await wait(0.05)
	a.text = "%d   %d" % [r[0], r[1]]
	Kit.label(p, "%d + %d + %d против %d" % [r[0], r[1], f.run.voices[i], need], Rect2(20, 136, 380, 28), 19, Kit.PALE, true)
	Kit.label(p, "ПОЛУЧИЛОСЬ" if r[2] else "ПРОВАЛ, СТРАХ +8", Rect2(20, 164, 380, 40), 25, Kit.TEAL if r[2] else Kit.RED, true, true)
	Snd.play("ok" if r[2] else "bad")
	await wait(0.95)
	p.queue_free()
	busy = false
	refresh()


# --- розыгрыш

func wait(s: float) -> void:
	await get_tree().create_timer(s * speed).timeout


func say(s: String) -> void:
	hud.log.text = s


func play() -> void:
	if busy or f.over:
		return
	busy = true
	aim = ""
	chosen.clear()
	face.act("attack")
	var hit_beat := Snd.on_beat()
	var c := f.count(hit_beat)
	if hit_beat and c.hits:
		Snd.play("beat")
		float_text("В БИТ!", Vector2(1163, 500), Kit.TEAL, 34)
	# Счёт: карты комбинации поднимаются по одной, мысли добавляют бит.
	var pitch := 0.9
	for i: int in c.score:
		var v := view(f.slots[i])
		var t := v.create_tween()
		t.tween_property(v, "scale", Vector2(1.18, 1.18), 0.06)
		t.tween_property(v, "scale", Vector2.ONE, 0.14)
		float_text("+%d" % Data.power(f.slots[i]), v.position + Vector2(52, -8), Color("7ab8ff"), 26)
		Snd.play("tick", pitch)
		pitch += 0.1
		await wait(0.1)
	for s: Array in c.steps:
		if s[0] < thoughts.size():
			var p: Control = thoughts[s[0]]
			p.pivot_offset = p.size / 2
			var t := p.create_tween()
			t.tween_property(p, "scale", Vector2(1.3, 1.3), 0.07)
			t.tween_property(p, "scale", Vector2.ONE, 0.16)
		hud.beat.text = "× %s" % main.num(s[1])
		Snd.play("tick", pitch, 2)
		pitch += 0.12
		await wait(0.14)
	hud.beat.text = "× %s" % main.num(c.beat)
	var before: Dictionary = {}
	for i in 5:
		if f.slots[i] != null:
			before[i] = view(f.slots[i])
	f.play(hit_beat)
	await show_events(before)
	busy = false
	refresh()
	if f.over:
		ended()


func spot(lane: int) -> Vector2:
	return Vector2(X0 + lane * STEP + 77, 190)


func show_events(from := {}) -> void:
	for e: Dictionary in f.events.duplicate():
		var lane: int = e.get("lane", 2)
		match e.t:
			"head": float_text("ХЕДШОТ!", spot(lane) + Vector2(0, -60), Kit.GOLD, 30)
			"hit":
				if from.has(lane):
					var v: CardView = from[lane]
					var g: String = v.card.g
					Snd.play("awp" if g == "awp" else "shot" if g in ["ak", "deagle"] else "hit", randf_range(0.9, 1.1), -5)
					var hot := Color("7fd8ff") if g == "awp" else Color("ffc060")
					trace(v.position + Vector2(52, 0), spot(lane), hot)
					main.flare(v.position + Vector2(52, 0), hot, 2.6 if g else 1.6)
					var t := v.create_tween()
					t.tween_property(v, "position:y", v.position.y - 34, 0.05)
				else:
					Snd.play("hit")
				foes[lane].flash = 1
				foes[lane].act("hurt")
				foes[lane].push = Vector2(0, -16)
				shake = minf(16, 3 + e.v / f.run.foe_hp() * 3)
				float_text(str(e.v), spot(lane), Color("fff0a0"), int(clampf(26 + e.v / f.run.foe_hp() * 8, 26, 58)))
				await wait(0.17)
			"kill", "defuse", "boom":
				burst(spot(lane), Color("d83848") if e.t == "kill" else Kit.GOLD)
				main.flare(spot(lane), {"kill": Color("ff4050"), "defuse": Kit.TEAL, "boom": Color("ff9030")}[e.t], 5.0 if e.t == "boom" else 2.4)
				if e.t == "kill" and foes[lane].foe != null:
					fall(foes[lane], lane)
				Snd.play({"kill": "kill", "defuse": "ok", "boom": "boom"}[e.t])
				if e.t == "defuse":
					float_text("ОБЕЗВРЕЖЕНА +2", spot(lane), Kit.TEAL, 26)
				foes[lane].foe = null
				await wait(0.12)
			"rob":
				float_text("+1", spot(lane) + Vector2(0, 60), Kit.GOLD, 28)
				Snd.play("coin")
				await wait(0.08)
			"attack":
				foes[lane].act("attack")
				await wait(0.24)
				foes[lane].push = Vector2(0, 40)
				Snd.play("hurt" if e.block < e.v else "hit", 1.0, -3)
				float_text("%d" % (e.v - e.block) if e.block < e.v else "УДЕРЖАЛ", spot(lane) + Vector2(0, 130), Kit.RED if e.block < e.v else Color("8ac0c8"), 34 if e.block < e.v else 22)
				await wait(0.18)
			"hurt":
				shake = 6 + e.v
				face.act("hurt")
				face.modulate = Color(2.5, 0.6, 0.6)
				face.create_tween().tween_property(face, "modulate", Color.WHITE, 0.4)
			"panic":
				await main.scene(func(s: Scare) -> void: await s.grab(e.dead))
				if e.dead:
					return
				shake = 30
				face.id = main.fly_id()
				float_text("ГЛУБИНА ЗАБРАЛА ЛАПКУ" if e.leg else "ГЛУБИНА ОТПУСТИЛА", Vector2(640, 330), Kit.RED, 50)
				await wait(0.7)
			"second":
				float_text("ВТОРАЯ ЖИЗНЬ", Vector2(640, 330), Kit.TEAL, 56)
				Snd.play("heal")
				await wait(0.7)
			"eat": float_text("СОМ СЪЕЛ КАРТУ", spot(2) + Vector2(0, 150), Kit.RED, 30)
			"steal": float_text("МИНУС ДВЕ КАРТЫ", Vector2(640, 520), Kit.RED, 30)
			"shuffle": float_text("КОЛОДА ПО КРУГУ, СТРАХ +6", Vector2(640, 520), Color("c890ff"), 26)
			"move", "come":
				Snd.play("buzz", randf_range(0.8, 1.2), -14)
	if f.over == "win":
		for w in foes:
			w.foe = null


func ended() -> void:
	busy = true
	if f.over == "win":
		Snd.play("win")
		float_text("ЧИСТО", Vector2(640, 330), Kit.GOLD, 90)
		await wait(1.0)
		main.won(f.loot())
	else:
		if f.cause == "":
			await wait(0.5)
			await main.scene(func(s: Scare) -> void: await s.drown())
		main.lost(f.cause)


func float_text(s: String, at: Vector2, c: Color, n := 28) -> void:
	var l := Kit.label(self, s, Rect2(at - Vector2(400, 40), Vector2(800, 80)), n, c, true, true)
	l.add_theme_constant_override("outline_size", 9)
	l.z_index = 25
	l.pivot_offset = Vector2(400, 40)
	l.scale = Vector2(0.4, 0.4)
	var t := l.create_tween()
	t.tween_property(l, "scale", Vector2.ONE, 0.13).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_property(l, "position:y", l.position.y - 46, 0.65)
	t.parallel().tween_property(l, "modulate:a", 0.0, 0.65).set_ease(Tween.EASE_IN)
	t.tween_callback(l.queue_free)


func trace(a: Vector2, b: Vector2, c := Color("ffc060")) -> void:
	var l := Line2D.new()
	l.points = PackedVector2Array([a, b])
	l.width = 9
	l.default_color = c.lightened(0.45)
	l.begin_cap_mode = Line2D.LINE_CAP_ROUND
	var core := l.duplicate() as Line2D
	core.width = 26
	core.default_color = Color(c, 0.35)
	l.add_child(core)
	core.create_tween().tween_property(core, "width", 0.0, 0.25)
	l.z_index = 15
	add_child(l)
	var t := l.create_tween().set_parallel()
	t.tween_property(l, "width", 0.0, 0.2)
	t.chain().tween_callback(l.queue_free)


## Убитый враг отлетает и тонет.
func fall(w: FoeView, lane: int) -> void:
	var g := Puppet.make(self, w.foe.id, Rect2(X0 + lane * STEP + 3, 106, 150, 150))
	g.act("hurt")
	g.night.u = 1.0 if w.night.u > 0.5 else 0.0
	g.set_process(false)
	g.pivot_offset = Vector2(75, 110)
	g.z_index = 3
	g.modulate = Color(2.2, 1.2, 1.2)
	var t := g.create_tween().set_parallel()
	t.tween_property(g, "position", g.position + Vector2(randf_range(-70, 70), 60), 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	t.tween_property(g, "rotation", randf_range(-1.6, 1.6), 0.55)
	t.tween_property(g, "scale", Vector2(0.4, 0.4), 0.55)
	t.tween_property(g, "modulate", Color(0.2, 0.4, 0.6, 0), 0.55)
	t.chain().tween_callback(g.queue_free)


func burst(at: Vector2, c: Color) -> void:
	var p := CPUParticles2D.new()
	p.position = at
	p.amount = 26
	p.one_shot = true
	p.explosiveness = 0.95
	p.lifetime = 0.8
	p.spread = 180
	p.initial_velocity_min = 90
	p.initial_velocity_max = 330
	p.gravity = Vector2(0, 420)
	p.scale_amount_min = 0.1
	p.scale_amount_max = 0.5
	p.color = c
	p.texture = main.dot
	p.z_index = 14
	add_child(p)
	p.emitting = true
	get_tree().create_timer(1.2).timeout.connect(p.queue_free)
