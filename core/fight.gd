class_name Fight
extends RefCounted
## Правила боя без картинки. Ход: карты по линиям, «Читай!», ответ врагов. Всё случившееся пишется в events.

var run: Run
var foes: Array = [null, null, null, null, null]
var slots: Array = [null, null, null, null, null]
var hand: Array = []
var pile: Array = []
var used: Array = []
var reserve: Array = []
var boss := []
var turn := 1
var discards := 3
var discarded := 0
var swap := 0.0
var voiced := [false, false, false, false]
var torn := false
var double := 1.0
var stunned := false
var smoke := false
var web := -1
var ban := -1
var last := ""
var events: Array = []
var over := ""
var lost_air := 0


func _init(r: Run) -> void:
	run = r
	discards += 2 * run.active().count("sticky")
	pile = run.deck.duplicate()
	run.shuffle(pile)
	var d: Dictionary = run.door
	if d.boss >= 0:
		boss = Data.BOSSES[d.boss]
		var b := make("roach")
		b.merge({"id": boss[1], "name": boss[0], "trait": "boss", "text": boss[3], "boss": true}, true)
		b.max = ceili(run.foe_hp() * 5.0)
		b.hp = b.max
		b.atk = run.foe_attack() * 1.5
		foes[2] = b
		if run.floor_no > 5:
			reserve = ["roach", "wasp", "mosquito", "tick"].slice(0, mini(4, run.floor_no / 5))
		if boss[2] == "ban":
			ban = run.rng.randi() % 4
	else:
		reserve = d.foes.duplicate()
	reinforce(5 if run.mode == "clutch" else 3)
	fill()
	tricks()
	events.clear()


func make(id: String) -> Dictionary:
	var k: Array = Data.FOES[id]
	var strong: float = 1.35 if run.door.get("elite", false) else 1.0
	var hp := ceili(run.foe_hp() * k[1] * strong)
	return {"id": id, "name": k[0], "hp": hp, "max": hp, "atk": run.foe_attack() * k[2], "trait": k[3], "text": k[4], "age": 0, "burn": 0, "boss": false, "suit": run.rng.randi() % 4}


func alive() -> int:
	return foes.filter(func(f: Variant) -> bool: return f != null).size()


func reinforce(limit := 4) -> void:
	while reserve and alive() < limit:
		var free := []
		for i in 5:
			if foes[i] == null:
				free.append(i)
		var lane: int = run.pick(free)
		foes[lane] = make(reserve.pop_front())
		events.append({"t": "come", "lane": lane})


func fill() -> void:
	while hand.size() < run.hand_size():
		if not draw():
			break
	hand.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.r > b.r if a.r != b.r else a.s < b.s)


func draw() -> bool:
	if pile.is_empty():
		if used.is_empty():
			return false
		pile = used
		used = []
		run.shuffle(pile)
		run.add_fear(6)
		events.append({"t": "shuffle"})
	var c: Dictionary = pile.pop_back()
	var dark: bool = boss and boss[2] == "dark" and run.rng.randf() < 0.5
	c.hide = (dark or run.rng.randf() < (run.fear - 30.0) / 190.0) and c.g != "hat" and not run.has("facet")
	hand.append(c)
	return true


## Пакости босса в начале хода.
func tricks() -> void:
	web = -1
	if boss.is_empty() or not foes.any(func(f: Variant) -> bool: return f != null and f.boss):
		return
	if boss[2] == "web":
		web = run.rng.randi() % 5
	if boss[2] == "steal" and turn > 1:
		for i in mini(2, hand.size() - 3):
			used.append(hand.pop_at(run.rng.randi() % hand.size()))
		events.append({"t": "steal"})


func place(c: Dictionary, lane: int) -> bool:
	if lane == web or not hand.has(c):
		return false
	take(lane)
	hand.erase(c)
	slots[lane] = c
	return true


func take(lane: int) -> void:
	if slots[lane] != null:
		hand.append(slots[lane])
		slots[lane] = null


func toss(cards: Array) -> bool:
	if discards <= 0 or cards.is_empty():
		return false
	discards -= 1
	for c: Dictionary in cards:
		hand.erase(c)
		used.append(c)
		discarded += 1
		swap += 0.5 * run.active().count("swap")
	fill()
	return true


## Какая комбинация лежит на столе и какие линии в неё входят.
func combo() -> Array:
	var on: Array = range(5).filter(func(i: int) -> bool: return slots[i] != null and slots[i].s != ban)
	if on.is_empty():
		return ["solo", []]
	var by := {}
	for i: int in on:
		by.get_or_add(slots[i].r, []).append(i)
	var groups: Array = by.values()
	groups.sort_custom(func(a: Array, b: Array) -> bool: return a.size() > b.size() if a.size() != b.size() else slots[a[0]].r > slots[b[0]].r)
	var need := 4 if run.has("short") else 5
	var flush := []
	for s in 4:
		var f: Array = on.filter(func(i: int) -> bool: return slots[i].s == s or slots[i].g == "mute")
		if f.size() >= need and f.size() > flush.size():
			flush = f
	var row := []
	for low in range(1, 11):
		var line := []
		for k in range(low, low + 5):
			var r := 14 if k == 1 else k
			if by.has(r):
				line.append(by[r][0])
			elif line.size() >= need:
				break
			else:
				line = []
		if line.size() >= need and line.size() >= row.size():
			row = line
	var a: int = groups[0].size()
	var b: int = groups[1].size() if groups.size() > 1 else 0
	if a >= 5: return ["five", groups[0]]
	if row and flush and row.all(func(i: int) -> bool: return flush.has(i)): return ["gold", row]
	if a == 4: return ["four", groups[0]]
	if a == 3 and b >= 2: return ["full", groups[0] + groups[1]]
	if flush: return ["flush", flush]
	if row: return ["row", row]
	if a == 3: return ["trio", groups[0]]
	if a == 2 and b == 2: return ["two", groups[0] + groups[1]]
	if a == 2: return ["pair", groups[0]]
	return ["solo", groups[0]]


## Считает удар. steps нужны экрану, чтобы показать, откуда взялся бит.
func count(on_beat := false) -> Dictionary:
	var c := combo()
	var id: String = c[0]
	var score: Array = c[1].duplicate()
	var k: Array = Data.COMBOS[id]
	var lv: int = run.levels[id]
	var steps := []
	var flow: float = k[1] + k[3] * lv
	var beat: float = k[2] + k[4] * lv
	var cards: Array = range(5).filter(func(i: int) -> bool: return slots[i] != null)
	var act := run.active()
	if act.has("ricochet"):
		score = cards.filter(func(i: int) -> bool: return slots[i].s != ban)
	var times := [1.0, 1.0, 1.0, 1.0, 1.0]
	var plus := [0, 0, 0, 0, 0]
	for i: int in cards:
		match slots[i].g:
			"ak": times[i] *= 1.8
			"awp":
				if foes[i] != null and foes[i].hp >= foes[i].max:
					times[i] *= 3.0
			"mic":
				if score.has(i): flow += 12
			"chain":
				if score.has(i): beat += 3
	var suits := func(s: int) -> int: return score.filter(func(i: int) -> bool: return slots[i].s == s or slots[i].g == "mute").size()
	var pairs: bool = id in ["pair", "two", "trio", "full", "four", "five"]
	for n in act.size():
		var was := beat
		match act[n]:
			"lowrider": beat += 4
			"bread": beat += 2 * suits.call(0)
			"tea": beat += 2 * suits.call(1)
			"cotton": beat += 2 * suits.call(2)
			"pome": beat += 2 * suits.call(3)
			"duo": beat += 6 if pairs else 0
			"trio": beat *= 2.0 if id in ["trio", "full", "four", "five"] else 1.0
			"stairs": beat *= 2.5 if id in ["row", "gold"] else 1.0
			"cortege": beat *= 2.0 if id in ["flush", "gold"] else 1.0
			"mahalla": beat += run.grown.mahalla
			"scars": beat += run.grown.scars
			"blood": beat += run.grown.blood
			"clutch": beat *= 5.0 if cards.size() == 1 else 1.0
			"eco": beat *= 2.0 if run.money < 5 else 1.0
			"fullbuy": beat += run.money / 4
			"headshot":
				if cards: times[cards[0]] *= 2.5
			"rushb": times[4] *= 3.0
			"fear": beat += int(run.fear / 8)
			"stare": beat *= 2.5 if run.fear >= 60 else 1.0
			"phantom": beat += 4 * maxi(0, 6 - run.legs)
			"thursday": beat *= 4.0 if turn % 4 == 0 else 1.0
			"buzz": beat *= 1.5 if on_beat else 1.0
			"small": beat += 3 * score.filter(func(i: int) -> bool: return slots[i].r <= 5).size()
			"swap": beat += swap
			"ballast": beat += hand.size()
			"vinyl": beat += lv
			"deep": beat += run.floor_no / 2
			"alone": beat *= 2.0 if alive() >= 3 else 1.0
			"calm": beat *= 2.0 if discarded == 0 else 1.0
			"glass": beat *= 3.0
			"sixes":
				for i: int in score: times[i] *= 2.0 if slots[i].r == 6 else 1.0
			"ace":
				for i: int in cards: times[i] *= 2.0 if slots[i].r == 14 else 1.0
			"faces":
				for i: int in score: plus[i] += 8 if slots[i].r in [11, 12, 13] else 0
		if beat != was:
			steps.append([n, beat])
	beat *= double
	if on_beat:
		beat *= 1.2
	if boss and boss[2] == "repeat" and id == last:
		beat *= 0.5
	var hits := {}
	for i: int in cards:
		var p := Data.power(slots[i])
		var v: float = (p + flow + plus[i]) * beat if score.has(i) else float(p)
		v *= times[i]
		if foes[i] != null and foes[i].trait == "shell" and p < 8:
			v *= 0.5
		hits[i] = ceili(v)
	return {"id": id, "score": score, "flow": flow, "beat": beat, "hits": hits, "steps": steps}


func strike(lane: int, v: int, by: Variant = null) -> void:
	var f: Variant = foes[lane]
	if f == null:
		return
	var rest: int = v - f.hp
	f.hp = maxi(0, f.hp - v)
	run.best_hit = maxi(run.best_hit, v)
	events.append({"t": "hit", "lane": lane, "v": v, "hp": f.hp})
	if f.trait == "shock" and by != null:
		run.add_fear(4)
	if f.hp > 0:
		return
	foes[lane] = null
	run.kills += 1
	run.add_fear(-2)
	run.grown.blood += 0.3 * run.active().count("blood")
	heal(2 * run.active().count("sugar") + (4 if run.mode == "breath" else 0))
	if by != null and by.g == "knife":
		run.money += 3
	events.append({"t": "kill", "lane": lane, "id": f.id})
	if rest > 0 and by != null and run.has("through"):
		for d: int in [1, -1, 2, -2, 3, -3, 4, -4]:
			if lane + d >= 0 and lane + d < 5 and foes[lane + d] != null:
				strike(lane + d, rest, by)
				break


func heal(v: int) -> void:
	run.air = mini(run.max_air, run.air + v)


func hurt(v: int, lane: int) -> void:
	if v <= 0:
		return
	run.air -= v
	lost_air += v
	run.add_fear(v * 0.6)
	run.grown.scars += 0.1 * v * run.active().count("scars")
	events.append({"t": "hurt", "v": v, "lane": lane})
	if run.air <= 0:
		var i := run.thoughts.find("second")
		if i >= 0:
			run.thoughts.remove_at(i)
			run.air = run.max_air / 2
			events.append({"t": "second"})
		else:
			over = "lose"


## Сколько нанесёт враг на линии в этот ход, если его не закрыть.
func threat(lane: int) -> int:
	var f: Variant = foes[lane]
	if f == null or (f.trait in ["snipe", "slow"] and f.age % 2 == 0) or (f.trait == "bomb" and f.age < 2):
		return 0
	return ceili(f.atk * (1.25 if run.fear >= 60 else 1.0) * (0.5 if smoke else 1.0))


func cover(lane: int) -> int:
	var best := 0
	for i in ([lane - 1, lane, lane + 1] if run.has("holdmid") else [lane]):
		if (i == lane or i == 2) and i >= 0 and i < 5 and slots[i] != null:
			best = maxi(best, Data.power(slots[i]) * (3 if slots[i].g == "armor" else 1))
	return best


func play(on_beat := false) -> void:
	events.clear()
	var r := count(on_beat)
	if on_beat and r.hits:
		run.add_fear(-2)
	if r.hits and r.id in ["pair", "two", "trio", "full", "four", "five"]:
		run.grown.mahalla += 0.5 * run.active().count("mahalla")
	for i: int in r.hits:
		var c: Dictionary = slots[i]
		var v: int = r.hits[i]
		if r.score.has(i) and c.g == "samsa":
			heal(2)
		if c.g == "deagle" and run.rng.randf() < 0.334:
			v *= 4
			events.append({"t": "head", "lane": i})
		if foes[i] == null:
			run.money += 1
			events.append({"t": "rob", "lane": i})
		elif foes[i].trait == "bomb" and (c.s == foes[i].suit or c.g == "mute"):
			foes[i] = null
			run.money += 2
			run.kills += 1
			events.append({"t": "defuse", "lane": i})
		else:
			strike(i, v, c)
	if r.hits:
		last = r.id
	if alive() == 0 and reserve.is_empty():
		finish()
		return
	answer()
	if over:
		return
	for i in 5:
		var c: Variant = slots[i]
		if c == null:
			continue
		slots[i] = null
		if c.g == "hat":
			hand.append(c)
		elif boss and boss[2] == "eat" and i == 2:
			events.append({"t": "eat"})
		else:
			used.append(c)
	next()


func answer() -> void:
	for i in 5:
		var f: Variant = foes[i]
		if f == null:
			continue
		var v := 0 if stunned else threat(i)
		if v > 0:
			var c := cover(i)
			if f.trait == "snipe" and not (slots[i] != null and slots[i].g == "armor"):
				c = 0
			events.append({"t": "attack", "lane": i, "v": v, "block": mini(c, v)})
			hurt(v - c, i)
			if v > c:
				if f.trait == "drain":
					f.hp = mini(f.max, f.hp + v * 2)
				if f.trait == "venom":
					run.add_fear(10)
			if f.trait == "bomb":
				foes[i] = null
				events.append({"t": "boom", "lane": i})
			if over:
				return
		f.age += 1
		if f.trait == "grow":
			f.atk += 1.0 + run.foe_attack() * 0.12
		if f.trait == "lure":
			run.add_fear(6)
		if f.burn > 0:
			f.burn -= 1
			strike(i, ceili(run.foe_hp() * 0.45))
	if alive() == 0 and reserve.is_empty():
		finish()


var cause := ""


func next() -> void:
	if over:
		return
	turn += 1
	double = 1.0
	stunned = false
	smoke = false
	torn = false
	run.add_fear((2.0 + run.floor_no / 6.0) * (4.0 if boss and boss[2] == "pull" else 1.0))
	if run.fear >= 100:
		run.fear = 60
		var e := {"t": "panic", "dead": false, "leg": run.legs > 1}
		events.append(e)
		if e.leg:
			run.legs -= 1   # глубина забирает лапку
		hurt(8 + run.floor_no / 2, -1)
		if over:
			e.dead = true
			cause = "fear"
			return
	for i in 5:
		if foes[i] != null and foes[i].trait == "move":
			var free: Array = range(5).filter(func(k: int) -> bool: return foes[k] == null)
			if free:
				var to: int = run.pick(free)
				foes[to] = foes[i]
				foes[to].age += 0
				foes[i] = null
				events.append({"t": "move", "lane": i, "to": to})
				break
	reinforce()
	fill()
	tricks()


func finish() -> void:
	over = "win"
	events.append({"t": "win"})


## Оторвать лапку: бит ×2 в этом ходу, но рука меньше, пока лапка не отрастёт.
func tear() -> bool:
	if torn or run.legs <= 1:
		return false
	torn = true
	run.legs -= 1
	double *= 2.0
	run.add_fear(5)
	return true


func difficulty() -> int:
	return mini(8 + run.floor_no / 5, 13)


func chance(i: int) -> int:
	var good := 0
	for a in range(1, 7):
		for b in range(1, 7):
			if (a + b + run.voices[i] >= difficulty() or a + b == 12) and a + b != 2:
				good += 1
	return roundi(good / 0.36)


## Проверка голоса. Возвращает [кость, кость, удача].
func voice(i: int) -> Array:
	voiced[i] = true
	var a := run.rng.randi_range(1, 6)
	var b := run.rng.randi_range(1, 6)
	var ok: bool = (a + b + run.voices[i] >= difficulty() or a + b == 12) and a + b != 2
	if not ok:
		run.add_fear(8)
	else:
		match i:
			0: double *= 2.0
			1: stunned = true
			2:
				for c: Dictionary in hand:
					c.hide = false
				for k in 2:
					if draw():
						hand[-1].hide = false
			3: run.add_fear(-30)
	return [a, b, ok]


func use(id: String, lane := -1) -> void:
	events.clear()
	run.items.erase(id)
	match id:
		"he":
			var v := ceili(run.foe_hp() * 1.6)
			strike(lane, v)
			for d: int in [-1, 1]:
				if lane + d >= 0 and lane + d < 5:
					strike(lane + d, v / 2)
		"molotov":
			if foes[lane] != null:
				foes[lane].burn = 3
				strike(lane, ceili(run.foe_hp() * 0.45))
		"flash": stunned = true
		"smoke": smoke = true
		"tea": run.add_fear(-35)
		"samsa": heal(12)
		"plov": double *= 2.0
		"wash":
			used.append_array(hand)
			hand.clear()
			fill()
	if alive() == 0 and reserve.is_empty():
		finish()
	elif alive() == 0:
		reinforce(3)


## Итог победы: сколько монет.
func loot() -> Dictionary:
	var d := {"Победа": 4 + (4 if boss else 0) + (3 if run.door.elite else 0), "Проценты": run.interest(), "Сбросы": discards}
	d["Навоз"] = 4 * run.active().count("dung")
	if run.mode == "chaos":
		for k: String in d:
			d[k] *= 2
	return d
