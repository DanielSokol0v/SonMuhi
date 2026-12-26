extends SceneTree
## Кадр боя при заданном страхе и этаже: -- файл страх этаж
func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var m: Control = load("res://ui/main.tscn").instantiate()
	m.path = "user://test_fear_"
	root.add_child(m)
	await process_frame
	m.book.seen = true
	m.begin("descent")
	m.run.fear = float(a[1])
	m.run.floor_no = int(a[2])
	m.run.thoughts = ["fear", "lowrider", "tea"]
	m.run.items = ["he", "tea"]
	var k := 0
	for c: Dictionary in m.run.deck:
		k += 1
		if k % 3 == 0:
			c.g = Data.GEAR.keys()[k / 3 % 10]
	m.run.make_doors()
	m.enter(0)
	await create_timer(3.0).timeout
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(a[0])
	quit()
