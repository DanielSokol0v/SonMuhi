extends SceneTree
## Прогоны ботом: godot --headless --path . -s tests/sim.gd -- режим от до [колода]. Печатает, где кончаются забеги.

func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	var ends := []
	var turns := 0.0
	var fights := 0
	var killers := {}
	var fears := {}
	for sd in range(int(a[1]), int(a[2])):
		var r := Run.start(a[0], a[3] if a.size() > 3 else "classic", sd)
		seed(sd)
		while r.floor_no < 60:
			r.door = choose(r)
			var f := Fight.new(r)
			var peak := 0.0
			while f.over == "" and f.turn < 60:
				peak = maxf(peak, r.fear)
				step(f)
			turns += f.turn
			fights += 1
			fears.get_or_add((r.floor_no - 1) / 5 * 5 + 1, []).append(int(peak))
			if f.over != "win":
				var why: String = f.boss[0] if f.boss else "бой"
				killers[why] = killers.get(why, 0) + 1
				break
			for v: int in f.loot().values():
				r.money += v
			r.heal_after()
			prize(r)
			shop(r)
			r = Run.restore(str_to_var(var_to_str(r.save())))
			r.next_floor()
		ends.append(r.floor_no)
	ends.sort()
	print("%s: этажи %s | медиана %d, ходов в бою %.1f | %s" % [a[0], ends, ends[ends.size() / 2], turns / fights, killers])
	for k: int in fears:
		var l: Array = fears[k]
		l.sort()
		prints("  страх с этажа", k, "медиана", l[l.size() / 2], "макс", l[-1])
	quit()


func choose(r: Run) -> Dictionary:
	var best: Dictionary = r.doors[0]
	var top := -99.0
	for d: Dictionary in r.doors:
		var v: float = {"thought": 5, "leg": 6 if r.legs < 6 else 2, "tea": 6 if r.air < r.max_air * 0.5 else 1, "vinyl": 4, "card": 3, "money": 3, "oven": 2, "items": 2}.get(d.bonus, 0) - (2.0 if d.elite else 0.0) + randf()
		if v > top:
			top = v
			best = d
	return best


func prize(r: Run) -> void:
	var b: String = r.door.bonus
	if b == "thought" and r.thoughts.size() < 5:
		r.thoughts.append(r.new_thoughts(1)[0])
	elif b == "card":
		r.deck.append(r.new_card())
	elif b == "vinyl":
		r.levels[["pair", "two", "trio", "full"][randi() % 4]] += 1
	elif b in ["money", "tea", "leg"]:
		r.take_bonus(b)
	if r.door.boss >= 0:
		r.boss_prize(randi() % 4)


func shop(r: Run) -> void:
	r.make_stock()
	if r.air < r.max_air * 0.6 and r.money >= r.service("air"):
		r.money -= r.service("air")
		r.air = mini(r.max_air, r.air + 10)
	for s: Dictionary in r.stock.duplicate():
		if r.can_buy(s) and not (s.k == "vinyl" and s.id in ["gold", "five", "solo"]):
			var c: Dictionary = r.deck[randi() % r.deck.size()]
			r.buy(s, c)


## Перебирает все наборы до пяти карт и ставит сильные карты против опасных врагов.
func step(f: Fight) -> void:
	var r := f.run
	for id: String in r.items.duplicate():
		if id in ["he", "molotov"]:
			for i in 5:
				if f.foes[i] != null:
					f.use(id, i)
					break
		elif id in ["flash", "samsa", "plov"] or (id == "tea" and r.fear > 40):
			f.use(id)
		if f.over:
			return
	for i in 4:
		if not f.voiced[i] and f.chance(i) >= 50 and (i != 3 or r.fear > 40):
			f.voice(i)
	var order := range(5).filter(func(i: int) -> bool: return i != f.web)
	order.sort_custom(func(x: int, y: int) -> bool: return worth(f, x) > worth(f, y))
	var hand := f.hand.duplicate()
	var best := []
	var top := -1.0
	for m in 1 << hand.size():
		var set := []
		for i in hand.size():
			if m >> i & 1:
				set.append(hand[i])
		if set.is_empty() or set.size() > order.size():
			continue
		set.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.r > y.r)
		for i in set.size():
			f.slots[order[i]] = set[i]
		var c := f.count()
		var v := 0.0
		for i in 5:
			var foe: Variant = f.foes[i]
			if foe != null:
				var h: int = c.hits.get(i, 0)
				v += minf(h, foe.hp) / foe.max * (3.0 if foe.boss else 1.0) * 10.0 + (8.0 if h >= foe.hp else 0.0)
				if h < foe.hp:
					v -= maxi(0, f.threat(i) - f.cover(i)) * 1.0
		if v > top:
			top = v
			best = f.slots.duplicate()
		f.slots = [null, null, null, null, null]
	if top < 9 and f.discards > 0:
		var low := hand.duplicate()
		low.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return hand.count(x) < hand.count(y) if false else x.r < y.r)
		f.toss(low.slice(0, 4))
		return step(f)
	for i in 5:
		if best and best[i] != null:
			f.place(best[i], i)
	f.play(randf() < 0.5)


func worth(f: Fight, i: int) -> float:
	return -1.0 if f.foes[i] == null else f.threat(i) + 1.0 + (100.0 if f.foes[i].boss else 0.0)
