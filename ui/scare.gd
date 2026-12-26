class_name Scare
extends Control
## Сцены поверх игры: муха рвёт себе лапку, глубина хватает муху, муха тонет. Щелчок пролистывает.

const ROOTS := [Vector2(0.3, 0.1), Vector2(-0.3, 0.1), Vector2(-0.5, 0.85), Vector2(0.5, 0.42), Vector2(-0.5, 0.42)]
var main: Control
var kind := ""
var t := 0.0
var left := 5
var dark := 0.0
var eye := 0.0
var eye_size := 420.0
var eye_frame := 30
var fly := Vector2(640, 360)
var fly_a := 0.0
var turn := 0.0
var ray := 0.0
var drops: Array = []
var jolt := 0.0
var skip := false
var pulse := 0.0


func _init(m: Control) -> void:
	main = m
	size = Vector2(1280, 720)
	z_index = 60
	light_mask = Kit.LIT
	mouse_filter = MOUSE_FILTER_STOP


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed:
		skip = true


func _process(d: float) -> void:
	t += d
	jolt = maxf(0.0, jolt - d * 46.0)
	pulse = maxf(0.0, pulse - d * 2.6)
	position = Vector2(randf_range(-1, 1), randf_range(-1, 1)) * jolt
	for p: Array in drops:
		# Капли летят, липнут к стеклу и сползают.
		if p[3] > 0.0:
			p[3] -= d
			p[0] += p[1] * d
			p[1] += Vector2(0, 700) * d
		elif p[4]:
			p[0].y += p[5] * d
			p[6] = minf(p[6] + p[5] * d, 130.0)
			p[5] *= 1.0 - d * 0.7
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(-60, -60, 1400, 840), Color(0.004, 0.0, 0.012, dark))
	if pulse > 0.0:
		draw_texture_rect(main.dot, Rect2(640 - 900, 360 - 620, 1800, 1240), false, Color(0.55, 0.0, 0.03, 0.42 * pulse * pulse))
	if eye > 0.0:
		Puppet.paint(self, "abyss", eye_frame, Vector2(640, 370 + eye_size / 2), eye_size * (1.0 + 0.035 * pulse), Color(eye, eye * 0.92, eye * 0.9, minf(1.0, eye * 1.6)))
	if kind == "tear":
		var u := clampf(t / 2.3, 0, 0.999)
		var s := 520.0 + 70.0 * smoothstep(0.2, 0.55, u) + (40.0 * (1.0 - (u - 0.56) / 0.2) if u > 0.56 and u < 0.76 else 0.0)
		draw_set_transform(Vector2(640, 640), 0, Vector2(1, 0.16))
		for i in 5:
			draw_circle(Vector2.ZERO, 90 + i * 36, Color(0.5, 0.02, 0.04, 0.10))
		draw_set_transform(Vector2.ZERO)
		Puppet.paint(self, "tear%d" % left, int(u * 32), Vector2(640, 640), s, Color(1, 1, 1, clampf(t * 5.0, 0, 1)))
	if fly_a > 0.0:
		draw_colored_polygon(PackedVector2Array([Vector2(560, -20), Vector2(720, -20), Vector2(640 + 300 * ray, 760), Vector2(640 - 300 * ray, 760)]), Color(0.3, 0.75, 0.85, 0.10 * ray))
		draw_set_transform(fly, turn)
		Puppet.paint(self, main.fly_id(), 2, Vector2(0, 130), 260, Color(0.45, 0.62, 0.75, fly_a))
		draw_set_transform(Vector2.ZERO)
	for p: Array in drops:
		if p[4] and p[3] <= 0.0:
			draw_line(p[0] - Vector2(0, p[6]), p[0], Color(0.32, 0.0, 0.02, 0.85), p[2] * 0.7)
		draw_circle(p[0], p[2], Color(0.42, 0.0, 0.03))
		draw_circle(p[0] - Vector2(p[2], p[2]) * 0.3, p[2] * 0.28, Color(1, 0.5, 0.5, 0.55))


func hold(s: float) -> void:
	var till := t + s
	while t < till and not skip:
		await get_tree().process_frame


func spurt(at: Vector2, n: int) -> void:
	for i in n:
		var v := Vector2.from_angle(randf() * TAU) * randf_range(120, 900)
		drops.append([at, v + Vector2(0, -260), randf_range(2.5, 11), randf_range(0.12, 0.55), randf() < 0.55, randf_range(20, 150), 0.0])


## Муха хватает лапку, тянет, отрывает и поднимает над головой.
func tear(n: int) -> void:
	left = n
	kind = "tear"
	Puppet.sheet("tear%d" % n, true)
	t = 0.0
	create_tween().tween_property(self, "dark", 0.84, 0.2)
	await hold(0.42)
	if not skip:
		Snd.play("strain", 1.0, 3)
	await hold(0.87)
	t = maxf(t, 2.3 * 0.56)
	Snd.play("rip", randf_range(0.92, 1.05), 5)
	jolt = 26
	spurt(Vector2(640, 640) + Vector2(ROOTS[n - 1].x, -ROOTS[n - 1].y - 0.98) * 590 / 3.33, 60)
	main.flare(Vector2(640, 400), Color("ff2030"), 5.0)
	skip = false
	await hold(0.45)
	Snd.play("drip", 0.9)
	await hold(0.5)
	Snd.play("drip", 1.15, -4)
	await hold(0.25)
	await _leave(0.3)


## Последние удары: от еле слышных до оглушительных, кроме них ни звука. Потом удар, которого уже нет.
func agony(n: int, step := Callable()) -> void:
	Snd.only_heart(true)
	for i in n:
		var u := i / float(n - 1)
		Snd.play("heart", lerpf(1.06, 0.9, u), lerpf(-24.0, 9.0, pow(u, 0.6)), "Heart")
		pulse = lerpf(0.25, 1.0, u)
		jolt = maxf(jolt, 9.0 * u * u)
		if step.is_valid():
			step.call(i, u)
		await hold(lerpf(1.0, 0.46, pow(u, 0.8)))
	pulse = 0.0
	await hold(1.1)


## Глубина хватает: всё стихает, в темноте открывается глаз и кидается вперёд.
func grab(deadly: bool) -> void:
	kind = "grab"
	Puppet.sheet("abyss", true)
	Snd.hush(true)
	create_tween().tween_property(self, "dark", 1.0, 0.35)
	eye_size = 330
	if deadly:
		# Глаз открывается под удары сердца и подползает всё ближе.
		await agony(12, func(i: int, u: float) -> void:
			if i == 4:
				create_tween().tween_property(self, "eye", 0.3, 2.0)
			eye_frame = 30 if i < 6 else 29 if i == 6 else 28 if i == 7 else 9
			if i > 7:
				eye = 0.3 + 0.35 * u
			create_tween().tween_property(self, "eye_size", 330.0 + 130.0 * u, 0.3))
		Snd.dread_back()
	else:
		await hold(0.9)
		Snd.play("heart", 1.0, 0, "Heart")
		pulse = 0.6
		await hold(0.8)
		Snd.play("heart", 0.95, 6, "Heart")
		pulse = 1.0
		await hold(0.8)
		Snd.play("open", 1.0, 4)
		create_tween().tween_property(self, "eye", 0.62, 0.5)
		for k: int in [30, 29, 28, 9]:
			eye_frame = k
			await hold(0.14)
		create_tween().tween_property(self, "eye_size", 400.0, 1.0)
		await hold(1.0)
	Snd.play("panic", 0.85 if deadly else 1.0, 6)
	jolt = 44
	eye = 1.0
	var from := eye_size
	t = 0.0
	skip = false
	while t < 0.62:
		var u := t / 0.62
		eye_frame = 20 + mini(7, int(u * 8))
		eye_size = lerpf(from, 2300.0, u * u * u)
		await get_tree().process_frame
	eye = 0.0
	dark = 1.0
	await hold(0.45 if not deadly else 1.7)
	if not deadly:
		Snd.hush(false)
		await _leave(0.5)


## Воздух кончился: свет сверху уходит, муха опускается.
func drown() -> void:
	kind = "drown"
	Snd.play("drown", 1.0, 0)
	fly = Vector2(640, 250)
	ray = 1.0
	var w := create_tween().set_parallel()
	w.tween_property(self, "dark", 0.97, 0.7)
	w.tween_property(self, "fly_a", 1.0, 0.5)
	w.tween_property(self, "fly", Vector2(690, 640), 8.6).set_ease(Tween.EASE_IN_OUT).set_trans(Tween.TRANS_SINE)
	w.tween_property(self, "turn", 2.6, 8.6)
	w.tween_property(self, "ray", 0.0, 7.6)
	w.tween_property(self, "fly_a", 0.0, 1.6).set_delay(7.0)
	await hold(0.8)
	await agony(12)
	w.kill()
	dark = 1.0
	fly_a = 0.0


func _leave(s: float) -> void:
	var w := create_tween()
	w.tween_property(self, "modulate:a", 0.0, s)
	await w.finished
	queue_free()
