extends SceneTree
## Проходит экраны настоящими щелчками и снимает кадры: godot --path . -s tests/play.gd -- папка режим этажей
var m: Control
var out := ""
var bad := 0
var shots := {}
var tunes := []


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	out = a[0]
	seed(int(a[3]) if a.size() > 3 else 4)
	m = load("res://ui/main.tscn").instantiate()
	m.path = "user://test_%s_" % a[1]
	for n: String in ["book.save", "run.save"]:
		if FileAccess.file_exists(m.path + n):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(m.path + n))
	root.add_child(m)
	current_scene = m
	Engine.time_scale = 2.0
	await wait(1.0)
	await shot("menu")
	await press("НЫРНУТЬ")
	await wait(0.5)
	await shot("modes")
	var all := buttons("НЫРНУТЬ")
	await click(all[Data.MODES.keys().find(a[1])])
	await wait(0.6)
	await shot("rules")
	await press("ПОНЯТНО")
	var n := 0
	while m.run and n < 400 and m.run.floor_no <= int(a[2]):
		n += 1
		var v: Array = m.page.get_children().filter(func(c: Node) -> bool: return c is FightView and not c.is_queued_for_deletion())
		if v and v[0].f.over == "":
			await fight(v[0])
		elif v:
			pass   # идёт сцена конца боя
		elif buttons("ЕЩЁ РАЗ"):
			await shot("lost")
			break
		elif buttons("БЕРУ"):
			await shot("prize_" + m.run.door.bonus + ("_boss" if m.run.door.boss >= 0 else ""))
			await click(buttons("БЕРУ")[0])
			await wait(0.4)
			for k in 2:
				var g: Array = m.front.find_children("*", "CardView", true, false)
				if g:
					await shot("oven")
					await click(g[k])
					await wait(0.3)
		elif buttons("ГЛУБЖЕ"):
			await shot("shop")
			var b: Array = m.page.find_children("Buy*", "Button", true, false).filter(func(x: Button) -> bool: return not x.disabled)
			if b:
				var had: int = m.run.money
				await click(b[0])
				await wait(0.4)
				var g: Array = m.front.find_children("*", "CardView", true, false)
				if g:
					await click(g[3])
					await wait(0.4)
				check("покупка списала монеты", m.run.money < had)
			if m.run.thoughts and m.run.floor_no % 3 == 0:
				var had: int = m.run.thoughts.size()
				await click(m.page.get_children().filter(func(x: Node) -> bool: return x is Panel and x.position.is_equal_approx(Vector2(440, 70)))[0])
				await wait(0.3)
				check("продажа мысли", m.run.thoughts.size() == had - 1)
			await press("ГЛУБЖЕ")
		elif buttons("НЫРНУТЬ"):
			await shot("boss_door" if m.run.is_boss() else "doors")
			await click(buttons("НЫРНУТЬ")[0])
		await wait(0.9)
	# Продолжение из меню возвращает тот же этаж.
	if m.run and FileAccess.file_exists(m.path + "run.save"):
		var at: int = m.run.floor_no
		m.menu()
		await wait(0.4)
		await press("ПРОДОЛЖИТЬ")
		await wait(0.4)
		check("сохранение вернуло этаж", m.run.floor_no == at)
	print("[%s] этаж %d, кадров %d, провалено проверок: %d" % [a[1], m.run.floor_no if m.run else 0, shots.size(), bad])
	print("музыка боёв: ", tunes)
	if m.run:
		print("кадров в секунду: ", Engine.get_frames_per_second())
	quit()


func fight(v: FightView) -> void:
	if tunes:
		check("в новом бою новая музыка", tunes[-1] != Snd.me.now)
	tunes.append(Snd.me.now)
	await wait(0.5)
	await shot("boss_%s" % v.f.boss[1] if v.f.boss else "fight")
	var bot: Variant = load("res://tests/sim.gd")
	while is_instance_valid(v) and v.f.over == "":
		if v.busy:
			await process_frame
			continue
		if v.f.turn == 1 and not v.f.voiced[0]:
			await click(v.hud.v0)
			await wait(0.35)
			await shot("voice")
			while v.busy:
				await process_frame
		if v.f.turn == 1 and not shots.has("tear") and v.f.hand.size() > 4:
			var cv: CardView = v.view(v.f.hand[0])
			await drag(cv, v.slot_box.get_child(2))
			check("перетаскивание", v.f.slots[2] != null or v.f.web == 2)
			await click(v.hud.leg)
			check("лапка", v.f.torn)
			await wait(1.0)
			await shot("tear")
			while v.busy:
				await process_frame
			check("муха без лапки", v.face.id == m.fly_id())
		if v.f.run.items and v.f.turn > 1:
			await click(v.hud.i0)
			await wait(0.2)
			if v.aim != "":
				await click(v.slot_box.get_child(2), Vector2(77, 250))
			while is_instance_valid(v) and v.busy and v.f.over == "":
				await process_frame
			if not is_instance_valid(v) or v.f.over:
				break
		var by := {}
		for c: Dictionary in v.f.hand:
			by.get_or_add(c.r, []).append(c)
		var g: Array = by.values()
		g.sort_custom(func(a: Array, b: Array) -> bool: return a.size() * 20 + a[0].r > b.size() * 20 + b[0].r)
		var want := []
		for x: Array in g:
			want.append_array(x)
		if g and g[0].size() == 1 and v.f.discards > 0:
			for c: Dictionary in want.slice(-3):
				await click(v.view(c), Vector2(20, 60))
			await click(v.hud.toss)
			await wait(0.3)
			continue
		var lanes := range(5).filter(func(i: int) -> bool: return i != v.f.web)
		lanes.sort_custom(func(a: int, b: int) -> bool: return (v.f.foes[a] != null) and (v.f.foes[b] == null))
		var k := 0
		lanes = lanes.filter(func(i: int) -> bool: return v.f.slots[i] == null)
		for c: Dictionary in want.slice(0, mini(5, lanes.size())):
			await click(v.view(c), Vector2(20, 60))
			var had := v.f.hand.size()
			await click(v.slot_box.get_child(lanes[k]), Vector2(77, 205))
			if v.f.hand.size() != had - 1:
				bad += 1
				print("FAIL карта не легла: линия ", lanes[k], " паутина ", v.f.web, " рука ", had, " карта ", c, " линии ", v.f.slots)
			k += 1
		await wait(0.3)
		await shot("ready")
		await click(v.go)
		await wait(0.55)
		await shot("strike")
		while is_instance_valid(v) and v.busy and v.f.over == "":
			await process_frame
	await wait(1.6)


func check(s: String, ok: bool) -> void:
	if not ok:
		bad += 1
		print("FAIL ", s)


func wait(s: float) -> void:
	await create_timer(s).timeout


func buttons(s: String) -> Array:
	var from: Node = m.front if m.front.get_child_count() > 0 else m.page
	return from.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text == s and b.is_visible_in_tree() and not b.is_queued_for_deletion() and not b.disabled)


func press(s: String) -> void:
	var b := buttons(s)
	check("кнопка " + s, b.size() > 0)
	if b:
		await click(b[0])


func click(c: Control, at := Vector2(-1, -1)) -> void:
	# Человек щёлкает по карте, когда она доехала до места.
	for i in 60:
		if not c is CardView or not c.live or c.position.distance_to(c.home) < 30:
			break
		await process_frame
	var p := c.get_global_transform() * (c.size / 2 if at.x < 0 else at)
	var mm := InputEventMouseMotion.new()
	mm.position = p
	mm.global_position = p
	root.push_input(mm, true)
	await process_frame
	for down: bool in [true, false]:
		var b := InputEventMouseButton.new()
		b.button_index = MOUSE_BUTTON_LEFT
		b.pressed = down
		b.position = p
		b.global_position = p
		root.push_input(b, true)
	await process_frame


func drag(a: Control, b: Control) -> void:
	await wait(1.0)
	var p := a.get_global_transform() * Vector2(20, 60)
	var q := b.get_global_transform() * Vector2(77, 280)
	for i in 14:
		var mm := InputEventMouseMotion.new()
		mm.position = p.lerp(q, maxf(0, (i - 2) / 10.0)) if i < 13 else q
		mm.global_position = mm.position
		mm.button_mask = MOUSE_BUTTON_MASK_LEFT if i > 1 else 0
		root.push_input(mm, true)
		if i == 1 or i == 13:
			var e := InputEventMouseButton.new()
			e.button_index = MOUSE_BUTTON_LEFT
			e.pressed = i == 1
			e.position = mm.position
			e.global_position = mm.position
			root.push_input(e, true)
		await process_frame


func shot(n: String) -> void:
	if shots.has(n):
		return
	shots[n] = true
	texts(n)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s.png" % [out, n])


## Надписи: не мельче 15, целиком в своей рамке и в экране, не налезают друг на друга.
func texts(n: String) -> void:
	var from: Node = m.front if m.front.get_child_count() > 0 else m.page
	var seen := []
	for l: Control in from.find_children("*", "Label", true, false) + from.find_children("*", "Button", true, false):
		if l.text == "" or not l.is_visible_in_tree() or l.z_index == 25 or l.is_queued_for_deletion():
			continue
		var f: Font = l.get_theme_font("font")
		var k: int = l.get_theme_font_size("font_size")
		var wide := l.size.x if l is Label else l.size.x - 20
		var box := f.get_multiline_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, wide, k)
		if k < 15 and l is Label or k < 14:
			print("ТЕКСТ %s мелкий %d: %s" % [n, k, l.text.left(40)])
		if box.y > l.size.y + 5 or box.x > wide + 1:
			print("ТЕКСТ %s не влез %s в %s: %s" % [n, box, l.size, l.text.left(40)])
		var x := 0.0 if l is Label and l.horizontal_alignment == HORIZONTAL_ALIGNMENT_LEFT else l.size.x - box.x if l is Label and l.horizontal_alignment == HORIZONTAL_ALIGNMENT_RIGHT else (l.size.x - box.x) / 2
		var y := (l.size.y - box.y) / 2 if not l is Label or l.vertical_alignment == VERTICAL_ALIGNMENT_CENTER else 0.0
		var r: Rect2 = l.get_global_transform() * Rect2(x, y, box.x, box.y)
		if not Rect2(-2, -2, 1284, 724).encloses(r):
			print("ТЕКСТ %s за экраном %s: %s" % [n, r, l.text.left(40)])
		for o: Array in seen:
			if o[0].grow(-3).intersects(r.grow(-3)):
				print("ТЕКСТ %s налезает: %s / %s" % [n, l.text.left(30), o[1].left(30)])
		seen.append([r, l.text])
