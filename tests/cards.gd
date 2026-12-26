extends SceneTree
## Все старшие карты на одном снимке: -- файл
func _initialize() -> void:
	var m: Node = load("res://ui/main.tscn").instantiate()
	root.add_child(m)
	await create_timer(0.6).timeout
	m.clear("bg0")
	for s in 4:
		for i in 4:
			var v := CardView.new({"r": 11 + i, "s": s, "g": "", "b": 0})
			v.home = Vector2(40 + (s * 4 + i) % 8 * 150, 60 + (s * 4 + i) / 8 * 250)
			m.page.add_child(v)
			v.position = v.home
			v.scale = Vector2(1.35, 1.35)
			v.live = false
	await create_timer(0.8).timeout
	root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
	quit()
