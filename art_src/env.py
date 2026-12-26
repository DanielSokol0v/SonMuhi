# blender -b --factory-startup -P env.py -- ВЫХОД ИЗРАЗЦЫ АРТ [имена...] : залы на пяти глубинах, чайхана и меню
import bpy, sys, os, random
A = sys.argv[sys.argv.index('--') + 1:]; OUT, TEX, ART = A[:3]; OWN = A[3:]; sys.argv = sys.argv[:sys.argv.index('--')] + ['--', OUT]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as M
from render import *
ONLY = OWN   # render.py приносит свои A и ONLY
P = {}
def pbr(nm, size=3., tint=(1, 1, 1), rough=1., bump=.6, wet=0., glow=0):
    """Материал из изразцов relief.py: ложится по мировым осям, size метров на повтор. wet: мокрый слой сверху."""
    k = (nm, size, tint, rough, bump, wet, glow)
    if k in P: return P[k]
    m = bpy.data.materials.new(nm); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; L = n.links.new; g = node(n, 'NewGeometry'); mp = node(n, 'Mapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; L(g.outputs['Position'], mp.inputs[0])
    def im(c): i = n.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{TEX}/{c}_{nm}.png', check_existing=True); i.projection = 'BOX'; i.projection_blend = .15; i.image.colorspace_settings.name = 'sRGB' if c == 'c' else 'Non-Color'; L(mp.outputs[0], i.inputs[0]); return i
    big = node(n, 'TexNoise', Scale=.35, Detail=6); L(g.outputs['Position'], big.inputs[0]); mx = node(n, 'MixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[2].default_value = (*tint, 1); L(im('c').outputs[0], mx.inputs[1]); ao = node(n, 'AmbientOcclusion', Distance=1.1); ao.samples = 8; d = node(n, 'MixRGB'); d.blend_type = 'MULTIPLY'; d.inputs[0].default_value = .8; L(mx.outputs[0], d.inputs[1]); L(ao.outputs['Color'], d.inputs[2])
    moss = node(n, 'ValToRGB'); e = moss.color_ramp.elements; e[0].position = .5; e[1].position = .72; e[0].color = (1, 1, 1, 1); e[1].color = (.22, .34, .30, 1); L(big.outputs[0], moss.inputs[0]); d2 = node(n, 'MixRGB'); d2.blend_type = 'MULTIPLY'; d2.inputs[0].default_value = 1; L(d.outputs[0], d2.inputs[1]); L(moss.outputs[0], d2.inputs[2]); L(d2.outputs[0], b.inputs['Base Color'])
    r = node(n, 'Math'); r.operation = 'MULTIPLY'; r.inputs[1].default_value = rough; L(im('r').outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Roughness']); bp = node(n, 'Bump', Strength=bump, Distance=.05 * size / 3); L(im('h').outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    if wet: b.inputs['Coat Weight'].default_value = wet; b.inputs['Coat Roughness'].default_value = .04
    iv = node(n, 'Math'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; L(r.outputs[0], iv.inputs[1]); extra(n, bp.outputs[0], iv.outputs[0]); P[k] = m; return m
def extra(n, nrm, sp):   # блеск в красном, глубина в зелёном
    cb = node(n, 'CombineXYZ'); 
    if hasattr(sp, 'links') or not isinstance(sp, float): n.links.new(sp, cb.inputs[0])
    else: cb.inputs[0].default_value = sp
    c = node(n, 'CameraData'); mr = node(n, 'MapRange'); mr.inputs[1].default_value = 6; mr.inputs[2].default_value = 40; n.links.new(c.outputs['View Z Depth'], mr.inputs[0]); n.links.new(mr.outputs[0], cb.inputs[1]); spec_out(n, nrm, cb.outputs[0])
def pic(path, glow=0, rough=.85):   # картинка по развёртке: ковры, плакаты
    m = bpy.data.materials.new('pic'); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; i = n.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(path, check_existing=True); n.links.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Sheen Weight'].default_value = .4; w = node(n, 'TexNoise', Scale=60); bp = node(n, 'Bump', Strength=.4, Distance=.02); n.links.new(w.outputs[0], bp.inputs['Height']); n.links.new(bp.outputs[0], b.inputs['Normal'])
    if glow: n.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow
    extra(n, bp.outputs[0], .2); return m
def light(p, e, c, size=1., at=None, spot=None):
    bpy.ops.object.light_add(type='SPOT' if spot else 'AREA' if at else 'POINT', location=p); o = bpy.context.object; o.data.energy = e; o.data.color = c
    if spot: o.data.spot_size = spot; o.data.spot_blend = .7; o.data.shadow_soft_size = size
    elif at: o.data.size = size
    else: o.data.shadow_soft_size = size
    o.visible_glossy = False
    if at: o.rotation_euler = (Vector(at) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    return o
def block(x0, x1, y0, y1, z0, z1, m, bevel=.04): return box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), m, bevel=bevel)
def archpts(x, w, z0, h, k=12):   # контур стрельчатой арки снизу слева по кругу
    W = w / 2; R = W * 1.62; s = h - sqrt(R * R - (R - W) ** 2); L = [(x - W, z0), (x - W, s)]
    for i in range(1, k + 1): a = pi - math.acos((R - W) / R) * i / k; L.append((x + R - W + cos(a) * R, s + sin(a) * R))
    r = [(2 * x - q, z) for q, z in L[:-1]][::-1]; return L + r
def shape(outer, holes, y, depth, m, bevel=.03):
    c = bpy.data.curves.new('s', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = depth / 2; c.bevel_depth = bevel; c.bevel_resolution = 2
    for pts in [outer] + holes: s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = True; [setattr(s.points[i], 'co', (q[0], q[1], 0, 1)) for i, q in enumerate(pts)]
    o = bpy.data.objects.new('s', c); S.collection.objects.link(o); o.rotation_euler = (pi / 2, 0, 0); o.location = (0, y, 0); c.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); return bpy.context.object   # изразцы ложатся по осям самого предмета
def outline(pts, y, r, m, closed=False):
    c = bpy.data.curves.new('o', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = closed; [setattr(s.points[i], 'co', (q[0], y, q[1], 1)) for i, q in enumerate(pts)]; o = bpy.data.objects.new('o', c); S.collection.objects.link(o); c.materials.append(m); return o
def arcade(wall, trim, xs, w=2.35, h=4.3, top=7, y=0, depth=1.1, span=16, tile=None):
    shape([(-span, 0), (span, 0), (span, top), (-span, top)], [archpts(x, w, -.0 + .001, h) for x in xs], y + depth / 2, depth, wall)
    for x in xs: outline(archpts(x, w + .16, 0, h + .1), y - .04, .075, trim)
    if tile: [shape([(x - w / 2 - .34, 0.01), (x + w / 2 + .34, 0.01), (x + w / 2 + .34, h + .52), (x - w / 2 - .34, h + .52)], [archpts(x, w + .3, .02, h + .16)], y - .02, .05, tile, .01) for x in xs]
def column(x, y, h, m, r=.24, base=None):   # резная колонна айвана: узкий низ, шар, сталактиты сверху
    base = base or pbr('rock', 2, (2.4, 2.3, 2.1)); cone((x, y, .25), r * 1.9, r * 1.5, .5, base, bevel=.05, v=8); ell((x, y, .78), (r * 1.25, r * 1.25, r * 1.3), m); cone((x, y, h / 2 + .5), r * .82, r * 1.05, h - 1., m, v=16, bevel=.02)
    for i in range(5): ring((x, y, 1.12 + i * (h - 2.2) / 4), r * 1.0, .045, m)
    for k in range(4): cone((x, y, h - .5 + k * .16), r * (1.1 + k * .3), r * (1.35 + k * .3), .17, m, v=8, bevel=.015)
def lantern(x, y, z, c='ffb050', e=60, s=1.):
    g = GOLD(); [tube([(x, y, z + .5 * s), (x, y, z + 6)], .012, g)]; cone((x, y, z + .42 * s), .22 * s, .03 * s, .3 * s, g, v=8); cone((x, y, z - .36 * s), .1 * s, .22 * s, .12 * s, g, v=8); [tube([(x + cos(a) * .2 * s, y + sin(a) * .2 * s, z - .32 * s), (x + cos(a) * .25 * s, y + sin(a) * .25 * s, z), (x + cos(a) * .2 * s, y + sin(a) * .2 * s, z + .3 * s)], .02 * s, g) for a in [i * pi / 4 for i in range(8)]]; ell((x, y, z), (.17 * s, .17 * s, .26 * s), mat(c, .2, glow=5)); light((x, y - .3, z), e, [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], .15)
def crate(x, y, z, s, m, r=0):
    o = box((x, y, z + s / 2), (s, s, s), m, (0, 0, r), .03); f = pbr('planks', 1.3, (.7, .62, .55))
    for a in (-1, 1):
        for u, v, q in ((0, a * .44, (1.03, 1.05, .12)), (a * .44, 0, (.12, 1.05, 1.03))): p = Vector((u * s, 0, v * s)); p.rotate(__import__('mathutils').Euler((0, 0, r))); box((x + p.x, y + p.y, z + s / 2 + p.z), (q[0] * s, q[1] * s, q[2] * s), f, (0, 0, r), .015)
    d = Vector((0, 0, 0)); box((x, y, z + s / 2), (1.25 * s, 1.035 * s, .1 * s), f, (0, .78, r) if not r else (0, 0, r), .015)
def weed(x, y, h, m, seed):
    r = random.Random(seed)
    for i in range(6): a = r.uniform(-.5, .5); pts = [(x + a * .3, y, 0)]; [pts.append((x + a * .3 + sin(j * 1.1 + a * 5) * .13 * j ** .7 + a * .25 * j, y + r.uniform(-.1, .1), h * j / 6)) for j in range(1, 7)]; tube(pts, .045, m, .1)
def put_model(f, x, y, z, s, rot=0):   # вещь или герой из render.py на сцену
    old = set(bpy.data.objects); f(); new = [o for o in bpy.data.objects if o not in old]; e = bpy.data.objects.new('e', None); S.collection.objects.link(e); bpy.context.view_layer.update()
    for o in new: o.parent = e
    e.location = (x, y, z); e.scale = (s,) * 3; e.rotation_euler = (0, 0, rot)
def text(t, x, y, z, s, m, font='C:/Windows/Fonts/impact.ttf', ex=.03, rot=0):
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = s; c.extrude = ex; c.bevel_depth = .008; c.align_x = 'CENTER'; c.font = bpy.data.fonts.load(font, check_existing=True); o = bpy.data.objects.new('t', c); S.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (pi / 2, rot, 0); c.materials.append(m); return o
def carpet(x, y, z, w, h, k):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=40, size=1, location=(x, y, z)); o = bpy.context.object; o.rotation_euler = (pi / 2, 0, 0); o.scale = (w, h, 1)
    for v in o.data.vertices: v.co.z += .07 * sin(v.co.x * 22) * (.6 - v.co.y)
    o.data.materials.append(pic(f'{ART}/ikat{k}.png')); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; tube([(x - w / 2 - .1, y - .03, z + h / 2), (x + w / 2 + .1, y - .03, z + h / 2)], .04, GOLD())
XS = [-6, -3, 0, 3, 6]
def floor(m, y0=-14, y1=9): block(-18, 18, y0, y1, -1, 0, m, .001)
def world(c, e): w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = e
# --- залы
def bg0():   # хауз: аркада мадрасы, по арке на линию
    floor(pbr('girih', 3., (.62, .62, .66), .8, .6, .8)); arcade(pbr('brick', 2.2, (1, .92, .82)), GOLD(), XS, tile=pbr('majolica', 1.6, (1.35, 1.35, 1.3), 1, .5)); [column(x, -.55, 4.9, pbr('carved', 1.1, (1.2, 1.05, .9))) for x in (-7.5, -4.5, -1.5, 1.5, 4.5, 7.5)]
    block(-18, 18, 6, 6.4, 0, 8, pbr('majolica', 3)); [lantern(x, -.1, 3.05, e=28, s=.85) for x in XS]; weedm = mat('1c6a48', .4, 0, .4); [weed(x, y, h, weedm, i) for i, (x, y, h) in enumerate(((-8.6, -2, 3.4), (8.7, -2.4, 3.), (-7.9, -5, 2.2), (8.2, -5.5, 2.4), (-4.4, 1.6, 2), (4.6, 1.7, 2.4)))]
    put_model(p_tea, -8.2, -3.4, .1, .75, .4); put_model(p_melon, 8.1, -3.6, .05, .7); world((.06, .24, .30), .55); light((-2, -5, 12), 2600, (.55, 1, .95), 5, (0, -2, 0)); light((0, 4, 5), 900, (.1, .75, .9), 8, (0, 0, 2)); light((6, -9, 9), 900, (1, .75, .45), 3, (0, 0, 1))
def bg1():   # чайхана на дне: айван, ковры, лавка
    floor(pbr('planks', 2.6, (.42, .36, .36), .45, .7, .7)); block(-18, 18, .8, 1.2, 0, 8, pbr('adobe', 4, (.9, .72, .6))); [column(x, -.7, 4.9, pbr('carved', 1.1, (1.3, 1.05, .85)), .28) for x in (-7.5, -2.5, 2.5, 7.5)]; block(-18, 18, -.9, -.5, 4.5, 4.9, pbr('carved', 1.4))
    [carpet(x, .55, 2.75, 3.6, 3.2, k) for x, k in ((-5, 0), (0, 2), (5, 3))]; block(-9, 9, -.2, .5, .85, 1., pbr('planks', 1.6)); block(-9, 9, .3, .5, 0, .85, pbr('carved', 1.1)); r = random.Random(4)
    for i, f in enumerate((p_bread, p_tea, p_melon, p_pome, p_samsa, p_plov, p_bread, p_melon, p_vinyl, p_tea, p_pome, p_can, p_bread)): put_model(f, -7.6 + i * 1.27, -.05, 1.02, .42, r.uniform(-.4, .4))
    [lantern(x, -1.0, 3.6, c, 70, 1.1) for x, c in ((-5, 'ffa040'), (-1.6, 'ff7030'), (1.6, 'ffb850'), (5, 'ff8038'))]; world((.10, .05, .08), .6); light((0, -8, 9), 1500, (1, .66, .36), 5, (0, 0, 1)); light((-9, -4, 5), 500, (.9, .15, .4), 2, (0, 0, 1)); light((9, -4, 5), 500, (.1, .6, .8), 2, (0, 0, 1))
def bg2():   # затонувший двор: панелька, подъезд, лоурайдер
    floor(pbr('rock', 5, (1.8, 1.8, 2.), .35, .4, 1.)); W = pbr('panelka', 3., (.8, .95, 1.05)); xs = (-6, -3, 3, 6); hole = lambda x, w, z, h: [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)]; shape([(-16, 0), (16, 0), (16, 8), (-16, 8)], [hole(x, 1.7, 1.3, 1.7) for x in xs] + [hole(0, 2.1, .01, 3.)], .3, .6, W); fr = mat('c8d0c8', .5); r = random.Random(3)
    for i, x in enumerate(xs): lit = i in (0, 3); block(x - .85, x + .85, .4, .45, 1.3, 3., mat('ffc060' if lit else '10303c', .1, 0, 1, 1.6 if lit else .15)); [block(x + d - .035, x + d + .035, .22, .32, 1.3, 3, fr) for d in (-.82, 0, .82)]; [block(x - .85, x + .85, .22, .32, z, z + .06, fr) for z in (1.3, 2.4, 2.94)]; block(x - 1., x + 1., -.25, .1, 1.18, 1.28, fr); [tube([(x - .8 + j * .2, -.1, 1.35), (x - .8 + j * .2, -.1, 2.95)], .018, GUN()) for j in range(9)] if i in (1, 2) else None
    door = mat('5a2418', .6, .1); block(-1., -.02, .35, .45, 0, 2.9, door); block(.02, 1., .35, .45, 0, 2.9, door); [ell((s * .15, .3, 1.4), .06, GOLD()) for s in (-1, 1)]; block(-1.8, 1.8, -1.5, .1, 3.25, 3.45, W); [block(s * 1.55 - .1, s * 1.55 + .1, -1.4, -1.2, 0, 3.3, W) for s in (-1, 1)]; ell((0, -1.0, 3.12), (.22, .22, .12), mat('ffd890', .1, glow=9)); light((0, -1.2, 2.9), 160, (1, .72, .35), .1); text('ПОДЪЕЗД 5', 0, -1.56, 3.27, .2, mat('f0d060', .4, glow=1.))
    sun = [('e0a020', 1.25), ('b83020', .9), ('f0d8a0', .5)]; [ell((-4.5 + 0, 0 - .02 * i, 3.95), (R * .5, .05, R * .5), mat(c, .2, 0, 1)) for i, (c, R) in enumerate(sun)]; [cone((-4.5 + cos(a) * .82, -.02, 3.95 + sin(a) * .82), .09, .01, .4, mat('e0a020', .2, 0, 1), (0, pi / 2 - a, 0), 4) for a in [i * pi / 8 for i in range(16)]]
    text('МУХА', 4.55, -.03, 3.6, .95, mat('28e0c8', .4, glow=.9), ex=.004, rot=-.08); text('ДНО\nРЯДОМ', -8.6, -.03, 2.6, .5, mat('e03060', .4, glow=.5), ex=.004); put_model(p_car, 7.9, -2.9, .1, 1.35, -.35); [block(x - .8, x + .8, -1.2, -.8, .42, .5, pbr('planks', 1.4)) for x in (-3., 3.)]; [block(x + d - .06, x + d + .06, -1.15, -.85, 0, .42, GUN()) for x in (-3., 3.) for d in (-.6, .6)]
    for x in (-8.3, 8.8): tube([(x, -3.2, 0), (x, -3.2, 5.4), (x + (1 if x < 0 else -1), -3.2, 5.9)], .07, GUN()); q = x + (1 if x < 0 else -1); ell((q, -3.2, 5.8), (.35, .2, .1), mat('70ffe8', .1, glow=10)); light((q, -3.2, 5.6), 700, (.3, 1, .9), .3, None)
    world((.03, .10, .2), .5); light((-3, -7, 11), 1500, (.35, .65, 1), 4, (0, -1, 0)); light((8, -7, 5), 420, (1, .2, .6), 2, (3, 0, 2))
def bg3():   # точка Б: саман, ящики, жара
    floor(pbr('adobe', 4.5, (.50, .42, .40), .5, .8, .6)); arcade(pbr('adobe', 4., (.85, .74, .66)), pbr('brick', 1.4, (.9, .6, .5)), (-3, 3), 2.6, 4.2); block(-16, 16, 5, 5.4, 0, 8, pbr('adobe', 4, (.7, .3, .25))); pl = pbr('planks', 1.7, (1.15, .95, .7)); [crate(*q) for q in ((-6.3, -.8, 0, 1.5, pl), (-6.1, -.7, 1.5, 1.2, pl), (-7.8, -1.1, 0, 1.3, pl), (6.2, -.8, 0, 1.6, pl), (7.8, -1.6, 0, 1.4, pl), (6.5, -.6, 1.6, 1.1, pl), (-8.6, -4.2, 0, 1.2, pl), (8.8, -4.6, 0, 1.3, pl))]
    red = mat('a00810', .5, glow=.25); ring((0, -.02, 2.3), 1.35, .06, red, (pi / 2, 0, 0)); ring((0, -.02, 2.3), .5, .05, red, (pi / 2, 0, 0)); [ell((cos(a) * .9, -.02, 2.3 + sin(a) * .9), (.33, .02, .12), red, (0, -a, 0)) for a in [i * pi / 4 for i in range(8)]]   # трафарет: солнце с сюзане
    for x, y, c in ((-4.75, -.6, '2a6a58'), (4.7, -.6, 'a83020'), (8.9, -2.9, '2a6a58')): cone((x, y, .6), .4, .4, 1.2, mat(c, .45, .5), bevel=.04); [ring((x, y, z), .405, .03, mat(c, .4, .6)) for z in (.05, .42, .8, 1.17)]
    put_model(p_awp, -7.8, -1.4, 1.42, .5); put_model(p_he, 6.0, -1.0, 2.75 + .1, .3); [lantern(x, .2, 3.1, 'ff6038', 90, .9) for x in (-3, 3)]; [tube([(x, -.2, 5.2), (x + 1.5, -.5, 4.55), (x + 3, -.2, 5.2)], .025, BLACK()) for x in (-8, -5, -2, 1, 4)]
    world((.22, .06, .08), .55); light((-7, -7, 11), 2400, (1, .72, .5), 2, (1, 0, 0)); light((7, -5, 6), 500, (.7, .1, .6), 3, (0, 0, 2)); light((0, 3, 5), 700, (1, .2, .12), 5, (0, 6, 2))
def bg4():   # дно: развалины, рёбра, светящиеся твари
    floor(pbr('rock', 4., (1.1, 1.2, 1.35), .5, 1., .8)); R = pbr('rock', 3.5, (1.2, 1.35, 1.5), .7, 1.); r = random.Random(8); block(-18, 18, 7, 7.5, 0, 9, R); bone = mat('b8b098', .5, bump=.6)
    for i in range(26):
        x = r.uniform(-13, 13); y = r.uniform(1.2, 5.5) if abs(x) < 8 else r.uniform(-7, 4); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1, location=(x, y, r.uniform(-.2, .4))); o = bpy.context.object; sc = Vector((r.uniform(.7, 1.8), r.uniform(.7, 1.4), r.uniform(.8, 3.6) if y > 1 else r.uniform(.6, 1.6))); sd = Vector((i * 7, 3, 1))
        for v in o.data.vertices: d = 1 + .55 * noise.noise(v.co * 1.4 + sd) + .22 * noise.noise(v.co * 4 + sd) + .07 * noise.noise(v.co * 11 + sd); v.co = Vector((v.co.x * sc.x * d, v.co.y * sc.y * d, v.co.z * sc.z * d))
        put(o, R)
    for k in range(6): x = -7.5 + k * 3; [tube([(x + s * .1, .8, 6.2), (x + s * 1.1, .4, 5.), (x + s * 1.35, .2, 2.6), (x + s * .9, -.1, .2)], .16, bone, .35) for s in (-1, 1)]
    tube([(-13, .9, 5.9), (0, .8, 6.3), (13, .9, 5.9)], .3, bone); tl = pbr('majolica', 1.6, (.8, .8, .8)); [cone((x, y, h / 2), .42, .38, h, tl, (a, b, 0), 24, .03) for x, y, h, a, b in ((-4.5, .3, 3.1, 0, .06), (4.4, .4, 2.2, .05, -.1), (8.3, -2.5, 1.4, .1, .1))]; cone((-8.2, -3., .45), .42, .38, 2.8, tl, (0, pi / 2, .5), 24, .03)
    for i in range(16): x = r.choice((-1, 1)) * r.uniform(1.2, 9); y = r.uniform(-.9, .9); h = r.uniform(.5, 1.5); c = r.choice(('30ffd8', '6080ff', 'd050ff')); tube([(x, y, 0), (x + .1, y, h * .6), (x + .25, y - .1, h)], .035, mat('103040', .4), .5); ell((x + .25, y - .12, h), .11, mat(c, .2, glow=7)); (light((x + .25, y - .4, h), 14, [(int(c[j:j + 2], 16) / 255) ** 2.2 for j in (0, 2, 4)], .1) if i % 2 else None)
    for i in range(30): t = i / 29; ring((9.5 - t * 7, -1.5 + t * 1.8, 5.8 - 6 * t + 2.2 * (t - .5) ** 2), .22, .06, mat('6a4a30', .5, .8), (pi / 2 * (i % 2), .6, 0))
    ell((0, 6.4, 2.35), (2.6, .4, 1.5), mat('182a30', .2, 0, 1)); ell((0, 6.05, 2.35), (1.25, .2, 1.3), mat('c8a838', .1, glow=.9, scale=5)); ell((0, 5.85, 2.35), (.22, .1, 1.1), BLACK()); world((.02, .08, .12), 1.); light((-4, -7, 11), 900, (.3, .65, .9), 4, (0, -1, 0)); light((0, 3.5, 3), 260, (.9, .7, .2), 2, (0, 0, 1)); light((8, -6, 4), 260, (.4, .2, .9), 2, (0, 0, 1))
def menu():   # затонувший Регистан
    floor(pbr('girih', 5, (1.3, 1.3, 1.3), 1, .5, .7), -14, 40); br = pbr('brick', 2.4, (1.1, .95, .8)); mj = pbr('majolica', 2.4, (1.4, 1.4, 1.35)); g = GOLD()
    def portal(x, y, w, h, s=1):
        shape([(x - w / 2, 0), (x + w / 2, 0), (x + w / 2, h), (x - w / 2, h)], [archpts(x, w * .62, .001, h * .8)], y, 1.4, br); shape([(x - w * .44, .02), (x + w * .44, .02), (x + w * .44, h * .95), (x - w * .44, h * .95)], [archpts(x, w * .66, .03, h * .83)], y - .75, .1, mj, .01); outline(archpts(x, w * .64, 0, h * .815), y - .82, .1, g); block(x - w / 2, x + w / 2, y + 2.4, y + 2.8, 0, h, mj); shape([(x - w * .31, 0), (x + w * .31, 0), (x + w * .31, h * .8), (x - w * .31, h * .8)], [archpts(x, w * .26, .001, h * .42)], y + 2.2, .3, pbr('girih', 2.4, (1.4, 1.4, 1.4))); outline([(x - w * .47, 0), (x - w * .47, h * .975), (x + w * .47, h * .975), (x + w * .47, 0)], y - .72, .07, g); lantern(x, y + .4, h * .5, e=500, s=1.8)
    def minaret(x, y, h, r=.8):
        cone((x, y, h / 2), r, r * .72, h, br, v=40); [cone((x, y, h * q), r * (1.06 - .3 * q), r * (1.04 - .3 * q), h * .07, mj, v=40) for q in (.12, .32, .52, .72)]; [ring((x, y, h * q), r * (1.05 - .3 * q), .06, g) for q in (.08, .16, .28, .36, .48, .56, .68, .76)]; [cone((x, y, h - .3 + k * .22), r * (.75 + k * .1), r * (.85 + k * .1), .22, mj, v=16) for k in range(4)]; ell((x, y, h + .7), (r * .7, r * .7, r * .9), mj)
    portal(1.5, 9, 10, 11.5); portal(-11, 12, 7.5, 7.5); portal(14, 12, 7.5, 7.5); minaret(-5., 8.6, 13); minaret(8., 8.6, 13); minaret(-16, 14, 11); minaret(19, 14, 11)
    for x, y, R in ((-11, 18, 3.4), (14, 18, 3.4), (1.5, 18, 4.2)): cone((x, y, 8), R * .8, R * .8, 3, mj, v=48); ell((x, y, 10), (R, R, R * 1.15), pbr('majolica', 1.7, (.9, 1.5, 1.5))); [tube([(x + cos(a) * R * 1.0, y + sin(a) * R, 10), (x + cos(a) * R * .75, y + sin(a) * R * .75, 10 + R * .8), (x, y, 10 + R * 1.18)], .1, g) for a in [i * pi / 9 + pi for i in range(10)]]
    [lantern(x, 2 + abs(x) * .1, 1.2, e=200, s=1.3) for x in (-7.5, 10.5)]; [weed(x, y, h, mat('1c6a48', .4, 0, .4), i) for i, (x, y, h) in enumerate(((-8.7, 1, 3), (-6.4, 4, 2.4), (11.5, 3, 3.4), (12.6, .5, 2.6)))]
    world((.05, .20, .26), .6); light((-8, -4, 22), 9000, (1, .86, .6), 6, (1, 9, 3)); light((10, 2, 18), 7000, (.2, .9, .95), 8, (2, 9, 4)); light((0, 26, 10), 6000, (.1, .7, .85), 12, (0, 9, 5)); light((-6, -10, 5), 900, (1, .6, .4), 4, (0, 4, 2))
def main():
    fo = setup(128); S.render.film_transparent = False; S.render.resolution_x, S.render.resolution_y = 1920, 1080; S.cycles.max_bounces = 6
    for nm in ('bg0', 'bg1', 'bg2', 'bg3', 'bg4', 'menu'):
        if ONLY and nm not in ONLY: continue
        reset(); random.seed(nm); [bpy.data.curves.remove(c) for c in list(bpy.data.curves)]; globals()[nm](); c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); S.collection.objects.link(o); S.camera = o; c.sensor_width = 36; f = 1070 / 1280 * 36
        if nm == 'menu': o.location = (0, -13, 2.3); o.rotation_euler = (pi / 2, 0, 0); c.lens = 27; c.shift_y = .09
        else: o.location = (0, -20, 7); o.rotation_euler = (pi / 2, 0, 0); c.lens = f; c.shift_y = -.378
        S.world.light_settings.ao_factor = 1; shoot(fo, f'{OUT}/{nm}'); print('ЗАЛ', nm, flush=True)
if __name__ == '__main__': main()
