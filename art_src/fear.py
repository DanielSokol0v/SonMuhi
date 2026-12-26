# blender -b --factory-startup -P fear.py -- ВЫХОД [=кадры] имена... : страх. x_ИМЯ кошмарный облик врага, flyN муха с N лапками, tearN муха отрывает лапку и остаётся с N, abyss глаз глубины
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R, anim as An; from render import *; from anim import rot, mixk, Pose, rig, apply, frames, SIZE, GUYS, guy_field, beast_field
from mathutils import Matrix
OM, OG = R.mat, R.guy; BLOOD = lambda: OM('8a0a10', .08, 0, 1, .15, bump=.8, scale=14); HOLE = lambda: OM('020102', .5, bump=0)
# --- кошмар: те же враги, но мокрые, почти чёрные, с пустыми глазницами и пастью
def nmat(c, rough=.5, metal=0, coat=0, glow=0, alpha=1, bump=.25, scale=9, name=None):
    r, g, b = [int(c[i:i + 2], 16) for i in (0, 2, 4)]; l = .3 * r + .6 * g + .1 * b
    if glow >= .5: q = (255, 40 + g * .15, 20 + b * .1)
    else: k = .62 if l > 170 else .42; q = [(l + (x - l) * .5) * k + a for x, a in ((r, 14), (g, 4), (b, 6))]
    h = ''.join('%02x' % int(min(255, max(0, x))) for x in q); return OM(h, rough if metal else .16, metal * .7, 0 if metal else 1, glow, alpha, max(bump, .9) if not metal else 1, scale)
def neyes(z, dx, r, c, y=-.5, glow=.3):
    for s in (-1, 1):
        ring((s * dx, y - r * .3, z), r * 1.02, r * .22, BLOOD(), (pi / 2, 0, 0), (1, 1.2, 1)); ell((s * dx, y - r * .18, z), (r * 1.05, r * .55, r * 1.2), HOLE()); ell((s * dx + .1 * r, y - r * .78, z - .05 * r), max(.028, r * .15), OM('ffd8c0', .1, glow=14))
        tube([(s * dx, y - r * .5, z - r), (s * dx * 1.05, y - r * .55, z - r * 2.1), (s * dx, y - r * .4, z - r * 3.2)], r * .13, OM('100204', .05, 0, 1), .2)
MOUTH = [0, 1, '']
def maw(z, y, w, h, tag='head', n=9, seed=1):
    g = random.Random(seed); keep = list(TAG); MOUTH[:] = [z + h, 2 * h, tag]; T('nhole'); ell((0, y + .06, z), (w, .12, h), HOLE()); ring((0, y, z), 1, .09, BLOOD(), (pi / 2, 0, 0), (w, h, .6)); T(tag); bone = OM('c9b68c', .25, 0, .6, bump=.5)
    for up in (1, -1):
        T(tag if up > 0 else 'nj')
        for i in range(n): u = -1 + 2 * (i + .5) / n; q = sqrt(1 - u * u); L = h * g.uniform(.7, 1.55) * (.45 + .55 * q); spike((u * w, y - .05 - .06 * q, z + up * h * q), (g.uniform(-.2, .2), -.12, -up), w / n * .8, L, bone, 10)
    T(*keep)
def backs(z=.9):
    for s in (-1, 1):
        for k in range(2): T('back%d%d' % (s, k)); b = [(s * .2, .4, z), (s * (1.15 + .15 * k), .45, z + .35 + .65 * k), (s * (1.35 + .1 * k), .1, z - .75 + 1.0 * k)]; tube(b, .06, OM('0a0608', .15, 0, 1), .15); ell(along(b, .5), .06, OM('1a0a0c', .2, 0, 1))
    T()
def nguy(*a, **k):
    OG(*a, **k); hd = k.get('head', .52); maw(1.1, -.07 - hd * .84, hd * .74, .17); backs()
MAW = {'tick': (.3, -.72, .55, .3), 'spider': (.45, -.8, .38, .2), 'catfish': (.36, -.9, .7, .26), 'angler': (.36, -.84, .74, .36), 'jelly': (.8, -.7, .4, .2), 'bomb': (.08, -.36, .52, .2), 'octopus': (.62, -.62, .42, .24)}
def night(on): R.mat = nmat if on else OM; R.eyes = neyes if on else OE; R.guy = nguy if on else OG; R.shades = (lambda *a, **k: None) if on else OS
OE, OS = R.eyes, R.shades
class Night(Pose):
    """Почти не танцует: висит, свернув голову, и дёргается рывками."""
    def __init__(s, clip, i):
        super().__init__(clip, i); j = {5: .5, 6: -.7, 7: .2, 13: 1.0, 14: .55, 15: -.3}.get(i, 0) if clip == 'idle' else 0; s.sway = s.sway * .35 + j; s.drop = s.drop * .35 + abs(j) * .3; s.tilt = .30 - .45 * j; s.k *= 1.25
def nfield(P, name):
    f0 = (guy_field if name in GUYS else beast_field)(P, name); g = name in GUYS; op = max(P.k, 0) * .22 + max(-P.k, 0) * .1 + .03 * abs(P.sway)
    def f(t, p, q):
        if t in ('nj', 'nhole'): r = f0(MOUTH[2], p + Vector((0, 0, -op * (1 if t == 'nj' else (MOUTH[0] - p.z) / MOUTH[1]))), q)
        elif t.startswith('back'): w = min(1, abs(p.x)); s = 1 if p.x > 0 else -1; r = f0('body', p, q) + Vector((-s * .5 * max(P.k, 0), -.7 * max(P.k, 0), .10 * sin(P.ph * 2 + p.z * 3 + s) + .25 * max(-P.k, 0))) * w
        else: r = f0(t, p, q)
        return Vector((r.x * .93, r.y, -.95 + (r.z + .95) * 1.13)) if g else r
    return f
# --- мутация: m_ИМЯ, 32 кадра от обычного облика до кошмарного. В сцене оба тела сразу, чёрная плоть расползается по общей маске
GRP = [None]; GM = R.mark
def gmark(o):
    GM(o)
    if GRP[0]: o['grp'] = GRP[0][0]; o['piv'] = GRP[0][1]
def two(fn, kind):   # глаза парные: у каждого своя точка роста
    def f(z, dx, r, c, y=-.5, glow=.3):
        had = set(bpy.data.objects); fn(z, dx, r, c, y, glow); [(o.__setitem__('grp', kind), o.__setitem__('piv', (dx if (o.matrix_basis.translation.x or (o.type == 'CURVE' and o.data.splines[0].points[0].co.x)) > 0 else -dx, y, z))) for o in bpy.data.objects if o not in had]
    return f
def as_group(fn, kind, piv):
    def f(*a, **k): had = GRP[0]; GRP[0] = (kind, piv(*a, **k)); fn(*a, **k); GRP[0] = had
    return f
def masked(m, new, cache={}):
    """Копия материала, видимая только там, где плоть уже (new) или ещё (не new) изменилась. Край раны светится."""
    k = (m.name, new)
    if k in cache: return cache[k]
    c = m.copy(); n = c.node_tree; L = n.links.new; out = next(x for x in n.nodes if x.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket; pos = node(n, 'NewGeometry').outputs['Position']; ns = node(n, 'TexNoise', Scale=2.6, Detail=5); L(pos, ns.inputs['Vector']); d = node(n, 'VectorMath'); d.operation = 'DISTANCE'; d.inputs[1].default_value = (0, -.4, .95); L(pos, d.inputs[0])
    a = node(n, 'Math'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .42; L(d.outputs['Value'], a.inputs[0]); L(ns.outputs[0], a.inputs[2]); t = node(n, 'Value'); t.name = 'T'; q = node(n, 'Math'); q.operation = 'SUBTRACT'; L(t.outputs[0], q.inputs[0]); L(a.outputs[0], q.inputs[1])   # q > 0: уже изменилось
    st = node(n, 'Math'); st.operation = 'GREATER_THAN'; st.inputs[1].default_value = 0; L(q.outputs[0], st.inputs[0]); tr = node(n, 'BsdfTransparent'); mx = node(n, 'MixShader'); L(st.outputs[0], mx.inputs[0])
    if new:
        em = node(n, 'Emission'); em.inputs[0].default_value = (1, .03, .01, 1); em.inputs[1].default_value = 3; rm = node(n, 'MapRange'); rm.inputs[1].default_value = 0; rm.inputs[2].default_value = .07; rm.inputs[3].default_value = 1; rm.inputs[4].default_value = 0; L(q.outputs[0], rm.inputs[0]); e = node(n, 'MixShader'); L(rm.outputs[0], e.inputs[0]); L(src, e.inputs[1]); L(em.outputs[0], e.inputs[2]); L(tr.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2])
    else:
        L(src, mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
        for x in n.nodes:
            if x.type == 'AMBIENT_OCCLUSION': x.only_local = True
    L(mx.outputs[0], out.inputs[0]); cache[k] = c; return c
def mutant(b):
    R.mark = gmark; k = b.replace('boss_', ''); sd = random.getstate(); GRP[0] = ('old', (0, 0, 0)); night(False); R.eyes = two(OE, 'oldeye'); R.shades = as_group(OS, 'shade', lambda z, w=.42, y=-.78: (0, y, z)); JOBS[b](); T(); (fuzz(50) if b in FUZZY else None)
    random.setstate(sd); GRP[0] = ('new', (0, 0, 0)); night(True); R.eyes = two(neyes, 'eye'); om, ob = globals()['maw'], globals()['backs']; globals()['maw'] = as_group(om, 'maw', lambda z, y, *a, **q: (0, y, z)); globals()['backs'] = as_group(ob, 'back', lambda z=.9: (0, .4, z)); oc = R.cone; R.cone = (lambda p, *a, **q: None if 'angler' in b and p[1] < -.6 and p[2] < 1 else oc(p, *a, **q)); JOBS[b](); R.cone = oc
    if k in MAW: maw(*MAW[k], tag='bell' if k == 'jelly' else 'body', n=11)
    if k in ('catfish', 'jelly', 'bomb', 'octopus', 'angler'): backs(.8)
    T(); (fuzz(120) if b in FUZZY else None); night(False); globals()['maw'], globals()['backs'] = om, ob; GRP[0] = None; R.mark = GM; ms = []
    for o in bpy.data.objects:
        if o.get('grp') in ('old', 'new') and o.data and o.data.materials: m = masked(o.data.materials[0], o['grp'] == 'new'); o.data.materials[0] = m; ms.append(m)
    for o in bpy.data.objects:   # новая плоть чуть толще старой, иначе луч теряет одну из совпавших поверхностей
        if o.get('grp') != 'new': continue
        if o.type == 'CURVE': o.data.bevel_depth *= 1.08
        elif o.modifiers and o.modifiers[0].type == 'SOLIDIFY': o.modifiers[0].thickness *= 1.35
        else: o.scale *= 1.025
    S.cycles.transparent_max_bounces = 48
    ms = list({m.name: m for m in ms}.values()); g = b in GUYS
    ov = lambda u, a, z: mixk(u, [(0, 0), (a, 0), (a + (z - a) * .7, 1.18), (z, 1), (1, 1)]) if z < 1 else mixk(u, [(0, 0), (a, 0), (1, 1)])
    def at(i):
        u = i / 31; A = sin(pi * min(1, u * 1.02)) ** .7 if 0 < u < 1 else 0; P0 = Pose('idle', 0); P1 = Night('idle', 0); j = sin(i * 2.4) * .8 + sin(i * 4.1) * .5
        for P in (P0, P1): P.sway += A * j * .55; P.hurt = max(P.hurt, A * (.35 + .35 * sin(i * 1.7))); P.k += A * .35 * sin(i * 1.15 + 1); P.tilt += A * .35 * sin(i * 1.9); P.drop += A * (.35 + .3 * sin(i * 2.9))
        f0 = (guy_field if g else beast_field)(P0, b); f1 = nfield(P1, b); e = mixk(u, [(0, 0), (.4, 0), (.7, 1.12), (.85, .96), (1, 1)]); th = -.1 + (0 if u < .08 else .35 + 1.05 * (u - .08) / .72 if u < .8 else 1.4 + 2.5 * (u - .8))
        for m in ms: m.node_tree.nodes['T'].outputs[0].default_value = th
        gr = {'eye': ov(u, .40, .62), 'maw': ov(u, .36, .74), 'back': ov(u, .5, .96), 'oldeye': mixk(u, [(0, 1), (.12, 1), (.40, 1.5), (.47, 1.62), (.52, .02), (1, .02)]), 'shade': 1}
        def fld(o):
            kd, pv = o.get('grp'), Vector(o.get('piv', (0, 0, 0))); s = max(.002, gr.get(kd, 1)); o.hide_render = kd in gr and s < .03 or kd == 'shade' and u > .8
            def f(t, p, q):
                if kd in ('eye', 'maw', 'back', 'oldeye'): p = pv + (p - pv) * s
                t0 = (MOUTH[2] if t in ('nj', 'nhole') else 'body') if kd in ('maw', 'back') else t; a = f1(t, p, q) if e >= 1 and A == 0 else f0(t0, p, q).lerp(f1(t, p, q), e); c = Vector((0, 0, .7)); v = a - c; w = 1 + A * .07 * sin(4 * p.z + i * 1.3) if t in ('body', 'head', '') or kd in ('eye', 'oldeye', 'maw') else 1; a = c + Vector((v.x * w, v.y * w, v.z))
                if kd == 'shade' and u > .28: h = u - .28; a = rot(a, a * 0 + Vector((0, a.y, 1.4)), 'Y', h * 2.2) + Vector((.5 * h, -.6 * h, .5 * h - 11 * h * h))
                return a
            return f
        return fld
    return at
# --- лапки: порядок, в котором муха их отрывает. Последней остаётся верхняя правая, ей она и рвёт
ORDER = ('arm-1b', 'arm1b', 'arm-1', 'leg-1', 'leg1'); ROOT = {}
def limb(o, L): t = o.get('t', ''); return t == L or (L.startswith('leg') and t == 'shoe' + L[3:])
def maim(n, cur=None):
    """Убрать лапки сверх n, на их месте поставить культи. cur отрывается в кадре, её саму оставить."""
    for L in ORDER[:6 - n]:
        c = next(o for o in bpy.data.objects if o.type == 'CURVE' and o.get('t') == L); pt = [Vector(p.co[:3]) for p in c.data.splines[0].points]; ROOT[L] = pt; e = along(pt, .2); d = (e - pt[0]).normalized(); T('stump' + L)
        tube([pt[0], pt[0].lerp(e, .5), e], .09, OM('14161c', .4, 0, .5), .95); ell(tuple(e), .1, BLOOD()); ell(tuple(e + d * .05), .045, OM('e8c8b0', .3, 0, .6)); [tube([e, e + d * .1 + Vector((x, -.05, -.08)), e + d * .08 + Vector((x * 1.4, -.06, -.26 - .1 * abs(x)))], .02, BLOOD(), .3) for x in (-.06, .02, .08)]; T()
        if L != cur: [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if limb(o, L)]
def tear_field(u, i, L):
    pt = ROOT[L]; G = along(pt, .8) + Vector((0, -.12, 0)); D = (G - pt[0]).normalized(); D = (D + Vector((0, -.35, .15))).normalized(); snap = u >= .56; P = Pose('idle', 0); low = L.startswith('leg'); s = -1 if '-1' in L else 1
    st = mixk(u, [(0, 0), (.2, 0), (.34, .45), (.42, .3), (.555, 1), (1, 1)]); shake = sin(i * 2.6) * .05 * (st if not snap else 0); P.sway = -s * .8 * st * (1 if not snap else mixk(u, [(.56, -.9), (.8, .15), (1, 0)])) + shake; P.drop = .3 + (.9 if low else .35) * (st if not snap else mixk(u, [(.56, .9), (.8, 0), (1, .1)])); P.k = (.75 if low else .3) * (st if not snap else 0); P.hurt = mixk(u, [(0, 0), (.555, .15), (.6, 1), (.82, .25), (1, 0)]); P.tilt = s * .2 * st * (0 if snap else 1); P.fly = sin(i * 1.9) * (.4 + st)
    g = guy_field(P, 'fly'); rest = Vector((.87, -.58, 1.5)); hand0 = g('arm1', rest, None); G2 = g(L, G, None); top = Vector((.95, -1.0, 1.75)); pull = G2 + D * .55 * st + Vector((shake, 0, shake)); H = hand0.lerp(G2, mixk(u, [(0, 0), (.17, 1), (1, 1)])) if u < .2 else pull if not snap else pull.lerp(top, mixk(u, [(.56, .12), (.72, 1), (1, 1)])) + Vector((.05 * sin(i * .8), 0, .04 * sin(i * .6))) * (u > .72); an = mixk(u, [(.56, 0), (.76, 1), (1, 1.06)]) if snap else 0; ln = (G - pt[0]).length; base = max(D.x * 0 + 1, 1); want = math.atan2((G - pt[0]).x, (G - pt[0]).z)
    def f(t, p, q):
        if t == 'arm1':
            if q is None: return H + (p - rest)
            a = g('arm1', Vector((.42, -.05, .85)), 0); return a if q < .1 else H if q > .9 else (a + H) / 2 + Vector((.28 if H.x > .3 else 0, -.45, -.12 if not snap else .1))
        if t == L or (low and t == 'shoe' + L[3:]):
            if snap: return H + Matrix.Rotation((pi - want + .35) * an, 3, 'Y') @ (p - G)
            w = min(1, max(0, (p - pt[0]).length / ln)); return g(t, p, q) + (H - G2 if u >= .2 else Vector()) * w
        if t.startswith('stump'): return g(t[5:], p, q) if t[5:8] == 'arm' else g('body', p, q)
        return g(t, p, q)
    return f, snap
def fly_field(P):
    g = guy_field(P, 'fly'); return lambda t, p, q: (g(t[5:], p, q) if t[5:8] == 'arm' else g('body', p, q)) if t.startswith('stump') else g(t, p, q)
# --- глаз глубины
C = Vector((0, -.12, .72)); RB = .66
def veins():
    m = bpy.data.materials.new('veins'); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; L = n.links.new; co = node(n, 'TexCoord').outputs['Object']; ns = node(n, 'TexNoise', Scale=3.2, Detail=6); L(co, ns.inputs['Vector']); mx = node(n, 'MixRGB'); mx.inputs[0].default_value = .22; L(co, mx.inputs[1]); L(ns.outputs[1], mx.inputs[2]); mask = None
    for sc, w in ((2.6, .035), (6.5, .03)):
        v = node(n, 'TexVoronoi', Scale=sc); v.feature = 'DISTANCE_TO_EDGE'; L(mx.outputs[0], v.inputs['Vector']); r = node(n, 'MapRange'); r.inputs[1].default_value = 0; r.inputs[2].default_value = w * 2; r.inputs[3].default_value = 1; r.inputs[4].default_value = 0; L(v.outputs[0], r.inputs[0])
        if mask is None: mask = r.outputs[0]
        else: q = node(n, 'Math'); q.operation = 'MAXIMUM'; L(mask, q.inputs[0]); L(r.outputs[0], q.inputs[1]); mask = q.outputs[0]
    ge = node(n, 'SeparateXYZ'); L(co, ge.inputs[0]); fr = node(n, 'MapRange'); fr.inputs[1].default_value = -.95; fr.inputs[2].default_value = -.35; L(ge.outputs[1], fr.inputs[0])   # к краям глаз наливается кровью
    base = node(n, 'MixRGB'); base.inputs[1].default_value = (.62, .50, .33, 1); base.inputs[2].default_value = (.30, .02, .02, 1); L(fr.outputs[0], base.inputs[0]); c2 = node(n, 'MixRGB'); c2.inputs[2].default_value = (.32, .0, .004, 1); L(mask, c2.inputs[0]); L(base.outputs[0], c2.inputs[1]); L(c2.outputs[0], b.inputs['Base Color']); L(c2.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .22; b.inputs['Roughness'].default_value = .08; b.inputs['Coat Weight'].default_value = 1
    bp = node(n, 'Bump', Strength=.35, Distance=.03); L(mask, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); spec_out(n, bp.outputs[0], [.8, .8, .8]); return m
def iris():
    m = bpy.data.materials.new('iris'); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; L = n.links.new; co = node(n, 'TexCoord').outputs['Object']; sp = node(n, 'SeparateXYZ'); L(co, sp.inputs[0]); an = node(n, 'Math'); an.operation = 'ARCTAN2'; L(sp.outputs[0], an.inputs[0]); L(sp.outputs[2], an.inputs[1]); cb = node(n, 'CombineXYZ'); L(an.outputs[0], cb.inputs[0]); ln = node(n, 'VectorMath'); ln.operation = 'LENGTH'; f2 = node(n, 'CombineXYZ'); L(sp.outputs[0], f2.inputs[0]); L(sp.outputs[2], f2.inputs[2]); L(f2.outputs[0], ln.inputs[0]); q = node(n, 'Math'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = .35; L(ln.outputs['Value'], q.inputs[0]); L(q.outputs[0], cb.inputs[1])
    ns = node(n, 'TexNoise', Scale=11, Detail=5); L(cb.outputs[0], ns.inputs['Vector']); fib = node(n, 'ValToRGB'); e = fib.color_ramp.elements; e[0].position = .36; e[1].position = .64; e[0].color = (.10, .035, .004, 1); e[1].color = (.95, .62, .16, 1); L(ns.outputs[0], fib.inputs[0]); rm = node(n, 'ValToRGB'); e = rm.color_ramp.elements; e[0].position = .30; e[0].color = (1.0, .35, .1, 1); e[1].position = .98; e[1].color = (.01, .0, .0, 1); k = e.new(.74); k.color = (.9, .85, .8, 1); L(ln.outputs['Value'], rm.inputs[0]); mu = node(n, 'MixRGB'); mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L(fib.outputs[0], mu.inputs[1]); L(rm.outputs[0], mu.inputs[2]); L(mu.outputs[0], b.inputs['Base Color']); L(mu.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .9; b.inputs['Roughness'].default_value = .05; b.inputs['Coat Weight'].default_value = 1; spec_out(n, node(n, 'NewGeometry').outputs['Normal'], [.9, .9, .9]); return m
def lid(up):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, location=C); o = bpy.context.object; o.scale = (RB * 1.1, RB * 1.1, RB * 1.1); me = o.data; import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z * up < -.02], context='VERTS')
    for v in b.verts: v.co += v.normal * .05 * noise.noise(v.co * 5)
    b.to_mesh(me); b.free(); d = o.modifiers.new('s', 'SOLIDIFY'); d.thickness = .09; T('lid%s' % ('U' if up > 0 else 'L')); put(o, OM('3a1218', .14, 0, 1, bump=1, scale=8))
    for i in range(23): a = -1.25 + 2.5 * i / 22; p = C + Vector((sin(a), -cos(a), 0)) * RB * 1.13; ell(tuple(p), (.055, .05, .035 + .012 * (i % 3)), BLOOD())
def abyss():
    g = random.Random(7); fl = OM('160c12', .14, 0, 1, bump=1, scale=5); red = OM('2c0a10', .12, 0, 1, bump=1, scale=9); T('body'); ell((0, .55, .7), (1.35, .6, 1.25), fl)
    for i in range(64): a = 2 * pi * i / 64 + g.uniform(-.05, .05); r = g.uniform(1.02, 1.36); ell((cos(a) * r, .1 + g.uniform(-.1, .25), .7 + sin(a) * r * .93), (g.uniform(.12, .27), .2, g.uniform(.12, .27)), g.choice((fl, fl, red)))
    for i in range(30): a = 2 * pi * i / 30; b = [(cos(a) * 1.3, .1, .7 + sin(a) * 1.2), (cos(a + .1) * 1.02, -.24, .7 + sin(a + .1) * .95), (cos(a + .02) * .8, -.12, .7 + sin(a + .02) * .76)]; tube(b, g.uniform(.03, .06), red, .5)
    T('ball'); ell(tuple(C), RB, veins()); T('iris'); o = ell(tuple(C + Vector((0, -RB * .90, 0))), (.27, .085, .27), iris()); T('pupil'); ell(tuple(C + Vector((0, -RB * .90 - .078, 0))), (.075, .02, .085), HOLE()); T('ball'); ell(tuple(C + Vector((-.16, -RB * .98, .2))), (.045, .012, .06), OM('ffffff', .05, glow=2.5)); lid(1); lid(-1); bone = OM('c4ae7c', .2, 0, .8, bump=.6, scale=12); old = OM('8a7448', .3, 0, .6, bump=.8)
    for row, (n, rr, y, lo, hi) in enumerate(((30, 1.12, -.28, .3, .62), (24, .98, -.38, .2, .42), (20, 1.24, -.12, .4, .75))):
        for i in range(n): a = 2 * pi * (i + g.uniform(-.3, .3)) / n; T('tooth', a / 7); d = Vector((-cos(a), g.uniform(-1.1, -.45), -sin(a))); p = (cos(a) * rr, y, .7 + sin(a) * rr * .93); L = g.uniform(lo, hi); spike(p, d, g.uniform(.045, .075), L, g.choice((bone, bone, old)), 10); ell((p[0], p[1] + .05, p[2]), (.08, .06, .08), red)
    for i in range(15):
        a = 2 * pi * i / 15 + g.uniform(-.15, .15); r = g.uniform(1.27, 1.42); p = Vector((cos(a) * r, -.16, .7 + sin(a) * r * .93)); s = g.uniform(.05, .13); T('mini%d' % (i % 5)); ell(tuple(p), (s * 1.55, s, s * 1.4), red); T('mball%d' % (i % 5)); ell(tuple(p + Vector((0, -s * .7, 0))), s, OM('9a8048', .06, 0, 1, .15, bump=.5, scale=20)); ell(tuple(p + Vector((0, -s * 1.62, 0))), (s * .22, s * .12, s * .6), OM('0a0000', .1, 0, 1, bump=0))
    skin = OM('58504c', .3, 0, .5, bump=1, scale=11)   # длинные пальцы держатся за край
    for i, a in enumerate((-2.75, -2.35, -2.0, -1.68, -1.36, -1.02, -.62, -.25)):
        c, s = cos(a), sin(a); b = [Vector((c * 1.1, .5, .7 + s * 1.0)), Vector((c * 1.95, .1, .7 + s * 1.75)), Vector((c * 1.62, -.95, .72 + s * 1.45)), Vector((c * 1.1, -.62, .72 + s * 1.0))]; T('tent%d' % i); tube(b, .085, skin, .55)
        for t, r in ((.5, .1), (.74, .085)): T('tent%d' % i, t); ell(tuple(along(b, t)), (r, r, r * 1.1), skin)
        T('tent%d' % i, 1); spike(b[3] + Vector((c, .3, s)) * .03, (-c, .25, -s), .045, .2, OM('120a08', .15, 0, 1), 12)
    for i in range(9): a = 2.2 - 1.3 * i / 8; T('drool'); x = cos(a) * 1.0; z = .7 + sin(a) * .85; L = g.uniform(.2, .6); tube([(x, -.72, z), (x + .01, -.74, z - L * .5), (x, -.74, z - L)], .013, OM('c0a8a0', .05, 0, 1, .1, .5, 0), .5)
    T()
def eye_field(clip, i):
    gx = i / 19 * 2 - 1 if clip == 'idle' else 0; k = mixk(i / 7, [(0, 0), (.3, -1), (.62, 1), (1, 1)]) if clip == 'attack' else 0; bl = (.5, 1, .95, .4)[i] if clip == 'hurt' else 0; w = sin(2 * pi * i / 19) if clip == 'idle' else 0
    up = -.52 - .35 * abs(k) + bl * .62; lo = .46 + .3 * abs(k) - bl * .40; M = Vector((0, 0, .7))
    def big(p): return M + (p - M) * (1 + .12 * max(k, 0))
    def look(p): return rot(rot(p, C, 'X', -.05), C, 'Z', gx * .52)
    def f(t, p, q):
        if t in ('ball', 'iris', 'pupil'):
            if t == 'pupil' and k > 0: a = C + Vector((0, -RB * .9, 0)); v = p - a; p = a + Vector((v.x * (1 + 1.6 * k), v.y - .01 * k, v.z * (1 + 1.6 * k)))
            return big(look(p))
        if t == 'lidU': return big(rot(p, C, 'X', up + .03 * w))
        if t == 'lidL': return big(rot(p, C, 'X', lo - .02 * w))
        if t == 'tooth': v = p - M; r = 1 + .13 * max(-k, 0) - .34 * max(k, 0) + .015 * sin((q or 0) * 40 + w * 2); return big(M + Vector((v.x * r, v.y - .35 * max(k, 0), v.z * r)))
        if t.startswith('mball'): n = int(t[-1]); return big(p + Vector((gx * .028, 0, .01 * sin(n * 2))))
        if t.startswith('tent'): n = int(t[-1]); a = .5 * sin(2 * pi * i / 19 + n * 1.3) if clip == 'idle' else 0; e = (q or 0) ** 1.2; v = p - M; return big(p + Vector((-v.x * .05 * a - v.x * .16 * max(k, 0), -.12 * a - .3 * max(k, 0), -v.z * .05 * a - v.z * .16 * max(k, 0))) * e)
        if t == 'drool': return big(p + Vector((.03 * w, -.25 * max(k, 0), 0)))
        return big(p)
    return f
def build(name):
    """Собрать сцену и вернуть функцию номер кадра -> поле движения."""
    night(False); fr = frames()
    if name == 'abyss': abyss(); return lambda k: eye_field(*fr[k])
    if name.startswith('m_'): return mutant(name[2:])
    if name.startswith('x_'):
        b = name[2:]; night(True); oc = R.cone; R.cone = (lambda p, *a, **k: None if 'angler' in b and p[1] < -.6 and p[2] < 1 else oc(p, *a, **k)); JOBS[b](); R.cone = oc
        k = b.replace('boss_', '') 
        if k in MAW: maw(*MAW[k], tag='bell' if k == 'jelly' else 'body', n=11)
        if k in ('catfish', 'jelly', 'bomb', 'octopus', 'angler'): backs(.8)
        T(); (fuzz(120) if b in FUZZY else None); night(False); return lambda i: nfield(Night(*fr[i]), b)
    n = int(name[-1]); fly(); T(); fuzz(90)
    if name.startswith('fly'): maim(n); return lambda i: fly_field(Pose(*fr[i]))
    L = ORDER[5 - n]; maim(n, L); st = [o for o in bpy.data.objects if o.get('t') == 'stump' + L]
    def at(i):
        f, snap = tear_field(i / 31, i, L)
        for o in st: o.hide_render = not snap
        return f
    return at
def go(names, pick):
    fo = setup(40); stage(); S.render.use_persistent_data = True; S.cycles.seed = 3
    for name in names:
        reset(); random.seed(name[2:] if name[:2] in ('x_', 'm_') else 'fly'); T(); at = build(name); T(); parts = rig(); lights(); bpy.ops.object.camera_add(location=(1.1, -8, 1.6) if name != 'abyss' else (0, -8, .9)); c = bpy.context.object; c.data.type = 'ORTHO'; S.camera = c; c.rotation_euler = (Vector((0, 0, .82 if name != 'abyss' else .7)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.ortho_scale = 4.6
        S.render.resolution_x = S.render.resolution_y = 800 if name == 'abyss' else 620 if name[:4] == 'tear' else 460 if 'boss' in name or 'octopus' in name else 380
        for k in range(32):
            if pick and k not in pick: continue
            f = at(k)
            for q in (parts if name[:2] == 'm_' else ()): apply([q], f(q[0]))
            if name[:2] != 'm_': apply(parts, f)
            if 1: shoot(fo, f'{OUT}/{name}_{k:02d}')
        print('ГОТОВ', name, flush=True)
if __name__ == '__main__':
    a = R.A[1:]; pick = [int(x) for x in a.pop(0)[1:].split(',')] if a[0].startswith('=') else None; go(a, pick)
