class_name Kit
## Шрифты, кнопки, плашки, подписи. Рисунки с нормалями и блеском (n_, s_) ловят живой свет ламп: у них light_mask = 2.

const GOLD := Color("f6c063")
const PALE := Color("f7ecd4")
const DARK := Color("0a0c16")
const RED := Color("ff5a4a")
const TEAL := Color("5ce6d4")
const LIT := 2

static var big: Font
static var text: Font
## Рисунки держим в памяти: _draw сам ссылку на них не хранит.
static var _art := {}


static func setup() -> Theme:
	# Шрифт лежит в игре: на любом компьютере буквы одинаковые. Заголовки чуть сжаты по ширине.
	var inter: Font = load("res://fonts/Inter.woff2")
	var b := FontVariation.new()
	b.base_font = inter
	b.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): 800}
	b.variation_transform = Transform2D(Vector2(0.9, 0), Vector2(0, 1), Vector2.ZERO)
	big = b
	var t := FontVariation.new()
	t.base_font = inter
	t.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): 600}
	t.variation_transform = Transform2D(Vector2(0.94, 0), Vector2(0, 1), Vector2.ZERO)
	text = t
	var th := Theme.new()
	th.default_font = text
	th.default_font_size = 16
	var line := box(Color("0a1420"), GOLD, 1, 5)
	line.content_margin_top = 5
	line.content_margin_bottom = 5
	th.set_stylebox("slider", "HSlider", line)
	th.set_stylebox("grabber_area", "HSlider", box(Color("1f8c88"), Color.TRANSPARENT, 0, 5))
	th.set_stylebox("grabber_area_highlight", "HSlider", box(Color("2cc0b4"), Color.TRANSPARENT, 0, 5))
	var im: Image = (load("res://art/p_coin.png") as Texture2D).get_image()
	im.decompress()
	im.clear_mipmaps()
	im.resize(34, 34, Image.INTERPOLATE_LANCZOS)
	for k: String in ["grabber", "grabber_highlight"]:
		th.set_icon(k, "HSlider", ImageTexture.create_from_image(im))
	return th


static func art(n: String) -> Texture2D:
	if not _art.has(n):
		var t: Texture2D = load("res://art/%s.png" % n)
		# У всех мастей рельеф карты общий.
		var rel := "card_n0" if n.begins_with("card_n") else "card_f0" if n.begins_with("card_f") else n
		if ResourceLoader.exists("res://art/n_%s.png" % rel):
			var c := CanvasTexture.new()
			c.diffuse_texture = t
			c.normal_texture = load("res://art/n_%s.png" % rel)
			c.specular_texture = load("res://art/s_%s.png" % rel)
			c.specular_shininess = 0.75
			t = c
		_art[n] = t
	return _art[n]


static func box(color: Color, border := Color.TRANSPARENT, w := 2, r := 4) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.border_color = border
	s.set_border_width_all(w if border.a > 0 else 0)
	s.set_corner_radius_all(r)
	s.set_content_margin_all(8)
	return s


## Самый крупный размер не больше n, при котором текст целиком помещается в рамку.
static func fit(f: Font, s: String, r: Vector2, n: int, low := 15) -> int:
	while n > low:
		var word := 0.0
		for w: String in s.replace("\n", " ").split(" "):
			word = maxf(word, f.get_string_size(w, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x)
		if word <= r.x and f.get_multiline_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, r.x, n).y <= r.y + 3:
			break
		n -= 1
	return n


## Тёмная подложка под подпись, которая лежит прямо на картинке.
static func plate(at: Node, r: Rect2, a := 0.72) -> Panel:
	var p := Panel.new()
	p.add_theme_stylebox_override("panel", box(Color(0.02, 0.03, 0.06, a), Color(GOLD, 0.35), 1, 9))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	at.add_child(p)
	p.position = r.position
	p.size = r.size
	return p


static func label(at: Node, s: String, r: Rect2, size := 17, c := PALE, center := false, head := false) -> Label:
	var l := Label.new()
	size = fit(big if head else text, s, r.size, size)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	l.add_theme_color_override("font_outline_color", Color(0.02, 0.02, 0.05, 0.95))
	l.add_theme_constant_override("outline_size", 7 if size > 24 else 5 if size > 19 else 3)
	l.add_theme_constant_override("line_spacing", 1)
	if head:
		l.add_theme_font_override("font", big)
		l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.6))
		l.add_theme_constant_override("shadow_offset_y", 2)
	# Сначала ширина, потом текст: иначе высота считается по нулевой ширине.
	l.size = r.size
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.text = s
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if center:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	at.add_child(l)
	l.position = r.position
	l.size = r.size
	return l


## Растягиваемая рамка из рельефа. Рисунок вдвое крупнее экрана, поэтому во весь экран остаётся чётким.
static func patch(at: Control, n: String, margin: int, k := 0.5, tiled := false) -> NinePatchRect:
	var p := NinePatchRect.new()
	p.texture = art(n)
	p.patch_margin_left = margin
	p.patch_margin_right = margin
	p.patch_margin_top = margin
	p.patch_margin_bottom = margin
	if tiled:
		p.axis_stretch_horizontal = NinePatchRect.AXIS_STRETCH_MODE_TILE_FIT
		p.axis_stretch_vertical = NinePatchRect.AXIS_STRETCH_MODE_TILE_FIT
	p.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR if tiled else CanvasItem.TEXTURE_FILTER_PARENT_NODE
	p.scale = Vector2(k, k)
	p.light_mask = LIT
	p.show_behind_parent = true
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	at.add_child(p)
	var fit := func() -> void: p.size = at.size / k
	at.resized.connect(fit)
	fit.call()
	return p


## Резная доска в латуни. tint подкрашивает середину.
static func panel(at: Node, r: Rect2, tint := Color.TRANSPARENT, rim := Color.WHITE) -> Panel:
	var p := Panel.new()
	var sh := box(Color(0.02, 0.02, 0.04, 0.6), Color.TRANSPARENT, 0, 16)
	sh.shadow_color = Color(0, 0, 0, 0.5)
	sh.shadow_size = 12
	sh.shadow_offset = Vector2(0, 5)
	p.add_theme_stylebox_override("panel", sh)
	at.add_child(p)
	p.position = r.position
	p.size = r.size
	var w := patch(p, "panel", 64, 0.5, true)
	w.show_behind_parent = false
	w.self_modulate = rim
	if true:   # середина всегда затемнена, чтобы текст не спорил с узором дерева
		var c := ColorRect.new()
		c.color = Color(0.015, 0.02, 0.04, 0.62).blend(tint)
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.position = Vector2(15, 15)
		p.add_child(c)
		var fit := func() -> void: c.size = p.size - Vector2(30, 30)
		p.resized.connect(fit)
		fit.call()
	return p


## Квадратное гнездо под мысль или расходник.
static func socket(at: Node, r: Rect2, full := false) -> Panel:
	var p := Panel.new()
	p.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	at.add_child(p)
	p.position = r.position
	p.size = r.size
	var t := pic(p, "socket", Rect2(Vector2.ZERO, r.size))
	t.self_modulate = Color.WHITE if full else Color(0.62, 0.62, 0.68)
	return p


static func pic(at: Node, n: String, r: Rect2) -> TextureRect:
	var t := TextureRect.new()
	t.texture = art(n)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.light_mask = LIT
	at.add_child(t)
	t.position = r.position
	t.size = r.size
	return t


static func _line(s: String, r: Rect2, n: int) -> int:
	while n > 14 and big.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x > r.size.x - minf(r.size.y, 52) * 0.62:
		n -= 1
	return n


## Кнопка: выпуклая глазурь нужного цвета в золотой оправе.
static func button(at: Node, s: String, r: Rect2, f: Callable, color := Color("a01c3c"), size := 19) -> Button:
	var b := Button.new()
	b.text = s
	b.add_theme_font_override("font", big)
	b.add_theme_font_size_override("font_size", _line(s, r, size))
	for k: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		b.add_theme_stylebox_override(k, StyleBoxEmpty.new())
	b.add_theme_color_override("font_color", PALE)
	b.add_theme_color_override("font_hover_color", Color.WHITE)
	b.add_theme_color_override("font_disabled_color", Color(1, 1, 1, 0.55))
	b.add_theme_color_override("font_outline_color", Color(0.05, 0.02, 0.05, 0.85))
	b.add_theme_constant_override("outline_size", 5)
	b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	b.focus_mode = Control.FOCUS_NONE
	at.add_child(b)
	b.position = r.position
	b.size = r.size
	b.pivot_offset = r.size / 2
	var k := minf(0.5, r.size.y / 104.0)
	var rim := patch(b, "btn_rim", 50, k)
	var en := patch(b, "btn", 50, k)
	b.move_child(en, 0)
	var base := color.lightened(0.12)
	var look := func() -> void:
		var off := b.disabled
		en.self_modulate = Color(0.16, 0.17, 0.22) if off else base.darkened(0.25) if b.button_pressed else base.lightened(0.22) if b.is_hovered() else base
		rim.self_modulate = Color(0.42, 0.42, 0.48) if off else Color(1.2, 1.15, 1.05) if b.is_hovered() else Color.WHITE
	b.draw.connect(look)
	look.call()
	var to := func(v: float) -> void: b.create_tween().tween_property(b, "scale", Vector2(v, v), 0.08)
	b.mouse_entered.connect(func() -> void:
		if not b.disabled:
			to.call(1.035)
			Snd.play("pick", 1.4, -16))
	b.mouse_exited.connect(func() -> void: to.call(1.0))
	b.button_down.connect(func() -> void: to.call(0.96))
	b.button_up.connect(func() -> void: to.call(1.0))
	b.pressed.connect(func() -> void: Snd.play("click"))
	b.pressed.connect(f)
	return b
