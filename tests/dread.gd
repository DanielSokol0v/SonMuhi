extends SceneTree
## Страх и сцены: godot --path . -s tests/dread.gd -- папка что страх воздух этаж лапки. что: fight | tear | grab | dead | drown | doors
var m: Control
var out := ""
var id := ""


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	out = a[0]
	id = "%s_%s_%s" % [a[1], a[2], a[3]]
	seed(5)
	m = load("res://ui/main.tscn").instantiate()
	m.path = "user://test_dread%s_" % id
	root.add_child(m)
	await process_frame
	m.book.seen = true
	m.begin("descent")
	m.run.fear = float(a[2])
	m.run.air = int(a[3])
	m.run.floor_no = int(a[4])
	m.run.legs = int(a[5])
	m.fear_shown = m.run.fear
	m.run.make_doors()
	if a.size() > 6:
		m.run.doors[0].foes = Array(a[6].split(","))
	if a[1] == "doors":
		m.doors()
		await shots([2.5])
	else:
		m.enter(0)
		await create_timer(1.2).timeout
		var v: FightView = m.page.get_children().filter(func(c: Node) -> bool: return c is FightView)[0]
		match a[1]:
			"fight": await shots([1.0, 2.0])
			"mutate":   # страх 0, 85, снова 0: ни одного щелчка
				var jump := 0.0
				var peak := 0.0
				var slow := 0.0
				var last := {}
				var t0 := Time.get_ticks_msec()
				var k := 0
				while Time.get_ticks_msec() - t0 < 15000:
					var t := (Time.get_ticks_msec() - t0) / 1000.0
					m.run.fear = 85.0 if t > 1.0 and t < 8.0 else 0.0
					await process_frame
					var dt := root.get_process_delta_time()
					if a[2] == "1":   # без снимков: честная плавность
						slow = maxf(slow, dt)
						if dt > 0.03:
							print("рывок ", int(dt * 1000), " мс на ", snappedf(t, 0.1), " с")
					for f: Node in v.find_children("*", "", true, false):
						if "night" in f:
							jump = maxf(jump, absf(f.night.u - last.get(f, 0.0)))
							last[f] = f.night.u
							peak = maxf(peak, f.night.u)
					if a[2] != "1" and k < 12 and t > [0.8, 2.6, 3.2, 3.8, 4.4, 5.0, 7.5, 8.6, 9.6, 10.4, 11.2, 14.5][k]:
						await RenderingServer.frame_post_draw
						root.get_texture().get_image().save_png("%s/%s_%d.png" % [out, id, k])
						k += 1
				print("мутация: пик ", peak, " шаг за кадр до ", snappedf(jump, 0.001), ", в конце ", last.values(), " худший кадр ", int(slow * 1000), " мс, видеопамять ", int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1e6), " МБ")
			"tear":
				v.tear()
				await shots([0.3, 0.9, 1.25, 1.45, 1.9, 1.2])
			"grab", "dead":
				if a[1] == "dead":
					m.run.air = 5
					for q: Variant in v.f.foes:
						if q != null:
							q.atk = 0.0
				m.run.fear = 99.9
				v.play()
				await shots([3.0, 2.5, 2.5, 1.5, 1.2, 0.5, 1.0, 5.0])
			"drown":
				v.f.over = "lose"
				v.ended()
				await shots([1.5, 3.0, 3.0, 2.0, 2.5])
		if a[1] == "dead":
			print("конец: ", v.f.cause if is_instance_valid(v) else "экран", " тишина ", Snd.me.quiet)
	print(id, " темп ", Snd.me.slow, " срез ", int(Snd.me.low.cutoff_hz), " кадров/с ", Engine.get_frames_per_second())
	quit()


func shots(l: Array) -> void:
	var k := 0
	for s: float in l:
		await create_timer(s).timeout
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s_%d.png" % [out, id, k])
		k += 1
