class_name FoeView
extends Control
## Враг на линии: рисунок, здоровье, намерение.

var foe: Variant = null
var threat := 0
var blocked := 0
var shown_hp := 0.0
var flash := 0.0
var push := Vector2.ZERO
var pop := 1.0
var time := randf() * 9.0
var clip := ""
var since := 0.0
var off := 0.0
var night := Puppet.Night.new()


func _process(d: float) -> void:
	time += d
	since += d
	if clip != "" and since >= Puppet.TIME[clip]:
		clip = ""
	flash = maxf(0, flash - d * 4)
	if foe != null:
		night.step(d, foe.id)
	push = push.lerp(Vector2.ZERO, 1.0 - exp(-9 * d))
	pop = lerpf(pop, 1.0, 1.0 - exp(-8 * d))
	if foe != null:
		shown_hp = lerpf(shown_hp, foe.hp, 1.0 - exp(-10 * d))
	queue_redraw()


func act(n: String) -> void:
	clip = n
	since = 0.0


func hint() -> String:
	if foe == null:
		return "Пустая линия. Карта здесь принесёт монету."
	var s := "%s\nЗдоровье %d из %d, атака %d\n%s" % [foe.name, foe.hp, foe.max, ceili(foe.atk), foe.text]
	return s + ("\nМасть провода: %s. Взрыв через %d" % [Data.SUITS[foe.suit][0], 3 - foe.age] if foe.trait == "bomb" else "")


## Тело ловит свет ламп, поэтому лежит отдельным слоем под подписями.
var body := Control.new()


func _ready() -> void:
	light_mask = 1
	body.show_behind_parent = true
	body.light_mask = Kit.LIT
	body.mouse_filter = MOUSE_FILTER_IGNORE
	body.draw.connect(_draw_body)
	add_child(body)


func _draw_body() -> void:
	if foe == null:
		return
	var big: float = 1.34 if foe.boss else 1.0
	var s := 150.0 * big * pop
	var beat := 1.0 - Snd.phase()
	var bob := Vector2(sin(time * 1.3) * 2, sin(time * 2.1) * 2)
	if night.u >= 1.0 and fposmod(time, 2.7) < 0.12:
		bob += Vector2(randf_range(-5, 5), randf_range(-3, 3))   # дёргается
	var at := Vector2(size.x / 2, 172) + push + bob
	var k := Puppet.frame(clip, since, off)
	var sq := Vector2(1.0 + beat * 0.012, 1.0 - beat * 0.015)
	# Отражение в мокром полу.
	body.draw_set_transform(Vector2(at.x + sin(time * 2.7) * 1.5, 176 - bob.y - push.y * 0.4), -sin(time * 1.1) * 0.03, Vector2(sq.x, -0.62))
	Puppet.both(body, foe.id, k, Vector2.ZERO, s, Color(0.55, 0.75, 0.85, 0.3), night.u)
	body.draw_set_transform(Vector2(size.x / 2, 174), 0, Vector2(1, 0.2))
	for i in 4:
		body.draw_circle(Vector2.ZERO, (30 + i * 9) * big, Color(0, 0, 0, 0.2))
	body.draw_set_transform(at, sin(time * 1.1) * 0.03, sq)
	Puppet.both(body, foe.id, k, Vector2.ZERO, s, Color(1, 1, 1).lerp(Color(5, 4, 4), flash), night.u)
	body.draw_set_transform(Vector2.ZERO)
	var x := size.x / 2 - 66
	var full := clampf(shown_hp / foe.max, 0, 1)
	body.draw_rect(Rect2(x + 6, 181, 120, 17), Color(0.03, 0.03, 0.07, 0.95))
	var c := Color("e03a3a") if not foe.boss else Color("f0a030")
	for i in 5:
		body.draw_rect(Rect2(x + 10, 182 + i * 3, 112 * full, 3), c.lightened(0.35 - i * 0.16) if i < 2 else c.darkened((i - 2) * 0.2))
	body.draw_texture_rect(Kit.art("tube"), Rect2(x, 176, 132, 27), false)
	var mark := Vector2(56, 128) if foe.boss else Vector2.ZERO   # у босса жетон сбоку, чтобы не закрывать лицо
	var w := 150.0 if foe.trait == "bomb" else 84.0
	body.draw_texture_rect(Kit.art("badge"), Rect2(mark + Vector2(size.x / 2 - w / 2, -5), Vector2(w, 34)), false)
	if foe.trait == "bomb":
		body.draw_texture_rect(Kit.art(Data.SUITS[foe.suit][1]), Rect2(size.x / 2 + 38, 40, 40, 40), false)
	elif threat > 0:
		body.draw_texture_rect(Kit.art("p_knife"), Rect2(mark + Vector2(size.x / 2 - 31, 1), Vector2(22, 22)), false)
	if foe.burn > 0:
		body.draw_texture_rect(Kit.art("p_molotov"), Rect2(x - 14, 146, 36, 36), false)


func _draw() -> void:
	body.queue_redraw()
	if foe == null:
		return
	_text(Vector2(0, 196), str(foe.hp), 17, Color.WHITE)
	var c := Kit.RED if threat > blocked else Color("8fdcea")
	if foe.trait == "bomb":
		_text(Vector2(0, 18), "%d · взрыв через %d" % [ceili(foe.atk), 3 - foe.age], 16, c)
	else:
		_text((Vector2(56, 128) if foe.boss else Vector2.ZERO) + Vector2(12 if threat > 0 else 0, 19), "%d" % threat if threat > 0 else "ждёт", 19, c)


func _text(p: Vector2, s: String, n: int, c: Color) -> void:
	draw_string_outline(Kit.big, p, s, HORIZONTAL_ALIGNMENT_CENTER, size.x, n, 6, Kit.DARK)
	draw_string(Kit.big, p, s, HORIZONTAL_ALIGNMENT_CENTER, size.x, n, c)
