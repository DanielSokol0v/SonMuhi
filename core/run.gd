class_name Run
extends RefCounted
## Один забег: колода, деньги, мысли, лапки, страх. Умеет сохраняться.

var mode := "descent"
var floor_no := 1
var deck: Array = []
var money := 4
var thoughts: Array = []
var items: Array = []
var levels := {}
var voices := [1, 1, 1, 1]
var legs := 6
var air := 40
var max_air := 40
var fear := 0.0
var grown := {"mahalla": 0.0, "scars": 0.0, "blood": 0.0}
var doors: Array = []
var door := {}
var state := "doors"
var stock: Array = []
var rolls := 0
var served := 0
var kills := 0
var best_hit := 0
var bosses: Array = []
var rng := RandomNumberGenerator.new()


static func start(m: String, d := "classic", seed_value := -1) -> Run:
	var r := Run.new()
	r.mode = m
	r.rng.seed = seed_value if seed_value >= 0 else randi()
	for c: String in Data.COMBOS:
		r.levels[c] = 0
	for s in 4:
		for v in range(2, 15):
			if d == "wild" and v < 5:
				continue
			r.deck.append(card(v, s if d != "two" else [0, 3][s % 2]))
	if d == "rich":
		r.money = 14
		r.legs = 5
	if d == "wild":
		r.air = 30
		r.max_air = 30
	match m:
		"clutch":
			r.deck = r.deck.filter(func(c: Dictionary) -> bool: return c.r >= 8)
			for g: String in ["ak", "ak", "awp", "deagle", "armor", "armor", "knife"]:
				r.deck[r.rng.randi() % r.deck.size()].g = g
			r.money = 10
		"chaos":
			for c: Dictionary in r.deck:
				c.r = r.rng.randi_range(2, 14)
				c.s = r.rng.randi() % 4
				if r.rng.randf() < 0.3:
					c.g = r.pick(Data.GEAR.keys())
		"abyss":
			r.fear = 50
			r.thoughts = ["fear", r.new_thoughts(1)[0]]
		"bosses":
			r.money = 25
			r.thoughts = r.new_thoughts(2)
	r.make_doors()
	return r


static func card(r: int, s: int, g := "") -> Dictionary:
	return {"r": r, "s": s, "g": g, "b": 0}


func pick(a: Array) -> Variant:
	return a[rng.randi() % a.size()]


func shuffle(a: Array) -> void:
	for i in range(a.size() - 1, 0, -1):
		var j := rng.randi() % (i + 1)
		var x: Variant = a[i]
		a[i] = a[j]
		a[j] = x


func has(t: String) -> bool:
	return active().has(t)


## Мысли с учётом «Эха»: оно становится копией соседа слева.
func active() -> Array:
	var out := []
	for i in thoughts.size():
		out.append(out[i - 1] if thoughts[i] == "echo" and i > 0 else thoughts[i])
	return out


func hand_size() -> int:
	return 2 + legs + active().count("facet")


func new_thoughts(n: int) -> Array:
	var all: Array = Data.THOUGHTS.keys().filter(func(t: String) -> bool: return not thoughts.has(t))
	shuffle(all)
	return all.slice(0, n)


func new_card() -> Dictionary:
	var c := card(rng.randi_range(2, 14), rng.randi() % 4, pick(Data.GEAR.keys()))
	c.b = rng.randi_range(0, 2 + floor_no / 3)
	return c


func is_boss() -> bool:
	return mode == "bosses" or floor_no % 5 == 0


## Здоровье рядового врага на этаже. После 20-го глубина давит сильнее.
func foe_hp() -> float:
	var f := floor_no * (2.0 if mode == "bosses" else 1.0)
	var hp := 18.0 * pow(1.2, f - 1) * (1.0 + 0.05 * f)
	if f > 20:
		hp *= pow(1.0 + 0.012 * (f - 20), f - 20)
	return hp * (1.25 if mode == "chaos" else 0.8 if mode == "clutch" else 1.0)


func foe_attack() -> float:
	return (4.0 + 0.5 * floor_no * (1.6 if mode == "bosses" else 1.0)) * (1.2 if mode == "chaos" else 1.0)


func make_doors() -> void:
	doors = []
	if is_boss():
		if bosses.is_empty():
			bosses = range(Data.BOSSES.size() - 1)
			shuffle(bosses)
			bosses.append(Data.BOSSES.size() - 1)
		doors.append({"boss": bosses.pop_front(), "foes": [], "bonus": "thought", "elite": false})
		return
	var kinds: Array = Data.DOORS.keys()
	shuffle(kinds)
	var known: Array = Data.FOES.keys().filter(func(k: String) -> bool: return Data.FOES[k][5] <= floor_no)
	for i in 3:
		var elite: bool = i == 2 and floor_no > 2
		var foes := []
		for k in (5 if mode == "clutch" else mini(3 + floor_no / 3, 8)) + (1 if elite else 0):
			foes.append(pick(known))
		# Две бомбы сразу не дают шанса.
		while foes.count("bomb") > 1:
			foes[foes.find("bomb")] = "roach"
		doors.append({"boss": -1, "foes": foes, "bonus": kinds[i], "elite": elite})


## Прилавок перед следующим этажом.
func make_stock() -> void:
	stock = []
	for t: String in new_thoughts(2):
		stock.append({"k": "thought", "id": t, "p": price(Data.THOUGHTS[t][3] + 1)})
	for i in 2:
		var id: String = pick(Data.ITEMS.keys())
		stock.append({"k": "item", "id": id, "p": price(Data.ITEMS[id][3])})
	var g: String = pick(Data.GEAR.keys())
	stock.append({"k": "gear", "id": g, "p": price(Data.GEAR[g][3])})
	stock.append({"k": "vinyl", "id": pick(Data.COMBOS.keys()), "p": price(4)})


func can_buy(s: Dictionary) -> bool:
	return money >= s.p and (s.k != "thought" or thoughts.size() < 5) and (s.k != "item" or items.size() < 3)


## Покупка. Обвес кладётся на карту, поэтому ему нужна target.
func buy(s: Dictionary, target := {}) -> void:
	money -= s.p
	stock.erase(s)
	match s.k:
		"thought": thoughts.append(s.id)
		"item": items.append(s.id)
		"gear": target.g = s.id
		"vinyl": levels[s.id] += 1


func sell(i: int) -> void:
	money += maxi(1, Data.THOUGHTS[thoughts[i]][3] / 2)
	thoughts.remove_at(i)


func service(k: String) -> int:
	return price({"air": 3, "leg": 6, "burn": 4}[k]) + (served if k == "burn" else 0)


func next_floor() -> void:
	floor_no += 1
	rolls = 0
	served = 0
	add_fear(7.0 + floor_no * 0.4)  # каждое погружение пугает
	make_doors()
	state = "doors"


func price(p: int) -> int:
	return p + (floor_no / 8)


func interest() -> int:
	return mini(5, money / 5)


func add_fear(v: float) -> void:
	fear = clampf(fear + v, 50.0 if mode == "abyss" else 0.0, 100.0)


func save() -> Dictionary:
	var d := {"rng": rng.state, "seed": rng.seed}
	for k in KEYS:
		d[k] = get(k)
	return d


static func restore(d: Dictionary) -> Run:
	var r := Run.new()
	r.rng.seed = d.seed
	r.rng.state = d.rng
	for k in KEYS:
		r.set(k, d[k])
	return r

const KEYS: Array[String] = ["mode", "floor_no", "deck", "money", "thoughts", "items", "levels", "voices", "legs", "air", "max_air", "fear", "grown", "doors", "door", "state", "stock", "rolls", "served", "kills", "best_hit", "bosses"]


func heal_after() -> void:
	air = mini(max_air, air + 5)


## Награды без выбора. Возвращает строку для экрана.
func take_bonus(b: String) -> String:
	match b:
		"money": money += 5
		"tea":
			air = mini(max_air, air + 12)
			add_fear(-40)
		"leg":
			if legs < 6:
				legs += 1
				return "Лапка отросла"
			air = mini(max_air, air + 15)
			return "+15 воздуха"
	return Data.DOORS[b][1]


func boss_prize(voice: int) -> void:
	voices[voice] += 1
	max_air += 5
	air = mini(max_air, air + 15)
	add_fear(-20)
	if legs < 6:
		legs += 1
