class_name Puppet
extends Control
## Живой персонаж: лист из 32 кадров. 0–19 танец на два удара музыки, 20–27 атака, 28–31 удар по нему.

const COLS := 8
const ROWS := 4
const TIME := {"attack": 0.62, "hurt": 0.34}
static var _done := {}
static var _ask := {}
var id := ""
var off := 0.0
var clip := ""
var since := 0.0
static var dread := 0.0          # страх 0–1, ставит main.gd
static var pointer := Vector2(640, 360)
var night := Night.new()
var gaze := 9.5


## Мутация. С 30 страха врага корчит: он начинает меняться и отпускает. С 60 меняется до конца, а ниже 50 тем же путём возвращается.
class Night:
	var u := 0.0            # 0 обычный, между ними анимация m_, 1 кошмар x_
	var goal := 0.0
	var wait := randf_range(0.4, 2.2)
	var full := false

	func step(d: float, id: String) -> void:
		var f := Puppet.dread
		if f < 0.2 and u <= 0.0 or not Puppet.ready_night(id):
			u = 0.0
			return
		wait -= d
		if f >= 0.6 and not full and wait < 0.0:
			full = true
			_start(1.0)
		elif full and f < 0.5:
			full = false
			goal = 0.0
			wait = randf_range(2.0, 5.0)
		elif not full and wait < 0.0:
			if goal > 0.0:
				goal = 0.0
				wait = randf_range(2.5, 7.0)
			elif f >= 0.3:
				_start(remap(f, 0.3, 0.6, 0.3, 0.62))
				wait = goal * 2.3 + 0.35
		var was := u
		u = move_toward(u, goal, d / (2.3 if goal > u else 1.5))
		if was < 0.42 and u >= 0.42:
			Snd.play("rip", randf_range(0.65, 0.85), -5, "Dread")

	func _start(to: float) -> void:
		goal = to
		Snd.play("strain", randf_range(0.5, 0.75), -7, "Dread")


## Листы кошмара грузятся, как только страх подрос.
static func ready_night(n: String) -> bool:
	if dread < 0.15 and not _done.has("m_" + n) or not has("m_" + n):
		return false
	var a := sheet("m_" + n)
	return sheet("x_" + n) != null and a != null


static func paths(n: String) -> Array:
	return ["res://art/a_%s.png" % n, "res://art/an_%s.png" % n, "res://art/as_%s.png" % n]


## Лист грузится в стороне, чтобы не дёргать игру и музыку. Пока не готов, вернётся null.
static func sheet(n: String, now := false) -> Texture2D:
	if _done.has(n):
		return _done[n]
	if not _ask.has(n):
		_ask[n] = true
		for p: String in paths(n):
			ResourceLoader.load_threaded_request(p)
	if not now:
		for p: String in paths(n):
			if ResourceLoader.load_threaded_get_status(p) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				return null
	var t := paths(n).map(func(p: String) -> Texture2D: return ResourceLoader.load_threaded_get(p))
	var c := CanvasTexture.new()
	c.diffuse_texture = t[0]
	c.normal_texture = t[1]
	c.specular_texture = t[2]
	c.specular_shininess = 0.75
	_done[n] = c
	_ask.erase(n)
	return c


## Освободить память от тех, кого сейчас нет на экране.
static func keep_only(list: Array) -> void:
	for n: String in _done.keys():
		if not list.has(n) and not n.begins_with("fly") and not n.begins_with("tear") and n != "abyss" and not ((n.begins_with("x_") or n.begins_with("m_")) and list.has(n.substr(2))):
			_done.erase(n)


static func has(n: String) -> bool:
	return Anim.META.has(n)


## Номер кадра: танец идёт по музыке, действия по своему времени.
static func frame(act: String, t: float, shift := 0.0) -> int:
	if act == "attack":
		return 20 + mini(7, int(t / TIME.attack * 8))
	if act == "hurt":
		return 28 + mini(3, int(t / TIME.hurt * 4))
	return int(fposmod(Snd.beats() / 2.0 + shift, 1.0) * 20)


## Рисует кадр так, чтобы ноги стояли в точке at, а рост в покое был s.
static func paint(on: CanvasItem, n: String, k: int, at: Vector2, s: float, c := Color.WHITE) -> void:
	var tex := sheet(n)
	if tex == null:
		return
	var m: Array = Anim.META[n]
	var cell := Vector2(tex.get_width() / float(COLS), tex.get_height() / float(ROWS))
	var w: float = s * m[0]
	on.draw_texture_rect_region(tex, Rect2(at.x - w / 2, at.y - w + s * m[1], w, w), Rect2(Vector2(k % COLS, k / COLS) * cell, cell), c)


static func make(at: Node, n: String, r: Rect2, shift := 0.0) -> Puppet:
	var p := Puppet.new()
	p.id = n
	p.off = shift
	p.mouse_filter = MOUSE_FILTER_IGNORE
	p.light_mask = Kit.LIT
	at.add_child(p)
	p.position = r.position
	p.size = r.size
	return p


func act(n: String) -> void:
	clip = n
	since = 0.0


func _process(d: float) -> void:
	since += d
	night.step(d, id)
	if id == "abyss":
		# Глаз следит за мышью и изредка моргает.
		gaze = lerpf(gaze, clampf(9.5 + (pointer.x - global_position.x - size.x / 2) / 46.0, 0.0, 19.0), 1.0 - exp(-5.0 * d))
		if clip == "" and since > 5.0 and randf() < d * 0.35:
			act("hurt")
	if clip != "" and since >= TIME[clip]:
		clip = ""
	queue_redraw()


func _draw() -> void:
	var s := minf(size.x, size.y)
	var at := Vector2(size.x / 2, (size.y + s) / 2)
	if id == "abyss" and clip == "":
		paint(self, id, roundi(gaze), at, s)
	else:
		both(self, id, frame(clip, since, off), at, s, Color.WHITE, night.u)


## Обычный облик, мутация или кошмар, смотря сколько уже изменилось.
static func both(on: CanvasItem, n: String, k: int, at: Vector2, s: float, c: Color, u: float) -> void:
	if u <= 0.0:
		paint(on, n, k, at, s, c)
	elif u < 1.0:
		paint(on, "m_" + n, int(u * 31), at, s * (1.0 + 0.14 * u), c)
	else:
		paint(on, "x_" + n, k, at, s * 1.14, c)
