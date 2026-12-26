# blender -b --factory-startup -P render.py -- ВЫХОД [имена...] : герои, враги и предметы в виде PNG с прозрачностью
import bpy, sys, math, random
from mathutils import Vector, noise
from math import sin, cos, pi, sqrt
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]; ONLY = A[1:]
S = bpy.context.scene
def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
MATS = {}
def mat(c, rough=.5, metal=0, coat=0, glow=0, alpha=1, bump=.25, scale=9, name=None):
    """Цвет с пятнами и грязью в щелях, поры или плетение, царапины на металле, перелив хитина на краях.
    Рядом с картинкой пишет нормали и блеск (AOV nrm, spec), по ним в игре ложится живой свет."""
    k = (c, rough, metal, coat, glow, alpha, bump, scale)
    if k in MATS: return MATS[k]
    m = bpy.data.materials.new('m'); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; rgb = [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    N = lambda t, **kw: node(n, t, **kw); L = n.links.new
    co = N('TexCoord').outputs['Object']; tex = N('TexNoise', Scale=scale, Detail=8, Roughness=.62); fine = N('TexNoise', Scale=scale * 7, Detail=4); L(co, tex.inputs['Vector']); L(co, fine.inputs['Vector'])
    ramp = N('ValToRGB'); e = ramp.color_ramp.elements; e[0].position = .3; e[1].position = .7; e[0].color = [x * .55 for x in rgb] + [1]; e[1].color = [min(1, x * 1.3 + .012) for x in rgb] + [1]; L(tex.outputs[0], ramp.inputs[0]); col = ramp.outputs[0]
    cloth = rough >= .75 and not metal; bug = coat >= .5 and not metal and not glow and alpha == 1
    if metal > .3: pat = N('TexNoise', Scale=6, Detail=6); mp = N('Mapping'); mp.inputs['Scale'].default_value = (2, 2, 34); mp.inputs['Rotation'].default_value = (.4, .7, .2); L(co, mp.inputs[0]); L(mp.outputs[0], pat.inputs['Vector']); po = pat.outputs[0]
    elif cloth:
        w1 = N('TexWave', Scale=26); w1.bands_direction = 'X'; w2 = N('TexWave', Scale=26); w2.bands_direction = 'Z'; L(co, w1.inputs[0]); L(co, w2.inputs[0]); q = N('Math'); q.operation = 'MAXIMUM'; L(w1.outputs['Fac'], q.inputs[0]); L(w2.outputs['Fac'], q.inputs[1]); po = q.outputs[0]
    else: pat = N('TexVoronoi', Scale=scale * 3.2); L(co, pat.inputs['Vector']); po = pat.outputs['Distance']
    if bug:   # хитин: к краю оттенок уходит в сторону, как у жука
        lw = N('LayerWeight', Blend=.42); hs = N('HueSaturation', Hue=.535, Saturation=1.1, Value=1.9); L(col, hs.inputs['Color']); mx = N('MixRGB'); L(lw.outputs['Facing'], mx.inputs[0]); L(col, mx.inputs[1]); L(hs.outputs[0], mx.inputs[2]); col = mx.outputs[0]
    ao = N('AmbientOcclusion', Distance=.22); ao.samples = 8; pw = N('Math'); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6; L(ao.outputs['AO'], pw.inputs[0]); dk = N('MixRGB'); dk.blend_type = 'MULTIPLY'; dk.inputs[0].default_value = .85; L(col, dk.inputs[1]); L(pw.outputs[0], dk.inputs[2]); L(dk.outputs[0], b.inputs['Base Color'])
    rg = N('MapRange'); rg.inputs[3].default_value = max(.04, rough - .13); rg.inputs[4].default_value = min(1, rough + .17); rg.inputs[1].default_value = .3; rg.inputs[2].default_value = .7; L((fine if metal <= .3 else pat).outputs[0], rg.inputs[0]); L(rg.outputs[0], b.inputs['Roughness'])
    b1 = N('Bump', Strength=min(1, bump * .7 + (.25 if cloth else .05 if bump else 0)), Distance=.035); L(po, b1.inputs['Height']); b2 = N('Bump', Strength=min(1, bump * 1.5), Distance=.06); L(tex.outputs[0], b2.inputs['Height']); L(b1.outputs[0], b2.inputs['Normal']); L(b2.outputs[0], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .06; b.inputs['Alpha'].default_value = alpha
    if cloth: b.inputs['Sheen Weight'].default_value = .5
    if alpha < 1: b.inputs['Transmission Weight'].default_value = .25
    if glow: b.inputs['Emission Color'].default_value = rgb + [1]; b.inputs['Emission Strength'].default_value = glow
    g = 1 - rough * .8 + coat * .3; spec_out(n, b2.outputs[0], [(x ** .45 if metal > .3 else .55) * min(1, g) for x in rgb] if metal > .3 else [.5 * min(1, g)] * 3)
    MATS[k] = m; return m
def node(n, t, **kw):
    o = n.nodes.new('ShaderNode' + t)
    for k, v in kw.items(): o.inputs[k.replace('_', ' ')].default_value = v
    return o
def spec_out(n, nrm, spec):
    v = node(n, 'VectorTransform'); v.vector_type = 'NORMAL'; v.convert_from = 'WORLD'; v.convert_to = 'CAMERA'; n.links.new(nrm, v.inputs[0]); a = n.nodes.new('ShaderNodeOutputAOV'); a.aov_name = 'nrm'
    ma = node(n, 'VectorMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = (.5, .5, -.5); ma.inputs[2].default_value = (.5, .5, .5); n.links.new(v.outputs[0], ma.inputs[0]); n.links.new(ma.outputs[0], a.inputs[0])
    a2 = n.nodes.new('ShaderNodeOutputAOV'); a2.aov_name = 'spec'
    if isinstance(spec, list): a2.inputs[0].default_value = [*spec, 1]
    else: n.links.new(spec, a2.inputs[0])
GOLD = lambda: mat('ff9c1e', .34, .72, .6, .12, bump=.08); BLACK = lambda: mat('0c0a10', .12, 0, 1, bump=0); STEEL = lambda: mat('8a93a0', .3, 1); WHITE = lambda: mat('efe4d0', .5); RED = lambda: mat('c4202c', .6); GUN = lambda: mat('4a5058', .32, .85)
TAG = ['', None]   # часть тела для анимации (anim.py) и место вдоль кривой 0..1
def T(t='', q=None): TAG[:] = [t, q]
def mark(o):
    o['t'] = TAG[0]
    if TAG[1] is not None: o['q'] = TAG[1]
def put(o, m, smooth=True):
    mark(o)
    o.data.materials.append(m)
    if smooth and o.type == 'MESH': o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o
def ell(p, s, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=p, rotation=rot); o = bpy.context.object; o.scale = s if hasattr(s, '__len__') else (s, s, s); return put(o, m)
def cone(p, r1, r2, h, m, rot=(0, 0, 0), v=32, bevel=0):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=h, location=p, rotation=rot); o = bpy.context.object
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return put(o, m, False) if not bevel and v < 12 else put(o, m, bevel > 0 or v > 12)
def box(p, s, m, rot=(0, 0, 0), bevel=.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p, rotation=rot); o = bpy.context.object; o.scale = s; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; return put(o, m, False)
def ring(p, R, r, m, rot=(0, 0, 0), s=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=56, minor_segments=14, location=p, rotation=rot); o = bpy.context.object; o.scale = s; return put(o, m)
def tube(pts, r, m, taper=None):
    c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 5; s = c.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 3; s.resolution_u = 8
    for i, p in enumerate(pts): t = i / max(1, len(pts) - 1); s.points[i].co = (*p, 1); s.points[i].radius = r * (1 + ((taper if taper is not None else 1) - 1) * t)
    o = bpy.data.objects.new('t', c); S.collection.objects.link(o); c.materials.append(m); c.use_fill_caps = True; mark(o); return o
def flat(pts, m, y=0, thick=.03):
    me = bpy.data.meshes.new('f'); me.from_pydata([(x, y, z) for x, z in pts], [], [list(range(len(pts)))]); o = bpy.data.objects.new('f', me); S.collection.objects.link(o); d = o.modifiers.new('s', 'SOLIDIFY'); d.thickness = thick; d.offset = 0; me.materials.append(m); mark(o); return o
def along(pts, t):   # точка на той же кривой, что рисует tube
    n = len(pts); k = [0, 0] + [i / (n - 2) for i in range(n - 1)] + [1, 1]; t = min(max(t, 0), .9999); j = max(i for i in range(2, n) if k[i] <= t); d = [Vector(pts[i + j - 2]) for i in range(3)]
    for r in (1, 2):
        for i in range(2, r - 1, -1): a = (t - k[i + j - 2]) / (k[i + 1 + j - r] - k[i + j - 2]); d[i] = d[i - 1] * (1 - a) + d[i] * a
    return d[2]
def spike(p, d, r, L, m, v=16):   # шип основанием в точке p, остриём по направлению d
    d = Vector(d).normalized(); o = cone(tuple(Vector(p) + d * L / 2), r, .004, L, m, v=v); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o
PUPIL = ('ffd040', 'f0d040', 'ffe060', 'e8a020', 'f0e060', 'e8fff0', 'f0f060', 'ffc030')
# --- части гангстеров
def eyes(z, dx, r, c, y=-.5, glow=.3):
    for s in (-1, 1): ell((s * dx, y, z), (r, r * .75, r * 1.12), mat(c, .12, 0, 1, glow, bump=.5, scale=40)); ell((s * dx - .3 * r, y - r * .66, z + r * .45), r * .17, mat('ffffff', .1, glow=3))
    if c in PUPIL: [ell((s * dx - s * .08 * r, y - r * .6, z), (r * .36, r * .22, r * .5), BLACK()) for s in (-1, 1)]
def shades(z, w=.42, y=-.78):
    for s in (-1, 1): box((s * w * .56, y, z), (w, .08, w * .52), BLACK(), (0, s * .1, 0), .07)
    box((0, y, z + .06), (w * .4, .06, .05), GOLD()); [tube([(s * w * 1.05, y, z + .06), (s * (w * 1.15), y + .5, z + .1)], .025, GOLD()) for s in (-1, 1)]
def chain(z, w=.42, y=-.48, big=False):
    n = 26
    for i in range(n): t = pi * i / (n - 1); ring((cos(t) * w, y - .14 * sin(t), z - sin(t) * .42), .05, .02, GOLD(), (pi / 2 * (i % 2), t, 0))
    cone((0, y - .2, z - .55), .17 if big else .12, .17 if big else .12, .06, GOLD(), (pi / 2, 0, 0), 8); ell((0, y - .24, z - .55), .06, mat('d01c30', .1, 0, 1, .4))
def tube_hat(z, r=.4, y=0):   # тюбетейка: чёрная с белым узором
    cone((0, y, z), r, r * .82, r * .62, mat('14121c', .85), bevel=.05)
    for i in range(12):
        t = i * 2 * pi / 12; ell((cos(t) * r * .93, y + sin(t) * r * .93, z), (.05, .05, .1), WHITE())
    for i in range(4): t = pi / 4 + i * pi / 2; ell((cos(t) * r * .45, y + sin(t) * r * .45, z + r * .31), (.09, .05, .03), WHITE(), (0, 0, t))
def cap(z, c, r=.42, y=0, turn=0):
    ell((0, y, z), (r, r, r * .72), mat(c, .8)); a = -pi / 2 + turn; o = ell((cos(a) * r * 1.1, y + sin(a) * r * 1.1, z - .02), (r * .8, r * .75, .04), mat(c, .7)); ell((0, y - r * .92, z + .12), (.09, .03, .09), GOLD())
def bandana(z, c, r=.5, y=0):
    ell((0, y, z), (r, r, r * .5), mat(c, .8)); ring((0, y, z - .05), r * .97, .05, mat(c, .8)); [ell((r * .75 + .12 * i, y - .2, z - .12 * i), (.16, .05, .07), mat(c, .8), (0, .8, 0)) for i in (1, 2)]
    for i in range(9): t = pi + i * pi / 8; ell((cos(t) * r * .92, y + sin(t) * r * .95, z + .08), .035, WHITE())
def crown(z, r=.4, y=0):
    ring((0, y, z), r, .06, GOLD())
    for i in range(9): t = i * 2 * pi / 9; cone((cos(t) * r, y + sin(t) * r, z + .18), .11, .01, .36, GOLD(), v=16); ell((cos(t) * r, y + sin(t) * r, z + .38), .05, mat('d01c30', .1, 0, 1, .5))
def rifle(p, a=.3, long=False):
    x, y, z = p; L = 1.55 if long else 1.12; d = Vector((cos(a), 0, sin(a))); u = Vector((-sin(a), 0, cos(a))); P = Vector(p); q = lambda t, h, dy=0: tuple(P + d * t + u * h + Vector((0, dy, 0)))
    pl = lambda pts, m, th=.1: flat([(q(*c)[0], q(*c)[2]) for c in pts], m, y, th); wood = mat('7a3a14', .5) if not long else mat('3c5a34', .6)
    box(q(0, .01), (.6, .12, .17), GUN(), (0, -a, 0)); box(q(-.02, .1), (.5, .09, .06), GUN(), (0, -a, 0), .02); tube([q(.2, .03), q(L, .03)], .032, GUN())
    pl([(-.28, .06), (-.28, -.07), (-.74, -.2), (-.78, .02), (-.7, .05)], wood); box(q(.44, .02), (.32, .13, .13), wood, (0, -a, 0)); pl([(-.2, -.06), (-.08, -.06), (-.17, -.34), (-.29, -.31)], GUN(), .08); tube([q(-.06, -.07), q(-.04, -.17), q(.06, -.17), q(.08, -.07)], .014, GUN())
    if long: tube([q(-.24, .22), q(.32, .22)], .06, GUN()); [ell(q(t, .22), (.075, .075, .075), GUN()) for t in (-.24, .32)]; [box(q(t, .14), (.05, .06, .1), GUN(), (0, -a, 0), .01) for t in (-.1, .18)]; ell(q(.37, .22), (.03, .06, .06), mat('50c8ff', .1, 0, 1, 1.5)); box(q(.1, -.12), (.17, .08, .14), GUN(), (0, -a, 0)); tube([q(L - .02, .03), q(L + .12, .03)], .05, GUN())
    else: pl([(.1, -.07), (.24, -.07), (.29, -.25), (.42, -.42), (.3, -.5), (.16, -.31)], GUN(), .075); tube([q(.28, .1), q(.78, .1)], .024, GUN()); pl([(.88, .03), (.96, .03), (.94, .17), (.9, .17)], GUN(), .04); tube([q(L - .02, .03), q(L + .07, .03)], .045, GUN())
def guy(c, belly=None, head=.52, body=(.52, .42, .72), limbs='', eye='b01818', eyer=.26, arms=2, pose=0, wings=None, coat=.6, ant=True, bz=.2, dx=.3, legs=True):
    m = mat(c, .35, .1, coat); l = mat(limbs or c, .4, 0, .5); hz = 1.35
    T('body'); ell((0, 0, .45 + bz), body, m)
    for i in range(4): ring((0, -.02, .1 + bz + i * .24), body[0] * (.8 + .2 * sin(i * 1.05 + .3)), .03, mat(belly or c, .5), s=(1, body[1] / body[0], 1))
    T('head'); ell((0, -.05, hz), (head, head * .85, head * .86), m); eyes(hz + .1, dx, eyer, eye, -.05 - head * .62)
    if legs:
        for s in (-1, 1): T('leg%d' % s); tube([(s * .25, 0, -.05 + bz), (s * .5, -.1, -.35), (s * .38, -.05, -.85)], .09, l, .5); T('shoe%d' % s); ell((s * .42, -.2, -.9), (.15, .25, .1), WHITE()); ell((s * .42, -.22, -.96), (.17, .28, .05), RED())
    for k in range(arms // 2):
        for s in (-1, 1):
            T('arm%d%s' % (s, 'b' * k)); up = pose if s > 0 else 0; z = .85 - k * .38; tube([(s * .42, -.05, z), (s * (.85 + .1 * k), -.2, z - .25 + up * .4), (s * (.72 + .15 * up), -.55, z - .1 + up * .75)], .075, l, .6); ell((s * (.72 + .15 * up), -.58, z - .1 + up * .75), .1, l)
    if ant:
        T('ant')
        for s in (-1, 1): tube([(s * .14, -.2, hz + .4), (s * .35, -.35, hz + .85), (s * .72, -.3, hz + 1.0)], .03, l, .4)
    if wings:
        w = mat(wings, .15, 0, 1, .15, .42, .6, 5)
        for s in (-1, 1): T('wing%d' % s); ell((s * .85, .35, .95), (.8, .03, .33), w, (0, -s * .55, s * .2)); [tube([(s * .3, .3, .7), (s * (.7 + .2 * j), .3, .9 + .12 * j), (s * (1.25 + .05 * j), .3, 1.05 + .22 * j)], .012, l) for j in range(3)]
    T()
def fins(c, x, z, s, m): flat([(x, z), (x + .5 * s, z + .35), (x + .62 * s, z), (x + .5 * s, z - .3)], m)
def stache(z, y, c='15100c'):
    for s in (-1, 1): tube([(0, y, z), (s * .2, y - .04, z - .06), (s * .42, y + .05, z + .08)], .06, mat(c, .8), .15)
# --- персонажи
def fly():
    guy('2c3a4c', '1d5a5a', head=.5, limbs='14161c', eye='c81e22', eyer=.33, arms=4, pose=1, wings='a8e0f0', dx=.32); tube([(0, -.5, 1.12), (0, -.72, .98), (0, -.75, .82)], .07, mat('1a1c22', .4), 1.5); tube_hat(1.88, .36, -.05); chain(.95, .4, -.42, True)
    for i in range(14): a = random.random() * pi; tube([(cos(a) * .45, .05, .55 + sin(a) * .55), (cos(a) * .62, .02, .6 + sin(a) * .72)], .012, BLACK(), .1)
def roach(): guy('7a3414', 'c47a34', body=(.5, .4, .85), eye='1c1210', eyer=.16, arms=2, pose=.3, dx=.24); bandana(1.62, 'b41824', .46); T('gun'); rifle((.3, -.72, .72), .35); T(); [ell((s * .22, .22, .5), (.32, .2, .85), mat('4c1c0a', .2, 0, 1)) for s in (-1, 1)]
def mosquito(): guy('6a5a6c', 'c03040', head=.36, body=(.3, .3, .7), limbs='2c2430', eye='30c070', eyer=.22, arms=4, wings='d8c8e8', dx=.22); tube([(0, -.35, 1.3), (.05, -1.0, 1.0), (.08, -1.4, .55)], .05, STEEL(), .15); cap(1.62, '2050b0', .32)
def wasp(): guy('f0b010', '14100c', head=.42, body=(.42, .38, .75), limbs='1c1610', eye='14100c', eyer=.24, wings='ffe8b0', pose=1); [ring((0, 0, .25 + i * .26), .47 - .04 * abs(i - 1), .075, mat('14100c', .4), s=(1, .9, 1)) for i in range(4)]; shades(1.5, .36, -.62); cone((0, -.05, -.32), .12, .0, .4, BLACK(), (pi, 0, 0)); T('arm1'); held(p_deagle, (.95, -.7, 1.6), .42); T()
def beetle(): guy('1c4a3a', '103028', head=.42, body=(.72, .55, .8), eye='e8a020', eyer=.15, dx=.24, coat=1); [ell((s * .32, .15, .72), (.52, .42, .85), mat('0f6a50', .12, .5, 1), (0, s * .15, 0)) for s in (-1, 1)]; tube([(0, -.4, 1.6), (0, -.75, 1.95), (0, -.7, 2.3)], .11, mat('103028', .2, 0, 1), .2); chain(.95, .5, -.55); T('arm-1'); box((-.72, -.85, .5), (.62, .07, .95), mat('2c4a78', .4, .5), bevel=.12); [box((-.72 + dx, -.88, .5 + dz), (w, .05, h), GOLD(), bevel=.02) for dx, dz, w, h in ((0, .44, .5, .04), (0, -.44, .5, .04), (.28, 0, .04, .8), (-.28, 0, .04, .8))]; cone((-.72, -.92, .55), .15, .15, .05, GOLD(), (pi / 2, 0, 0), 8); T()
def scorpion(crowned=False):
    guy('8a2c1c', 'd06028', head=.44, body=(.55, .42, .62), eye='ffd040', eyer=.14, dx=.2, ant=False, arms=2, pose=.4); m = mat('8a2c1c', .3, 0, .8); pt = [(0, .4, .2), (.62, .6, .45), (1.15, .5, 1.25), (1.0, .3, 2.05), (.5, -.05, 2.3)]
    T('tail'); tube(pt, .2, m, .6)
    for i in range(1, 8): t = i / 8; c = along(pt, t); d = (along(pt, t + .03) - c).normalized(); T('tail', t); o = ring(tuple(c), .2 * (1 - .4 * t), .03, mat('d06028', .3, 0, .6)); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    T('tail', 1); ell(pt[-1], (.17, .17, .16), m); spike((.42, -.1, 2.25), (-.75, -.35, -.65), .1, .42, mat('ffd040', .2, glow=1))
    for s in (-1, 1): T('arm%d' % s); z = .95 if s < 0 else 1.25; ell((s * .85, -.7, z), (.3, .2, .24), mat('b03c20', .3, 0, .8)); [spike((s * .85 + d, -.75, z + .12), (d * .9, 0, 1), .13, .5, mat('b03c20', .3)) for d in (-.15, .15)]
    T(); stache(1.18, -.5); crown(1.82, .3) if crowned else tube_hat(1.8, .34)
    if crowned: chain(.95, .5, -.5, True)
def mantis(crowned=False):
    guy('5c9a2c', 'b8d050', head=.36, body=(.34, .3, .85), eye='f0f060', eyer=.24, dx=.34, arms=0); m = mat('5c9a2c', .35, 0, .7)
    for s in (-1, 1):
        T('arm%d' % s); tube([(s * .3, -.1, 1.0), (s * .95, -.3, .8), (s * .75, -.6, 1.55)], .1, m, .9); tube([(s * .75, -.6, 1.55), (s * .6, -.8, 1.1), (s * .42, -.85, .55)], .11, m, .1); [cone((s * (.68 - .05 * i), -.72 - .03 * i, 1.3 - .17 * i), .03, 0, .16, WHITE(), (0, -s * 1.7, 0), 8) for i in range(4)]
    T()
    if crowned: crown(1.72, .3); chain(1.0, .36, -.36, True); T('arm1'); tube([(.75, -.75, 1.5), (.45, -.95, 1.22)], .05, STEEL()); ell((.4, -.98, 1.18), .13, mat('30343c', .5, .8, bump=1, scale=40)); T()
    else: shades(1.46, .42, -.62); bandana(1.68, '2050b0', .34)
def tick():
    T('body'); ell((0, 0, .4), (.95, .7, .85), mat('8a1c30', .2, 0, 1)); ell((-.35, -.55, .8), (.2, .05, .12), mat('ffb0b8', .1, glow=.5))
    T('head'); ell((0, -.45, 1.05), (.36, .3, .28), mat('3c1018', .4)); eyes(1.12, .17, .11, 'f0e060', -.7); cap(1.35, '181818', .3, -.35, .5)
    for s in (-1, 1):
        for k in range(3): T('foot%d%d' % (s, k)); tube([(s * .6, -.3, .2 + .3 * k), (s * 1.25, -.5, .45 + .35 * k), (s * 1.4, -.6, -.5 + .4 * k)], .07, mat('3c1018', .4), .4)
    T()
def spider(crowned=False, c=''):
    c = c or ('3c2a50' if not crowned else '5a1440'); m = mat(c, .5, 0, .4); T('body'); ell((0, .3, .55), (.8, .75, .75), m); ell((0, -.35, .75), (.5, .42, .42), m); ell((0, -.2, .15), (.3, .1, .3), mat('d02838', .3, glow=.6))
    for i, (x, z, r) in enumerate([(-.2, .85, .15), (.2, .85, .15), (-.42, .95, .09), (.42, .95, .09), (-.1, 1.08, .08), (.1, 1.08, .08)]): ell((x, -.72 + abs(x) * .3, z), r, mat('e02030', .1, 0, 1, 1.2))
    for s in (-1, 1):
        for k in range(4): T('foot%d%d' % (s, k)); a = -.5 + k * .42; tube([(s * .4, -.1, .7), (s * (1.0 + .1 * k), -.2 + .1 * k, 1.2 + a), (s * (1.45 - .06 * k), -.35 + .2 * k, -.2 + a * .9)], .08, m, .35)
        T('fang'); cone((s * .12, -.75, .5), .07, 0, .3, WHITE(), (pi, 0, 0), 12)
    T('body')
    if crowned: crown(1.3, .36, -.2); chain(.6, .42, -.6, True)
    else: T('gun'); rifle((.12, -.95, .38), .2, True); T('body'); bandana(1.15, '20242c', .42, -.25)
    T()
def fin(s, x, z, c):   # боковой плавник: растёт из тела, с лучами и рваным краем
    T('fin%d' % s); m = mat(c, .5); flat([(s * x, z + .22), (s * (x + .55), z + .52), (s * (x + .78), z + .5), (s * (x + .7), z + .26), (s * (x + .88), z + .12), (s * (x + .72), z - .04), (s * (x + .8), z - .24), (s * (x + .5), z - .3), (s * x, z - .2)], m, .2, .07)
    [tube([(s * x, .15, z + h * .4), (s * (x + .74), .15, z + h)], .022, m, .4) for h in (.42, .1, -.2)]
def catfish(crowned=False, c='4a5a50'):
    m = mat(c, .25, 0, 1); T('body'); ell((0, .5, .6), (.95, 1.0, .85), m); ell((0, -.35, .5), (.85, .5, .55), m); T('jaw'); ell((0, -.7, .32), (.66, .22, .2), mat('200c10', .5)); T('body'); [cone((x, -.86, .42), .05, 0, .16, WHITE(), (pi, 0, 0), 10) for x in (-.4, -.24, -.08, .08, .24, .4)]
    eyes(.92, .5, .16, 'ffe060', -.6, .8)
    for s in (-1, 1):
        for k in (0, 1): T('whisk%d%d' % (s, k)); tube([(s * .55, -.7, .5), (s * 1.1, -.9, .55 + .2 * k), (s * 1.45, -.8, -.1 + .7 * k)], .05, m, .15)
        fin(s, .72, .5, '6a5040')
    T('body'); flat([(-.4, 1.2), (-.12, 1.75), (.12, 1.92), (.2, 1.6), (.36, 1.62), (.5, 1.2)], mat('6a5040', .5), .4, .06); [tube([(-.22 + .2 * i, .36, 1.3), (-.02 + .1 * i, .36, 1.7 - .04 * i)], .02, m, .4) for i in range(3)]
    if crowned: crown(1.42, .42); chain(.12, .6, -.75, True)
    else: tube_hat(1.45, .4, -.1)
    T()
def angler(crowned=False):
    m = mat('1c2a44', .4, 0, .6); T('body'); ell((0, .3, .6), (1.0, .95, .95), m); T('jaw'); ell((0, -.45, .35), (.8, .35, .42), mat('3a0812', .4, glow=.15))
    for i in range(9):
        x = -.68 + i * .17; h = .45 + .15 * (i % 2); T('body'); cone((x, -.72 - .12 * cos(x * 1.8), .72 - h * .35), .05, 0, h, WHITE(), (pi, 0, 0), 10)
        if i < 8: T('jaw'); cone((x + .08, -.75 - .1 * cos(x * 1.8), .02 + h * .2), .05, 0, h, WHITE(), v=10)
    T('body'); eyes(1.12, .5, .13, 'e8fff0', -.45, 1.5); T('lure'); tube([(0, 0, 1.5), (.1, -.4, 2.2), (.5, -1.0, 2.15), (.6, -1.1, 1.75)], .05, m, .5); T('lure', 1); ell((.6, -1.12, 1.65), .17, mat('80ffe0', .2, glow=8)); [fin(s, .8, .6, '24406a') for s in (-1, 1)]; T('body')
    if crowned: crown(1.62, .38, .1); chain(-.05, .6, -.75, True)
    T()
def jelly():
    T('bell'); ell((0, 0, 1.15), (.85, .75, .62), mat('c04ae0', .1, 0, 1, .7, .55)); ell((0, 0, 1.15), (.4, .35, .3), mat('ffd0ff', .2, glow=2)); eyes(1.1, .25, .14, '14081c', -.62)
    for i in range(9): T('tent%d' % i); x = -.6 + i * .15; tube([(x, -.2 + .1 * (i % 3), .8), (x * 1.2 + .1, -.2, .2), (x * 1.1 - .12, -.2, -.35), (x * 1.3 + .08, -.2, -.9)], .045, mat('f090ff', .2, glow=.8), .3)
    T('bell'); shades(1.2, .4, -.76); T()
def bomb():
    T('body')
    for i in (-1, 0, 1): cone((i * .4, 0, .5), .22, .22, 1.5, mat('b02020', .5), bevel=.05); [ring((i * .4, 0, z), .225, .03, BLACK()) for z in (.1, .9)]
    box((0, -.3, .55), (.8, .18, .6), GUN()); T('led'); box((0, -.4, .65), (.6, .05, .24), mat('30ff50', .3, glow=3)); T('body'); [box((-.21 + .14 * k, -.4, .38), (.1, .06, .08), WHITE(), bevel=.01) for k in range(4)]; T('wire'); tube([(-.4, 0, 1.25), (-.2, -.3, 1.7), (.2, -.2, 1.6), (.4, 0, 1.25)], .035, mat('f0c020', .5)); tube([(0, 0, 1.25), (.3, -.3, 1.5), (.35, -.4, .8)], .03, mat('2060e0', .5)); T()
def octopus():
    m = mat('a03048', .3, 0, .9); T('body'); ell((0, .2, 1.3), (.8, .7, .9), m); eyes(1.0, .36, .2, 'f0d040', -.45, .6); crown(2.1, .4, .15); chain(.85, .5, -.6, True)
    for i in range(8):
        a = pi * (i + .5) / 8; x = cos(a); pt = [(x * .5, -.2, .65), (x * 1.0, -.5, .15), (x * 1.5, -.5 - .2 * sin(i), -.1 + .5 * (i % 2)), (x * 1.3, -.7, .5 + .4 * (i % 2))]; T('tent%d' % i); tube(pt, .19, m, .15)
        for k in range(5): t = .22 + .15 * k; r = .19 * (1 - .85 * t); T('tent%d' % i, t); ell(tuple(along(pt, t) + Vector((0, -r * .9, -r * .25))), (r * .42, r * .2, r * .42), mat('f0a8a0', .5))
    T()
def abyss():
    m = mat('0c1420', .3, 0, 1); T('body'); ell((0, .5, .6), (1.5, .8, 1.35), m); T('ball'); ell((0, -.2, .75), (.85, .3, .62), mat('e8d8a0', .15, 0, 1, .6, scale=14)); T('iris'); ell((0, -.44, .75), (.34, .1, .52), mat('b01020', .2, glow=1.5)); T('pupil'); ell((0, -.52, .75), (.1, .06, .44), BLACK())
    for i in range(26): T('tooth', i / 26); a = 2 * pi * i / 26; cone((cos(a) * 1.02, -.28, .75 + sin(a) * .8), .07, 0, .4, WHITE(), (0, -a + pi / 2 + pi, 0), 10)
    for i in range(7): T('tent%d' % i); a = pi * i / 6; tube([(cos(a) * 1.1, 0, .7 + sin(a)), (cos(a) * 1.6, -.2, .9 + sin(a) * 1.3), (cos(a + .3) * 1.7, -.4, 1.0 + sin(a + .3) * 1.35)], .13, m, .1)
    T()
# --- предметы
def p_chain(): chain(1.35, .75, 0, True); ell((0, -.2, .4), .01, GOLD()); cone((0, -.1, .45), .38, .38, .12, GOLD(), (pi / 2, 0, 0), 8); ell((0, -.2, .45), .16, mat('d01c30', .1, 0, 1, .4))
def p_mic(): tube([(-.6, 0, -.3), (.2, 0, .8)], .16, GUN(), 1.4); ell((.4, 0, 1.05), .36, mat('c0c8d0', .3, 1, bump=2, scale=45)); ring((.24, 0, .85), .25, .05, GOLD(), (0, .65, 0))
def p_hat(): tube_hat(.6, 1.0)
def p_tea(): ell((0, 0, .5), (.72, .72, .6), mat('1c4cb0', .1, 0, 1)); [ell((cos(a) * .45, -.55, .5 + sin(a) * .3), (.1, .05, .1), WHITE()) for a in [i * pi / 4 for i in range(8)]]; ell((0, -.7, .5), (.13, .04, .13), GOLD()); tube([(.6, 0, .4), (1.0, 0, .6), (1.15, 0, 1.0)], .13, mat('1c4cb0', .1, 0, 1), .6); ring((-.75, 0, .55), .3, .07, GOLD(), (pi / 2, 0, 0)); ell((0, 0, 1.1), (.35, .35, .12), GOLD()); ell((0, 0, 1.28), .1, WHITE())
def p_bread(): ell((0, 0, .6), (1.0, .28, 1.0), mat('d08a34', .6, bump=.6)); ell((0, -.2, .6), (.55, .16, .55), mat('f0c880', .7)); [ell((cos(i * pi / 6) * .75, -.23, .6 + sin(i * pi / 6) * .75), (.13, .1, .13), mat('a85c1c', .6)) for i in range(12)]; [ell((cos(i * 2.4) * .055 * i, -.37, .6 + sin(i * 2.4) * .055 * i), (.03, .02, .045), mat('2a1c10', .6)) for i in range(9)]
def p_melon(): ell((0, 0, .6), (1.05, .7, .72), mat('e8b830', .5, bump=.8, scale=16)); [ring((x, 0, .6), .715 * sqrt(1 - (x / 1.05) ** 2), .02, mat('7a8a28', .6), (0, pi / 2, 0)) for x in (.42, .68)]; tube([(1.0, 0, .7), (1.25, 0, .95)], .05, mat('5a7a28', .7)); ring((-.3, -.6, .6), .4, .05, mat('9aa838', .6), (pi / 2, 0, -.12), (1, 1.15, 1)); ell((-.3, -.58, .6), (.4, .1, .46), mat('ffd890', .3, 0, .6)); ell((-.3, -.62, .6), (.2, .1, .28), mat('f0a840', .4, 0, .6)); [ell((-.3 + cos(i * .9) * .11, -.72, .6 + sin(i * .9) * .17), (.025, .02, .05), WHITE(), (0, i * .9, 0)) for i in range(7)]
def p_cotton(): [ell((x, y, z), r, mat('f6f2ea', .95, bump=1, scale=7)) for x, y, z, r in ((-.35, 0, .75, .45), (.35, 0, .75, .45), (0, -.1, 1.1, .48), (0, -.2, .55, .42))]; [cone((x, -.1, .15), .18, .02, .7, mat('6a4420', .7), (0, a, 0), 8) for x, a in ((-.45, -2.4), (0, pi), (.45, 2.4))]; tube([(0, 0, .1), (.05, 0, -.6)], .06, mat('4c6a28', .7))
def p_pome(): ell((0, 0, .5), (.8, .75, .76), mat('b81c2c', .3, 0, .7)); [cone((cos(i * pi / 3) * .15, sin(i * pi / 3) * .15, 1.35), .09, .01, .32, mat('8a1420', .5), v=8) for i in range(6)]; ell((.2, -.55, .45), (.4, .28, .4), mat('f0c8a0', .5)); ring((.2, -.66, .45), .39, .05, mat('b81c2c', .3, 0, .7), (pi / 2, 0, 0)); [ell((.2 + cos(i * 2.4) * .085 * i ** .5, -.55 - .28 * sqrt(max(.05, 1 - (.085 * i ** .5 / .4) ** 2)), .45 + sin(i * 2.4) * .085 * i ** .5), (.06, .05, .075), mat('e01030', .05, 0, 1, .5), (0, i * 2.4, 0)) for i in range(16)]
def p_ak(): rifle((-.25, 0, .5), .45); 
def p_awp(): rifle((-.35, 0, .4), .5, True)
def _deagle():   # ствол вправо, начало координат в середине рамки
    g = mat('d8a840', .22, 1); b = mat('2a2220', .6); box((.1, 0, .2), (1.5, .27, .27), g, bevel=.05); box((.14, 0, .355), (1.36, .14, .07), g, bevel=.02); box((-.04, 0, .02), (1.2, .22, .13), g, bevel=.03); cone((.855, 0, .2), .075, .075, .03, BLACK(), (0, pi / 2, 0)); ring((.86, 0, .2), .085, .02, g, (0, pi / 2, 0))
    box((-.44, 0, -.36), (.36, .23, .74), b, (0, .2, 0), .06); [box((-.44 - .012 - .02 * k, -.12, -.2 - .12 * k), (.24, .03, .035), mat('4a3c34', .6), (0, .2, 0), .01) for k in range(4)]; ell((-.4, -.12, -.12), (.035, .02, .035), g); box((-.52, 0, -.745), (.38, .24, .06), g, (0, .2, 0), .02)
    tube([(-.22, 0, -.03), (-.2, 0, -.33), (.1, 0, -.36), (.2, 0, -.28), (.2, 0, -.03)], .032, g); tube([(-.03, 0, -.03), (.02, 0, -.14), (-.02, 0, -.23)], .03, b)
    [box((-.58 + .055 * i, -.137, .2), (.022, .02, .2), b, bevel=.005) for i in range(5)]; box((.02, -.135, .27), (.3, .02, .1), b, bevel=.008); box((-.56, 0, .41), (.07, .16, .07), b, bevel=.01); box((.74, 0, .41), (.08, .05, .07), b, bevel=.01); box((-.7, 0, .25), (.12, .07, .16), b, (0, -.5, 0), .02)
def p_deagle(): held(_deagle, (0, 0, .6), .95, (0, -.15, 0))
def p_knife(): flat([(-.1, .3), (.95, 1.35), (1.05, 1.0), (.75, .55), (.1, .1)], STEEL(), 0, .06); tube([(0, 0, .2), (-.7, 0, -.4)], .13, mat('5a2a14', .5)); ell((0, 0, .2), .17, GOLD()); [ell((-.2 - .17 * i, -.12, .03 - .15 * i), .04, GOLD()) for i in range(3)]
def p_armor(): box((0, 0, .5), (1.2, .4, 1.3), mat('34404c', .8), bevel=.14); [box((s * .42, 0, 1.25), (.24, .4, .4), mat('34404c', .8), bevel=.06) for s in (-1, 1)]; [box((-.3 + .6 * (i % 2), -.24, .15 + .4 * (i // 2)), (.45, .12, .3), mat('4a5a68', .8), bevel=.04) for i in range(4)]; ell((0, -.24, .95), (.12, .05, .12), GOLD())
def p_he(): ell((0, 0, .5), (.55, .55, .68), mat('4a6a30', .5)); [ring((0, 0, .2 + .2 * i), .54 - .05 * abs(i - 1.5), .03, mat('2a3c1c', .5)) for i in range(4)]; cone((0, 0, 1.2), .18, .18, .25, STEEL()); tube([(.1, 0, 1.35), (.5, 0, 1.2), (.62, 0, .6)], .05, STEEL()); ring((-.32, 0, 1.25), .17, .03, STEEL(), (pi / 2, 0, 0))
def p_flash():
    b = mat('b8c4d0', .3, .7); cone((0, 0, .5), .34, .34, 1.1, b, bevel=.04); [cone((0, 0, z), .42, .42, .16, mat('5a6470', .35, .8), v=32, bevel=.03) for z in (-.05, 1.05)]; [ell((dx, -.33 - .012 * (dx == 0), .2 + .2 * k), (.065, .03, .065), BLACK()) for k in range(4) for dx in ((-.17, .17) if k % 2 else (0,))]; ring((0, 0, .5), .345, .025, mat('ffd040', .4, glow=.4))
    cone((0, 0, 1.25), .17, .15, .28, STEEL(), bevel=.02); tube([(-.05, 0, 1.42), (.3, 0, 1.42), (.5, 0, 1.2), (.5, 0, .5)], .045, STEEL()); ring((-.36, 0, 1.28), .17, .03, STEEL(), (pi / 2, 0, 0)); tube([(-.2, 0, 1.28), (0, 0, 1.28)], .025, STEEL())
def p_smoke(): cone((0, 0, .3), .32, .32, 1.0, mat('7a8a70', .5, .3), bevel=.05); ring((0, 0, .45), .33, .04, mat('e0e0e0', .5)); [ell((random.uniform(-.5, .6), random.uniform(-.2, .3), .95 + random.random() * .6), random.uniform(.2, .4), mat('c8d0d8', 1, alpha=.75, bump=1, scale=5)) for i in range(12)]
def _molotov():
    g = mat('3a7a3c', .08, 0, 1, .1, .75); cone((0, 0, .15), .4, .4, .8, g, bevel=.08); ell((0, 0, .53), (.4, .4, .3), g); cone((0, 0, .95), .15, .12, .5, g, bevel=.02); ring((0, 0, 1.18), .13, .035, g); box((0, -.36, .15), (.5, .12, .42), mat('f0e0b8', .8), bevel=.03); ell((0, -.44, .15), (.11, .03, .11), RED())
    tube([(0, 0, 1.05), (0, 0, 1.3), (.1, -.02, 1.4), (.2, -.02, 1.36)], .085, WHITE())
    for dx, z, r, h, c in ((.12, 1.42, .23, .75, 'ff5010'), (.02, 1.4, .14, .5, 'ff9020'), (.14, 1.4, .13, .42, 'ffe060')): y = -.05 - .08 * (c != 'ff5010') - .08 * (c == 'ffe060'); m = mat(c, .5, glow=1.6); ell((dx, y, z), (r, r * .8, r), m); o = spike((dx, y, z + r * .3), (.12, 0, 1), r * .95, h, m, 24)
def p_molotov(): held(_molotov, (0, 0, -.1), .82)
def p_samsa(): m = mat('d89038', .5, bump=.8); cone((0, 0, .55), 1.0, .72, .45, m, (pi / 2, 0, 0), 3, .16); [ell((random.uniform(-.35, .35), -.26, .4 + random.uniform(-.1, .45)), (.03, .02, .045), mat('1a120c', .6)) for i in range(18)]
def p_eye(): ell((0, 0, .6), .85, mat('f0e8d0', .1, 0, 1)); ell((0, -.62, .6), (.42, .28, .42), mat('28a090', .1, 0, 1, .5, scale=20)); ell((0, -.85, .6), (.18, .1, .24), BLACK()); [tube([(cos(a) * .82, -.15, .6 + sin(a) * .82), (cos(a) * .6, -.6, .6 + sin(a) * .6)], .02, RED(), .3) for a in [i * .7 for i in range(9)]]
def p_leg():
    m = mat('1a1e28', .3, 0, 1); a = [(-.7, 0, 1.25), (-.15, 0, 1.5), (.12, 0, .6)]; b = [(.1, 0, .62), (.2, 0, .1), (.65, 0, -.25)]; tube(a, .17, m, .7); tube(b, .11, m, .5); ell((.11, 0, .6), .14, m)
    for pt, r, k, ts in ((a, .17, .7, (.12, .24, .36, .48, .6, .72, .84)), (b, .11, .5, (.2, .4, .6, .8))):
        for t in ts: c = along(pt, t); d = along(pt, min(t + .04, 1)) - along(pt, t - .04); n = Vector((-d.z, 0, d.x)).normalized(); n = n if n.x + n.z > 0 else -n; spike(tuple(c + n * r * (1 - (1 - k) * t) * .8), tuple(n + d.normalized() * .5), .028, .24, m, 8)
    for s in (-1, 1): spike((.62, 0, -.23), (1, 0, -.6 + s * .5), .04, .2, m, 8)
    ell((-.75, 0, 1.23), (.12, .18, .18), mat('c01828', .15, 0, 1, .3)); [ell((-.8, 0, .92 - .3 * i), (.055 + .015 * i, .06, .1 + .02 * i), mat('c01828', .15, 0, 1, .3)) for i in range(3)]
def p_car(): m = mat('7a1cb0', .12, .4, 1); box((0, 0, .45), (2.3, .8, .4), m, bevel=.12); box((.1, 0, .82), (1.1, .7, .42), m, bevel=.14); box((.1, -.33, .85), (.95, .1, .25), mat('80d0f0', .05, 0, 1), bevel=.04); [(cone((x, -.4, .2), .28, .28, .16, BLACK(), (pi / 2, 0, 0), bevel=.04), cone((x, -.5, .2), .16, .16, .06, GOLD(), (pi / 2, 0, 0), 10)) for x in (-.72, .75)]; box((0, -.42, .42), (2.2, .04, .05), GOLD()); ell((1.12, -.25, .5), .1, mat('ffffc0', .1, glow=6))
def die(c, pc):   # очки лежат ровно на гранях, на противоположных в сумме семь
    h = .375; box((0, 0, 0), (.75, .75, .75), mat(c, .2, 0, 1), bevel=.1); m = mat(pc, .4); q = .19; P = {1: [(0, 0)], 2: [(-q, -q), (q, q)], 3: [(-q, -q), (0, 0), (q, q)], 4: [(-q, -q), (q, q), (-q, q), (q, -q)], 5: [(-q, -q), (q, q), (-q, q), (q, -q), (0, 0)], 6: [(-q, -q), (-q, 0), (-q, q), (q, -q), (q, 0), (q, q)]}
    for n, ax, s in ((5, 1, -1), (2, 1, 1), (3, 2, 1), (4, 2, -1), (6, 0, -1), (1, 0, 1)):
        for u, v in P[n]: c3 = [u, u, v]; c3[ax] = s * h; c3[(ax + 1) % 3], c3[(ax + 2) % 3] = u, v; r = [.075] * 3; r[ax] = .018; ell(tuple(c3), tuple(r), m)
def p_dice(): held(lambda: die('e8e0d0', '14100c'), (-.42, 0, .3), 1, (.35, .12, .45)); held(lambda: die('c02030', 'fff0e0'), (.45, -.1, .82), 1, (.4, -.2, -.5))
def p_vinyl(): cone((0, 0, .6), 1.0, 1.0, .06, mat('101014', .15, 0, 1, bump=0), (pi / 2, 0, 0), 64); [ring((0, -.035, .6), .45 + .1 * i, .008, mat('3a3a44', .2, .5), (pi / 2, 0, 0)) for i in range(5)]; cone((0, -.05, .6), .33, .33, .04, mat('d09020', .4), (pi / 2, 0, 0)); ell((0, -.08, .6), .05, BLACK())
def p_coin(): [cone((-.1 * (i % 2), 0, -.1 + .16 * i), .7, .7, .13, GOLD(), bevel=.03) for i in range(5)]; cone((.25, -.3, 1.15), .55, .55, .12, GOLD(), (1.25, 0, .3), bevel=.03); ell((.27, -.4, 1.18), (.2, .06, .24), mat('c07818', .3, 1), (0, 0, .3))
def p_heart():
    m = mat('c81830', .15, 0, 1); o = ell((0, 0, .55), 1, m)
    for v in o.data.vertices: x, y, z = v.co; v.co = (x * .85, y * .5, z * .72 + abs(x) ** .85 * .52 - .1)
    for s in (-1, 1): tube([(s * .5, -.42, 1.0), (s * .3, -.52, .7), (s * .34, -.5, .35), (s * .1, -.42, .05)], .022, mat('7a0c20', .2, 0, 1), .3)
    tube([(.05, 0, .85), (.1, 0, 1.35), (.35, 0, 1.6), (.66, 0, 1.42)], .13, m, .85); tube([(-.12, .05, .85), (-.2, .05, 1.3), (-.32, .05, 1.52)], .1, mat('3050b0', .3, 0, 1)); ring((.655, 0, 1.425), .1, .03, m, (0, 2.2, 0))
def p_wing(): w = mat('b0e8f8', .08, 0, 1, .35, .55, .5, 4); ell((.1, 0, .7), (1.15, .03, .5), w, (0, -.6, 0)); [tube([(-.75, -.03, .15), (.1, -.04, .55 + .18 * j), (.9 - .1 * j, -.03, 1.0 + .2 * j)], .025, mat('203848', .4)) for j in range(3)]
def p_skull(): ell((0, 0, .8), (.72, .75, .68), WHITE()); box((0, -.25, .2), (.7, .6, .45), WHITE(), bevel=.12); [ell((s * .28, -.62, .72), (.2, .16, .22), BLACK()) for s in (-1, 1)]; cone((0, -.72, .42), .1, .02, .2, BLACK(), v=8); [box((-.24 + .12 * i, -.55, .12), (.1, .06, .2), GOLD() if i == 1 else WHITE(), bevel=.02) for i in range(5)]; crown(1.4, .5)
def p_plov(): ell((0, 0, .25), (1.1, 1.0, .4), mat('1c4cb0', .1, 0, 1)); ell((0, 0, .5), (.95, .85, .45), mat('e8a840', .7, bump=2, scale=30)); [ell((random.uniform(-.5, .5), -.45 + random.uniform(-.2, .1), .75 + random.uniform(-.1, .15)), (.16, .1, .09), mat('6a3018', .6)) for i in range(7)]; [box((random.uniform(-.6, .6), -.5, .7 + random.uniform(-.1, .2)), (.25, .06, .06), mat('f07010', .6), (0, random.random() * 3, 0), .01) for i in range(12)]; ell((0, -.35, 1.0), (.18, .16, .17), WHITE())
def p_can(): box((0, 0, .5), (.9, .55, 1.3), mat('c03018', .4, .3), bevel=.1); [tube([(-.32, y, 1.1), (-.3, y, 1.38), (.12, y, 1.38), (.14, y, 1.1)], .045, mat('c03018', .4, .3)) for y in (-.12, .12)]; tube([(.34, 0, 1.05), (.36, 0, 1.3), (.5, 0, 1.42)], .09, mat('5a6470', .35, .8), .8); box((0, -.27, .5), (.72, .06, 1.08), mat('d83a20', .4, .3), bevel=.03); [tube([(-.32, -.3, .1 if k else .9), (.32, -.3, .9 if k else .1)], .035, mat('a02410', .4)) for k in (0, 1)]
def p_note(): [ell((x, 0, .1 + .15 * i), (.32, .2, .24), mat('30d0c0', .1, .3, 1, .5), (0, -.4, 0)) for i, x in enumerate((-.5, .5))]; [tube([(x + .27, 0, .15 + .15 * i), (x + .27, 0, 1.3 + .15 * i)], .06, mat('30d0c0', .1, .3, 1, .5)) for i, x in enumerate((-.5, .5))]; box((.27, 0, 1.38), (1.1, .1, .22), mat('30d0c0', .1, .3, 1, .5), (0, -.15, 0))
# --- старшие карты: 16 разных портретов, f<ранг>_<масть>; масти: 0 нон, 1 чай, 2 хлопок, 3 гранат
def held(f, p, s=1, rot=(0, 0, 0)):   # вещь или деталь в руке: сдвиг, размер, поворот
    old = set(bpy.data.objects); f(); e = bpy.data.objects.new('e', None); S.collection.objects.link(e)
    for o in set(bpy.data.objects) - old - {e}: o.parent = o.parent or e
    e.location = p; e.scale = (s, s, s); e.rotation_euler = rot
def beard(c, z=1.02, L=.6, w=.3, y=-.5):
    r = random.Random(3); m = mat(c, .85)
    for i in range(26): a = r.uniform(-1, 1); tube([(a * w, y, z + .05 - abs(a) * .02), (a * w * .9, y - .16, z - L * .5 * (1.1 - abs(a) * .5)), (a * w * .25, y - .1, z - L * (1.15 - abs(a) * .6))], .06, m, .2)
def lady(z=1.45, dx=.3, c='d01838', y=-.36, r=.24):   # ресницы, губы, серьги
    for s in (-1, 1):
        for k in range(5): a = .35 + k * .36; tube([(s * dx + s * cos(a) * r * .9, y - .12, z + sin(a) * r), (s * dx + s * cos(a) * r * 1.75, y - .24, z + sin(a) * r * 1.8 + .05)], .03, BLACK(), .2)
        ell((s * .07, y - .2, z - .42), (.1, .07, .055), mat(c, .15, 0, 1), (0, s * .35, 0)); ring((s * .52, y + .16, z - .4), .1, .028, GOLD(), (pi / 2, 0, 0)); ell((s * .52, y + .14, z - .56), .06, mat(c, .1, 0, 1, .3))
    ell((0, y - .2, z - .47), (.12, .07, .05), mat(c, .15, 0, 1))
def chef(z): cone((0, 0, z), .36, .38, .34, WHITE(), bevel=.03); [ell((cos(i * pi / 3) * .27, sin(i * pi / 3) * .27, z + .32), .26, WHITE()) for i in range(6)]; ell((0, 0, z + .42), .3, WHITE())
def turban(z, c, g=True):
    for i in range(5): ring((0, 0, z + i * .09), .43 - .055 * abs(i - 1.2), .115, mat(c, .85), (.16 * (-1) ** i, .12 * (-1) ** i, 0))
    ell((0, 0, z + .3), (.33, .33, .26), mat(c, .85))
    if g: ell((0, -.5, z + .16), (.11, .06, .14), mat('d01c30', .05, 0, 1, .5)); ring((0, -.5, z + .16), .13, .03, GOLD(), (pi / 2, 0, 0)); tube([(0, -.42, z + .3), (.05, -.4, z + .62), (.2, -.36, z + .78)], .07, WHITE(), .3)
def straw(z): cone((0, 0, z), .95, .3, .24, mat('e0b050', .85), bevel=.02); cone((0, 0, z + .24), .34, .27, .34, mat('e0b050', .85), bevel=.04); ring((0, 0, z + .17), .34, .05, RED())
def fluff(z, r, c='f6f2ea', n=16, k=.2, y=0): [ell((cos(i * 2 * pi / n) * r, y + sin(i * 2 * pi / n) * r * .85, z + .03 * (i % 2)), k, mat(c, .95, bump=1, scale=7)) for i in range(n)]
def apron(c='efe4d0'): ell((0, -.2, .5), (.44, .34, .62), mat(c, .8)); [tube([(s * .3, -.42, .95), (s * .26, -.2, 1.15)], .04, mat(c, .8)) for s in (-1, 1)]
def cup(c='1c4cb0'): cone((0, 0, 0), .16, .3, .3, mat(c, .1, 0, 1), bevel=.02); ell((0, 0, .13), (.25, .25, .03), mat('c07018', .1, 0, 1, .3)); [ell((cos(a) * .24, sin(a) * .24, .02), .045, WHITE()) for a in (-2.4, -1.9, -1.4, -.9)]
def spots(w, c, pts):
    for x, z, r in pts: [ell((s * x, .24, z), (r, .03, r), mat(c, .3, 0, .6, .15)) for s in (-1, 1)]
def f11_0(): guy('8a4418', 'd08a44', eye='1c1210', eyer=.15, dx=.2, arms=2, pose=1); apron(); chef(1.75); stache(1.2, -.5, '2a1608'); held(lambda: (tube([(-.62, 0, 0), (.62, 0, 0)], .15, mat('d8a060', .6)), [tube([(s * .6, 0, 0), (s * .88, 0, 0)], .07, mat('9a5a24', .5)) for s in (-1, 1)]), (.2, -.95, .72), 1, (0, -.75, 0))
def f11_1(): guy('506a9c', '20c0d0', head=.4, body=(.3, .3, .7), limbs='1c2440', eye='30e0a0', eyer=.25, dx=.24, wings='c8e0ff'); tube([(0, -.4, 1.3), (-.05, -.95, 1.0), (-.12, -1.2, .35)], .06, STEEL(), .2); cap(1.66, '18a0b0', .38, turn=.9); rifle((.0, -.75, .55), .85, True)
def f11_2(): guy('86a832', 'd8d070', head=.42, body=(.38, .34, .8), limbs='5c7a20', eye='e07018', eyer=.2, dx=.3, ant=False); ell((0, -.42, 1.12), (.26, .24, .28), mat('9cbc40', .35, 0, .6)); straw(1.68); tube([(-.1, -.62, 1.08), (-.5, -.85, 1.16)], .025, mat('e8d060', .6)); rifle((.05, -.85, .55), .35); [tube([(s * .4, .3, .1), (s * .95, .3, 1.2), (s * 1.0, .2, -.4)], .13, mat('5c7a20', .4, 0, .5), .4) for s in (-1, 1)]
def f11_3():
    guy('3a0c10', 'c02028', head=.5, body=(.36, .32, .7), limbs='1c0608', eye='ff5020', eyer=.17, dx=.25, pose=1); [cone((0, .12 * i - .3, 1.86 - .035 * i * i * .4), .13, .02, .62, mat('ff2030', .5, glow=.3), (-.12 * i + .2, 0, 0)) for i in range(6)]
    [cone((s * .12, -.52, 1.0), .06, .01, .26, WHITE(), (pi, s * .5, 0), 12) for s in (-1, 1)]; tube([(.12, -.5, 1.68), (.3, -.62, 1.4), (.34, -.6, 1.18)], .03, mat('ffb0a0', .5)); held(p_he, (.72, -.8, 1.35), .42); held(p_he, (-.6, -.85, .5), .42, (0, -.3, 0)); chain(.98, .36, -.36)
def f12_0():
    guy('f0b010', '2a1808', head=.48, body=(.46, .4, .7), limbs='1c1008', eye='5a2a10', eyer=.25, wings='ffe8b0', dx=.28); [ring((0, 0, .3 + i * .26), .47, .07, mat('1c1008', .4), s=(1, .9, 1)) for i in range(3)]; lady(); fluff(1.0, .44, 'ffd060', 14, .15)
    m = mat('d02838', .8); ell((0, .1, 1.62), (.53, .5, .36), m); [ell((s * .24 + .2, -.35, 1.95), (.22, .09, .15), m, (0, s * .4, 0)) for s in (-1, 1)]; ell((.2, -.42, 1.94), .08, GOLD()); held(p_bread, (0, -.95, .2), .46)
def f12_1():
    guy('5a48a0', '80c8f0', head=.42, body=(.27, .27, .72), limbs='2a2050', eye='38b0ff', eyer=.24, dx=.26); lady(1.45, .27, 'e02878'); w = mat('1c60e0', .2, 0, 1, .25)
    for s in (-1, 1): ell((s * .75, .35, 1.75), (.62, .04, .8), w, (0, s * .5, 0)); ell((s * .68, .35, .55), (.5, .04, .55), mat('10b0c8', .2, 0, 1, .25), (0, -s * .5, 0)); [ell((s * (.72 + .1 * i), .28, 1.35 + .33 * i), (.13, .03, .16), mat(('ffd040', 'ffffff', 'ff4080')[i], .3, glow=.3)) for i in range(3)]; ell((s * .72, .28, .5), (.18, .03, .2), mat('ffd040', .3, glow=.3))
    tube_hat(1.8, .32); held(cup, (.62, -.85, .85), .9); chain(1.0, .3, -.3)
def f12_2():
    guy('d8ccb8', 'a08c70', head=.44, body=(.4, .36, .7), limbs='8a7660', eye='7048c0', eyer=.26, dx=.28, ant=False); lady(1.45, .29, 'c04870'); fluff(.98, .42); fluff(.84, .55, 'fffaf0', 16, .2)
    for s in (-1, 1): ell((s * .8, .4, .95), (.75, .04, .85), mat('e8dcc0', .8), (0, s * .35, 0)); ell((s * .78, .34, 1.15), (.24, .03, .28), mat('8a6a9c', .7)); ell((s * .78, .31, 1.15), (.11, .03, .14), BLACK()); tube([(s * .15, -.2, 1.7), (s * .4, -.3, 2.1), (s * .75, -.3, 2.25)], .035, mat('8a7660', .5)); [tube([(s * (.2 + .09 * k), -.25, 1.82 + .075 * k), (s * (.12 + .1 * k), -.3, 2.08 + .07 * k)], .02, mat('fffaf0', .8), .4) for k in range(6)]
    ell((0, .12, 1.6), (.48, .45, .36), mat('fffaf0', .8)); [ell((x, -.32, 1.86 + .05 * (x == 0)), .13, mat('f090b0', .8)) for x in (-.24, 0, .24)]; held(p_cotton, (0, -.95, .28), .48)
def f12_3():
    guy('1c1014', '3a1c22', head=.46, body=(.4, .36, .7), limbs='1c1014', eye='f0e8e0', eyer=.23, dx=.26); [ell((s * .26, -.62, 1.46), .1, mat('30a048', .1, 0, 1)) for s in (-1, 1)]; lady(1.45, .27, 'ff1838')
    for s in (-1, 1): ell((s * .58, .3, .85), (.55, .45, .95), mat('e01820', .08, 0, 1), (0, -s * .25, 0)); [ell((s * x, -.1, z), (.13, .06, .15), BLACK()) for x, z in ((.72, 1.2), (.85, .7), (.6, .3))]; ell((s * .42, -.05, 1.35), (.17, .3, .42), mat('120810', .3, 0, .8))
    ell((0, .05, 1.68), (.5, .45, .27), mat('120810', .3, 0, .8)); [ell((.38 + cos(i * 1.26) * .11, -.38, 1.82 + sin(i * 1.26) * .11), .1, mat('ff2040', .5)) for i in range(5)]; ell((.38, -.46, 1.82), .07, GOLD()); held(p_deagle, (.42, -.9, .5), .55, (0, 0, pi)); chain(1.0, .36, -.36, True)
def f13_0():
    guy('5a3010', 'b07828', head=.46, body=(.75, .55, .8), eye='ffc030', eyer=.15, dx=.24, coat=1); tube([(0, -.42, 1.5), (0, -.85, 1.85), (0, -.7, 2.45)], .14, mat('3a1c08', .2, 0, 1), .25); crown(1.78, .36, .08); beard('6a3410', 1.1, .8, .36); held(p_bread, (-.6, -.9, .2), .42); held(lambda: (tube([(0, 0, -.6), (0, 0, .9)], .06, GOLD()), [tube([(0, 0, .5 + .13 * i), (s * .2, 0, .75 + .13 * i)], .07, mat('f0c040', .5), .3) for i in range(4) for s in (-1, 1)]), (.78, -.8, .85), 1, (0, .12, 0))
def f13_1(): held(lambda: catfish(True, '3a5c90'), (0, .2, .55), .92); held(p_tea, (0, -1.0, -.02), .62)
def f13_2():
    held(lambda: spider(True, '6a6478'), (0, 0, .62), .95); beard('f6f2ea', 1.12, 1.05, .3, -.78); [ell((s * .3, -.72, 1.86), (.2, .06, .06), mat('f6f2ea', .95), (0, s * .3, 0)) for s in (-1, 1)]; held(p_cotton, (.68, -1.0, .2), .36); held(p_cotton, (-.68, -1.0, .2), .36)
def f13_3(): scorpion(True); beard('0c080a', 1.12, .5, .28); held(p_pome, (0, -1.0, .12), .46)
def f14_0():
    guy('a86a14', 'ffc040', head=.52, limbs='4a2808', eye='c81e22', eyer=.33, pose=0, wings='ffe0a0', dx=.32); [cone((cos(i * pi / 9) * 1.0, .5, 1.45 + sin(i * pi / 9) * 1.0), .11, 0, .4, GOLD(), (0, pi / 2 - i * pi / 9, 0), 8) for i in range(18)]; ring((0, .5, 1.45), .82, .09, GOLD(), (pi / 2, 0, 0)); tube([(0, -.5, 1.12), (0, -.75, .95)], .08, mat('3a1c08', .4), 1.5); tube_hat(1.88, .36, -.05); held(p_bread, (0, -.95, .15), .5)
def f14_1(): guy('1c3c6c', '3090c0', head=.52, limbs='10182c', eye='c81e22', eyer=.33, pose=1, wings='90d0ff', dx=.32); tube([(0, -.5, 1.12), (0, -.78, .9)], .07, mat('10141c', .4), 1.4); turban(1.72, 'e8f0f4'); [ell((s * .3, -.12, .62), (.3, .36, .66), mat('1c50b8', .8), (0, s * .1, 0)) for s in (-1, 1)]; held(cup, (.72, -.85, 1.62), 1.0); held(p_tea, (-.52, -.95, .22), .42)
def f14_2():
    guy('4c5a48', '8a9a78', head=.52, limbs='20261c', eye='c81e22', eyer=.33, wings='e0f0e8', dx=.32, ant=False); tube([(0, -.5, 1.12), (0, -.75, .95)], .08, mat('1a1c14', .4), 1.5); m = mat('6a4a30', .85); ell((0, .05, 1.76), (.5, .46, .34), m); fluff(1.84, .43, 'f6f2ea', 16, .15); [ell((s * .58, .0, 1.32), (.15, .24, .4), mat('f6f2ea', .95, bump=1, scale=7)) for s in (-1, 1)]; ell((0, -.52, 1.92), (.1, .05, .1), GOLD())
    [ell((0, -.05, z), (.6, .5, .17), mat('4c6a3c', .85)) for z in (.1, .34, .58, .82)]; [box((x, -.62, .5), (.12, .06, .8), mat('c8a050', .7), (0, a, 0)) for x, a in ((-.2, .5), (.2, -.5))]; rifle((-.1, -.95, .35), .5, True)
def f14_3():
    guy('3c1420', 'c02038', head=.52, limbs='14080c', eye='c81e22', eyer=.33, pose=1, wings='ffb0b8', dx=.32); tube([(0, -.5, 1.12), (0, -.75, .95)], .08, mat('14080c', .4), 1.5); bandana(1.72, 'd01828', .47); shades(1.46, .44, -.72); chain(.98, .42, -.44, True); held(p_deagle, (.72, -.9, 1.5), .5, (0, -.9, pi)); held(p_deagle, (-.62, -.9, .6), .5)
def setup(samples=72):
    R = S.render; R.engine = 'CYCLES'; S.cycles.samples = samples; S.cycles.use_denoising = True; R.film_transparent = True; R.image_settings.color_mode = 'RGBA'; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; R.use_persistent_data = False
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try: pr.compute_device_type = t; pr.get_devices(); [setattr(d, 'use', d.type == t) for d in pr.devices]; S.cycles.device = 'GPU'; break
        except Exception: pass
    vl = S.view_layers[0]
    for nm in ('nrm', 'spec'): x = vl.aovs.add(); x.name = nm; x.type = 'COLOR'
    S.use_nodes = True; t = S.node_tree; t.nodes.clear(); rl = t.nodes.new('CompositorNodeRLayers'); co = t.nodes.new('CompositorNodeComposite'); t.links.new(rl.outputs['Image'], co.inputs[0]); fo = t.nodes.new('CompositorNodeOutputFile'); fo.format.file_format = 'OPEN_EXR_MULTILAYER' if False else 'OPEN_EXR'; fo.format.color_depth = '16'; fo.file_slots.clear()
    for nm in ('nrm', 'spec'): fo.file_slots.new(nm); t.links.new(rl.outputs[nm], fo.inputs[nm])
    return fo
def shoot(fo, path):
    """Кадр в path.png и рядом path_nrm.npy, path_spec.npy."""
    import numpy as np, os; S.render.filepath = path + '.png'; fo.base_path = os.path.dirname(path); b = os.path.basename(path)
    for sl in fo.file_slots: sl.path = f'{b}_{sl.path.split("_")[-1]}'
    bpy.ops.render.render(write_still=True)
    for nm in ('nrm', 'spec'):
        f = f'{path}_{nm}0001.exr'; im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); np.save(f'{path}_{nm}.npy', a.reshape(h, w, 4)[::-1, :, :3].astype(np.float16)); bpy.data.images.remove(im); os.remove(f)
def fuzz(n=70, seed=1):   # щетинки по телу
    r = random.Random(seed); m = mat('0a0c12', .4)
    for i in range(n):
        a = r.uniform(0, 2 * pi); u = r.uniform(-.5, .95); c = r.choice(((0, 0, .65, .5, .42, .68), (0, -.05, 1.35, .48, .42, .43))); d = Vector((cos(a) * sqrt(1 - u * u), sin(a) * sqrt(1 - u * u), u)); p = Vector((c[0] + d.x * c[3], c[1] + d.y * c[4], c[2] + d.z * c[5])); L = r.uniform(.09, .2); o = cone(tuple(p + d * L * .4), .011, .001, L, m, v=5); o.rotation_euler = (d + Vector((0, 0, -.35))).to_track_quat('Z', 'Y').to_euler()
JOBS = {'fly': fly, 'roach': roach, 'mosquito': mosquito, 'wasp': wasp, 'beetle': beetle, 'scorpion': scorpion, 'mantis': mantis, 'tick': tick, 'spider': spider, 'catfish': catfish, 'angler': angler, 'jelly': jelly, 'bomb': bomb, 'octopus': octopus, 'abyss': abyss}
JOBS.update({'boss_' + f.__name__: (lambda f=f: f(True)) for f in (scorpion, mantis, spider, catfish, angler)})
JOBS.update({k: v for k, v in list(globals().items()) if (k.startswith('p_') or k[:2] == 'f1') and callable(v)})
def stage():
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; n = w.node_tree; bg = n.nodes['Background']; bg.inputs[1].default_value = 1.25   # отражается вода: сверху свет, полосы бликов, внизу темнота
    tc = n.nodes.new('ShaderNodeTexCoord'); sp = n.nodes.new('ShaderNodeSeparateXYZ'); rp = n.nodes.new('ShaderNodeValToRGB'); n.links.new(tc.outputs['Generated'], sp.inputs[0]); mr = n.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; n.links.new(sp.outputs[2], mr.inputs[0]); n.links.new(mr.outputs[0], rp.inputs[0]); e = rp.color_ramp.elements; e[0].color = (.01, .02, .05, 1); e[1].color = (.75, 1, .95, 1); x = e.new(.55); x.color = (.06, .2, .28, 1); x = e.new(.8); x.color = (.2, .55, .6, 1); n.links.new(rp.outputs[0], bg.inputs[0])
def lights():
    def lamp(p, e, c, size): bpy.ops.object.light_add(type='AREA', location=p); o = bpy.context.object; o.data.energy = e; o.data.color = c; o.data.size = size; o.rotation_euler = (Vector((0, 0, .6)) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    lamp((-3, -4, 4), 900, (1, .84, .6), 1.6); lamp((4, 1.5, 2.5), 900, (.1, .8, .9), 1.5); lamp((-3.5, 2.5, 1), 700, (1, .15, .45), 1.5); lamp((0, -4, -2), 110, (.3, .6, 1), 3)
FUZZY = ('fly', 'roach', 'wasp', 'mosquito', 'beetle', 'f14_0', 'f14_1', 'f14_3', 'f11_0', 'f12_0')
def main():
    fo = setup(); stage()
    for name, f in JOBS.items():
        if ONLY and name not in ONLY: continue
        reset(); random.seed(name); T(); f(); T(); prop = name.startswith('p_')
        if name in FUZZY: fuzz(90 if name == 'fly' else 50)
        lights()
        bpy.ops.object.camera_add(location=(1.1, -8, 1.6) if not prop else (.8, -8, 2.0)); c = bpy.context.object; c.data.type = 'ORTHO'; S.camera = c
        c.rotation_euler = (Vector((0, 0, .72 if not prop else .55)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.ortho_scale = 3.9 if not prop else 2.9
        port = name[:2] == 'f1'
        if port: c.location = (.5, -8, 1.9); c.rotation_euler = (Vector((0, 0, 1.13)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.ortho_scale = 2.9; S.render.resolution_x = 495; S.render.resolution_y = 660; shoot(fo, f'{OUT}/{name}'); continue
        S.render.resolution_x = S.render.resolution_y = 448 if prop else 1024 if name in ('fly', 'abyss') else 768; shoot(fo, f'{OUT}/{name}')
    print('ГОТОВО', len(JOBS))
if __name__ == '__main__': main()
