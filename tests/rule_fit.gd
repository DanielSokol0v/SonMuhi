extends SceneTree
## Описание каждого босса помещается над таблицей комбинаций.
func _initialize() -> void:
	var m: Control = load("res://ui/main.tscn").instantiate()
	m.path = "user://test_rule_"
	root.add_child(m)
	await process_frame
	m.book.seen = true
	m.begin("bosses")
	var bad := 0
	for i in Data.BOSSES.size():
		m.run.doors[0].boss = i
		m.enter(0)
		await create_timer(0.7).timeout
		var v: FightView = m.page.get_children().filter(func(c: Node) -> bool: return c is FightView and not c.is_queued_for_deletion())[0]
		var l: Label = v.hud.rule
		var h: int = l.get_line_count() * (l.get_line_height() + 1)
		bad += int(h > 94)
		print("%s: строк %d, высота %d, шрифт %d" % [v.f.boss[0], l.get_line_count(), h, l.get_theme_font_size("font_size")])
		if v.f.boss[1] == "octopus":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
		m.doors()
		await create_timer(0.2).timeout
	print("не влезло: ", bad)
	quit()
