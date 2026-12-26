extends SceneTree
## Каждая мысль, обвес, расходник, враг и босс хотя бы в одном бою, плюс точные проверки счёта.
var bad := 0

func ok(s: String, b: bool) -> void:
	if not b:
		bad += 1
		print("FAIL ", s)

func fresh(foes: Array, boss := -1) -> Fight:
	var r := Run.start("descent", "classic", 7)
	r.door = {"boss": boss, "foes": foes, "bonus": "money", "elite": false}
	return Fight.new(r)

func put(f: Fight, list: Array) -> void:
	f.slots = [null, null, null, null, null]
	for i in list.size():
		f.slots[i] = Run.card(list[i][0], list[i][1], list[i][2] if list[i].size() > 2 else "")

func _initialize() -> void:
	var f := fresh(["roach", "roach"])
	for t: Array in [["solo", [[9, 0]]], ["pair", [[9, 0], [9, 1]]], ["two", [[9, 0], [9, 1], [4, 0], [4, 2]]], ["trio", [[9, 0], [9, 1], [9, 2]]], ["row", [[5, 0], [6, 1], [7, 0], [8, 2], [9, 3]]], ["row", [[14, 0], [2, 1], [3, 0], [4, 2], [5, 3]]],
			["flush", [[2, 1], [6, 1], [8, 1], [11, 1], [13, 1]]], ["full", [[9, 0], [9, 1], [9, 2], [4, 0], [4, 1]]], ["four", [[9, 0], [9, 1], [9, 2], [9, 3]]], ["gold", [[5, 1], [6, 1], [7, 1], [8, 1], [9, 1]]], ["five", [[9, 0], [9, 1], [9, 2], [9, 3], [9, 0]]]]:
		put(f, t[1])
		ok("%s, вышло %s" % [t[0], f.count().id], f.count().id == t[0])
	put(f, [[9, 0], [9, 1], [4, 2]])
	var c := f.count()
	var k: Array = Data.COMBOS.pair
	ok("урон дуэта %s" % c.hits, c.hits[0] == int(roundf((9 + k[1]) * k[2])) and c.hits[2] == 4)
	ok("удар в бит сильнее", f.count(true).hits[0] > c.hits[0])
	f.tear()
	ok("лапка удваивает", absf(f.count().beat - c.beat * 2) < 0.01 and f.run.legs == 5)
	var n := 0
	for th: String in Data.THOUGHTS:
		for g: String in Data.GEAR:
			f = fresh(["roach", "wasp", "bomb"] if n % 2 else ["mosquito", "tick", "jelly"])
			f.run.thoughts = [th]
			f.run.fear = (n * 13) % 100
			for i in 3:
				if f.over:
					break
				f.slots = [null, null, null, null, null]
				for j in 4:
					var h: Dictionary = f.hand[0]
					h.g = g
					if j != f.web:
						f.place(h, j)
				ok("урон не отрицателен %s %s" % [th, g], f.count().hits.values().all(func(v: int) -> bool: return v >= 0))
				f.play(i % 2 == 0)
			n += 1
	for id: String in Data.FOES:
		for it: String in Data.ITEMS:
			f = fresh([id, id, id, id, id, id])
			f.run.items = [it]
			f.use(it, 2)
			ok("расходник потрачен " + it, not f.run.items.has(it))
			for i in 4:
				if f.over == "":
					f.voice(i)
					f.play(false)
			n += 1
	for b in Data.BOSSES.size():
		f = fresh([], b)
		ok("босс на поле", f.foes.any(func(x: Variant) -> bool: return x != null and x.boss))
		while f.over == "" and f.turn < 40:
			for j in 5:
				if j != f.web and f.hand:
					f.place(f.hand[0], j)
			f.play(true)
		ok("бой с боссом %d кончается" % b, f.over != "")
		n += 1
	print("боёв: %d, провалено: %d" % [n, bad])
	quit()
