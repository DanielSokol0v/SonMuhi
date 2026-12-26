class_name CardView
extends Control
## Карта: тиснёная бумага или арка с портретом, очки масти, золото. Сигналы щелчка и перетаскивания.

signal tapped(v: CardView)
signal dropped(v: CardView, at: Vector2)
const SIZE := Vector2(104, 146)
## Где стоят очки: столбец (−1, 0, 1) и высота от 0 до 1.
const PIPS := {
	2: [[0, 0], [0, 1]], 3: [[0, 0], [0, 0.5], [0, 1]], 4: [[-1, 0], [1, 0], [-1, 1], [1, 1]], 5: [[-1, 0], [1, 0], [0, 0.5], [-1, 1], [1, 1]],
	6: [[-1, 0], [1, 0], [-1, 0.5], [1, 0.5], [-1, 1], [1, 1]], 7: [[-1, 0], [1, 0], [0, 0.25], [-1, 0.5], [1, 0.5], [-1, 1], [1, 1]],
	8: [[-1, 0], [1, 0], [0, 0.25], [-1, 0.5], [1, 0.5], [0, 0.75], [-1, 1], [1, 1]], 9: [[-1, 0], [1, 0], [-1, 0.333], [1, 0.333], [0, 0.5], [-1, 0.667], [1, 0.667], [-1, 1], [1, 1]],
	10: [[-1, 0], [1, 0], [0, 0.167], [-1, 0.333], [1, 0.333], [-1, 0.667], [1, 0.667], [0, 0.833], [-1, 1], [1, 1]],
}
static var holo: Shader
var card := {}
var chosen := false
var home := Vector2.ZERO
var tilt := 0.0
var live := true
var glow := Color.TRANSPARENT:
	set(v):
		glow = v
		queue_redraw()
var face := Control.new()
var _down := false
var _drag := false
var _from := Vector2.ZERO
var _over := false
var _hidden := false


func _init(c := {}) -> void:
	card = c
	custom_minimum_size = SIZE
	size = SIZE
	pivot_offset = SIZE / 2


func _ready() -> void:
	# Рисунок лежит отдельным слоем: на него падает свет, а цифры остаются чистыми.
	face.size = SIZE
	face.mouse_filter = MOUSE_FILTER_IGNORE
	face.show_behind_parent = true
	face.light_mask = Kit.LIT
	face.draw.connect(_draw_face)
	add_child(face)
	draw.connect(face.queue_redraw)
	_hidden = card.get("hide", false)
	mouse_entered.connect(func() -> void:
		_over = true
		if live:
			z_index = 5
			Snd.play("pick", randf_range(0.95, 1.1), -14))
	mouse_exited.connect(func() -> void:
		_over = false
		z_index = 0)


func _process(delta: float) -> void:
	if not live or _drag:
		return
	var k := 1.0 - exp(-14.0 * delta)
	var to := home + Vector2(0, -26 if chosen else -12 if _over else 0)
	var vx := to.x - position.x
	position = position.lerp(to, k)
	# Карта кренится на ходу и поворачивается за мышью, золото при этом ловит свет.
	var lean := clampf(vx * 0.0011, -0.22, 0.22)
	if _over:
		lean = (get_local_mouse_position().x - SIZE.x / 2) * 0.0011
	rotation = lerp_angle(rotation, lean + (0.0 if _over or chosen else tilt), k)
	# Переворот, когда страх закрывает или открывает карту.
	var hide_now: bool = card.get("hide", false)
	if hide_now != _hidden:
		scale.x = move_toward(scale.x, 0.0, delta * 9)
		if scale.x <= 0.01:
			_hidden = hide_now
			queue_redraw()
	elif scale.x < 1.0:
		scale.x = move_toward(scale.x, 1.0, delta * 9)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_down = true
			_from = e.global_position
		elif _down:
			_down = false
			if _drag:
				_drag = false
				z_index = 0
				dropped.emit(self, e.global_position)
			else:
				tapped.emit(self)
	elif e is InputEventMouseMotion and _down and live:
		if e.global_position.distance_to(_from) > 12:
			_drag = true
			z_index = 20
		if _drag:
			rotation = clampf(e.relative.x * 0.012, -0.25, 0.25)
			global_position = e.global_position - SIZE / 2


func _draw_face() -> void:
	var r := Rect2(Vector2.ZERO, SIZE)
	face.draw_style_box(_shadow(), Rect2(Vector2(2, 4), SIZE - Vector2(4, 4)))
	if glow.a > 0:
		for i in 3:
			face.draw_style_box(Kit.box(Color(glow, 0.22), Color.TRANSPARENT, 0, 9 + i * 2), Rect2(Vector2.ZERO, SIZE).grow(2 + i * 2.5))
	if _hidden:
		face.material = null
		face.draw_texture_rect(Kit.art("back"), r, false)
		return
	if card.g != "" and face.material == null:
		if holo == null:
			holo = load("res://ui/holo.gdshader")
		var m := ShaderMaterial.new()
		m.shader = holo
		m.set_shader_parameter("turn", randf())
		face.material = m
	var icon := Kit.art(Data.SUITS[card.s][1])
	if Data.FACES.has(card.r):
		face.draw_texture_rect(Kit.art("card_f%d" % card.s), r, false)
		face.draw_texture_rect(Kit.art("f%d_%d" % [card.r, card.s]), Rect2(17, 30, 70, 99), false)
		face.draw_texture_rect(icon, Rect2(9, 38, 20, 20), false)
	else:
		face.draw_texture_rect(Kit.art("card_n%d" % card.s), r, false)
		var n: int = card.r
		var s := 36.0 if n < 4 else 31.0 if n < 6 else 27.0 if n < 9 else 24.0
		for p: Array in PIPS[n]:
			var at := Vector2(55 + p[0] * 17, lerpf(36, 111, p[1]))
			face.draw_texture_rect(icon, Rect2(at - Vector2(s, s) / 2, Vector2(s, s)), false)
	if card.g != "":
		face.draw_texture_rect(Kit.art("socket"), Rect2(65, 3, 37, 37), false)
		face.draw_texture_rect(Kit.art(Data.GEAR[card.g][2]), Rect2(69, 7, 29, 29), false)


func _draw() -> void:
	if _hidden:
		return
	var c := Color(Data.SUITS[card.s][2]).darkened(0.18)
	var t := Data.rank(card.r)
	_ink(Vector2(11, 35), t, 25, c)
	if not Data.FACES.has(card.r):
		draw_set_transform(SIZE, PI)
		_ink(Vector2(11, 35), t, 25, c)
		draw_set_transform(Vector2.ZERO)
	if card.b > 0:
		draw_style_box(Kit.box(Color("7a1018"), Kit.GOLD, 1, 7), Rect2(9, 111, 30, 21))
		draw_string(Kit.big, Vector2(9, 128), "+%d" % card.b, HORIZONTAL_ALIGNMENT_CENTER, 30, 15, Kit.PALE)


static var _sh: StyleBoxFlat
static func _shadow() -> StyleBoxFlat:
	if _sh == null:
		_sh = Kit.box(Color(0, 0, 0, 0.5), Color.TRANSPARENT, 0, 7)
		_sh.shadow_color = Color(0, 0, 0, 0.45)
		_sh.shadow_size = 7
		_sh.shadow_offset = Vector2(2, 5)
	return _sh


func _ink(p: Vector2, t: String, n: int, c: Color) -> void:
	draw_string_outline(Kit.big, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, n, 6, Color(1, 0.96, 0.86, 0.95))
	draw_string(Kit.big, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, n, c)


func hint() -> String:
	if card.get("hide", false):
		return "Страх закрыл эту карту. Можно играть вслепую."
	var s := "%s\nСила %d" % [Data.card_name(card), Data.power(card)]
	return s + ("\n%s: %s" % [Data.GEAR[card.g][0], Data.GEAR[card.g][1]] if card.g != "" else "")
