# blender -b --factory-startup -P anim.py -- ВЫХОД [имена...] : живые персонажи, по 32 кадра: 20 танец на два удара, 8 атака, 4 удар по нему
# Каждая часть тела (метка t из render.py) двигается своим полем: точка -> новая точка. Кривые гнутся по точкам, остальное ездит целиком.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R; from render import *
from mathutils import Matrix
IDLE, ATT, HURT = 20, 8, 4; TAU = 2 * pi
def rot(p, piv, ax, a): return Matrix.Rotation(a, 3, ax) @ (p - Vector(piv)) + Vector(piv)
def mixk(u, ks):   # плавно по ключам [(время, значение)]
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if u <= b: t = (u - a) / (b - a); t = t * t * (3 - 2 * t); return x + (y - x) * t
    return ks[-1][1]
class Pose:
    """drop присед, sway качка, lean наклон к зрителю, k удар (−1 замах, 1 выпад), hurt отдача."""
    def __init__(s, clip, i):
        s.i = i; s.t = i / IDLE if clip == 'idle' else 0; s.ph = TAU * s.t; s.clip = clip; s.k = s.hurt = s.tilt = 0
        s.drop = (.5 + .5 * cos(2 * s.ph)) ** 1.4 if clip == 'idle' else .3; s.sway = sin(s.ph) if clip == 'idle' else 0
        if clip == 'attack': s.k = mixk(i / (ATT - 1), [(0, -.35), (.26, -1), (.5, 1), (.68, .8), (1, 0)])
        if clip == 'hurt': s.hurt = (1, .8, .45, .15)[i]
        s.fly = sin(TAU * (i / 4)) if clip == 'idle' else sin(TAU * i * .37)
def guy_field(P, name):
    def root(p, foot=0):
        w = 1 - foot; p = p + Vector((.11 * P.sway, 0, -.17 * P.drop - .1 * max(-P.k, 0))) * w; p = rot(p, (0, 0, -.9), 'Y', (.08 * P.sway) * w)
        return rot(p, (0, 0, -.9), 'X', (.34 * P.k - .30 * P.hurt) * w)
    def head(p):
        p = rot(p, (0, 0, 1.0), 'X', .13 * P.drop + .25 * P.k - .35 * P.hurt); return root(rot(p, (0, 0, 1.0), 'Y', -.17 * P.sway + .2 * P.hurt + P.tilt))
    def f(t, p, q):
        s = -1 if '-1' in t else 1
        if t.startswith('shoe'): return p + Vector((s * .05 * P.hurt, 0, .06 * max(0, s * P.sway) ** 2))
        if t.startswith('leg'):   # бедро с телом, стопа на полу, колено уходит наружу
            foot = min(1, max(0, (.15 - p.z) / 1.0)); r = root(p, foot); b = 4 * foot * (1 - foot); return r + Vector((s * .16 * P.drop * b, -.12 * P.drop * b, .06 * max(0, s * P.sway) ** 2 * foot))
        if t.startswith('arm'):
            ph = P.ph + (0 if s > 0 else pi) + (1.2 if t.endswith('b') else 0); a = .34 * sin(ph) if P.clip == 'idle' else 0; a += (.75 * max(-P.k, 0) - .25 * max(P.k, 0)) + .7 * P.hurt; piv = (s * .42, -.05, .85)
            p = rot(p, piv, 'Y', -s * a); p = rot(p, piv, 'X', -.55 * max(-P.k, 0) + .5 * max(P.k, 0)); return root(p)
        if t.startswith('wing'): return root(rot(rot(p, (s * .25, .3, .75), 'Y', -s * (.17 * P.fly + .25 * P.hurt)), (s * .25, .3, .75), 'Z', s * .25 * P.fly))
        if t.startswith('ant'): d = max(0, p.z - 1.7); return head(p + Vector((-.22 * P.sway * d + .25 * P.hurt * d, .3 * P.k * d, -.10 * P.drop * d)))
        if t == 'tail':
            a = .10 * sin(P.ph - 1.2) - .3 * max(-P.k, 0) + .6 * max(P.k, 0); w = (q or 0) ** 1.5; p = rot(p, (0, .4, .2), 'X', a * w); return root(rot(p, (.6, .4, .9), 'Y', (-.10 * sin(P.ph - .8) - .3 * max(P.k, 0)) * w))
        if t == 'gun': return root(p + Vector((0, .1 * P.k, .05 * P.sway - .04 * P.drop + .12 * max(P.k, 0))))
        if p.z > 1.22 and abs(p.x) < .75: return head(p)
        if t != 'head' and p.z < 1.22: c = Vector((0, 0, .1)); v = p - c; b = .05 * P.drop; return root(c + Vector((v.x * (1 + b), v.y * (1 + b), v.z * (1 - b))))
        return head(p)
    return f
def beast_field(P, name):
    base = {'jelly': 1.1, 'bomb': -.25}.get(name, -.3)
    def body(p, w=1.0):
        b = .055 * P.drop - .05 * (0 if P.clip != 'idle' else .5); c = Vector((0, .2, base)); v = p - c; p = c + Vector((v.x * (1 + b), v.y * (1 + b), v.z * (1 - b * 1.3)))
        fl = name in ('catfish', 'angler', 'abyss', 'octopus') or 'boss' in name; p = p + Vector((.06 * P.sway, -.25 * P.k, (.05 * cos(P.ph) if fl else -.05 * P.drop) - .08 * P.k + .05 * P.hurt)) * w
        p = rot(p, (0, .2, .4), 'Y', (.07 * P.sway + .16 * P.hurt) * w); p = rot(p, (0, .2, -.2), 'X', (.26 * P.k - .24 * P.hurt) * w); z = 1 + .10 * max(P.k, 0) * w; o = Vector((0, 0, .4)); return o + (p - o) * z
    def f(t, p, q):
        s = -1 if '-1' in t else 1; n = int(t[-1]) if t and t[-1].isdigit() else 0
        if t.startswith('foot'):   # лапы пауков: у тела едут с ним, концы переступают
            w = min(1, max(0, (abs(p.x) - .5) / .85)); st = max(0, sin(P.ph * 1 + n * pi / 2 + (0 if s > 0 else pi))) if P.clip == 'idle' else 0; r = body(p).lerp(p, w); up = (max(-P.k, 0) * .35 + max(P.k, 0) * .55) * (1 if n < 2 else .2)
            return r + Vector((s * .10 * P.hurt * w - s * .06 * st * w, -.4 * max(P.k, 0) * w, (.16 * st + up + .12 * P.hurt) * w))
        if t.startswith('fin'): return body(rot(rot(p, (s * .75, .2, .55), 'Y', -s * (.20 * sin(P.ph * 2 + (0 if s > 0 else .6)) + .35 * P.hurt + .3 * P.k)), (s * .75, .2, .55), 'Z', s * .35 * cos(P.ph * 2)))
        if t.startswith('whisk'): w = max(0, abs(p.x) - .55); return body(p) + Vector((0, 0, .22 * sin(P.ph * 2 - w * 3 + n) * w)) + Vector((s * .1, 0, .3)) * (P.hurt * w)
        if t == 'jaw': return body(p + Vector((0, -.04 * max(P.k, 0), -.05 * P.drop - .20 * max(P.k, 0) - .10 * P.hurt)))
        if t == 'fang': return body(p + Vector((0, -.05 * P.k, -.04 * P.drop - .1 * max(P.k, 0))))
        if t == 'lure': w = (q or 0) ** 1.4; return body(p + Vector((.20 * sin(P.ph - .9) * w, -.2 * P.k * w, .10 * cos(P.ph * 2) * w + .2 * P.k * w)))
        if t == 'head': return body(rot(rot(p, (0, -.3, .9), 'Y', -.16 * P.sway), (0, -.3, .9), 'X', .14 * P.drop + .3 * P.k))
        if t == 'bell':
            b = .16 * (P.drop - .5) - .15 * P.k + .1 * P.hurt; c = Vector((0, 0, 1.15)); v = p - c; return c + Vector((v.x * (1 + b), v.y * (1 + b), v.z * (1 - b))) + Vector((.05 * P.sway, -.1 * P.k, .10 * cos(2 * P.ph - 1) + .05 * P.k))
        if t.startswith('tent'):
            if name == 'jelly': w = max(0, .85 - p.z) / 1.75; return p * 1 + Vector((.16 * sin(P.ph - w * 4 + n * .5) * w + .05 * P.sway, -.5 * max(P.k, 0) * w, .10 * cos(2 * P.ph - 1) * (1 - w * .6) + .25 * max(P.k, 0) * w)) + Vector((p.x * (.25 * P.hurt + .5 * max(P.k, 0)) * w, 0, 0))
            w = (q or 0) ** 1.3; a = P.ph + n * 1.1 - 2.2 * (q or 0); return body(p) + Vector((.14 * sin(a), -.35 * max(P.k, 0), .20 * cos(a) + .4 * max(P.k, 0) - .15 * max(-P.k, 0) + .25 * P.hurt)) * w
        if name == 'bomb' and t == 'wire': return body(p + Vector((.08 * sin(P.ph * 2), 0, 0)) * max(0, p.z - 1.2) * 2)
        if name == 'bomb' and P.clip == 'idle': p = p + Vector((.025 * sin(P.i * 2.5), 0, 0)) * P.drop
        if t == 'gun': return body(p + Vector((0, .1 * P.k, .12 * max(P.k, 0))))
        return body(p)
    return f
GUYS = ('fly', 'roach', 'mosquito', 'wasp', 'beetle', 'scorpion', 'mantis', 'boss_scorpion', 'boss_mantis')
SIZE = {'fly': 620, 'abyss': 520}
def rig():
    """Запомнить покой: у кривых точки, у остальных матрицы и середины."""
    bpy.context.view_layer.update(); out = []
    for o in list(bpy.data.objects):
        if o.type not in ('MESH', 'CURVE'): continue
        t, q, M = o.get('t', ''), o.get('q'), o.matrix_world.copy(); n = len(o.data.splines[0].points) if o.type == 'CURVE' else 0
        if n and o.parent is None: out.append((o, t, None, [(Vector(p.co[:3]), i / max(1, n - 1)) for i, p in enumerate(o.data.splines[0].points)])); continue
        bb = [M @ Vector(c) for c in o.bound_box]; out.append((o, t, (M, sum(bb, Vector()) / 8), q))
    for o, t, r, _ in out:
        if r: o.parent = None; o.matrix_world = r[0]
    return out
def apply(parts, f):
    e = .05
    for o, t, r, q in parts:
        if r is None:
            for k, (p, w) in enumerate(q): o.data.splines[0].points[k].co = (*f(t, p, w), 1)
            o.data.update_tag(); continue
        M, c = r; c2 = f(t, c, q); J = Matrix([(f(t, c + Vector([e * (i == a) for i in range(3)]), q) - c2) / e for a in range(3)]).transposed(); A = J.to_4x4(); A.translation = c2 - J @ c; o.matrix_world = A @ M
def frames(): return [('idle', i) for i in range(IDLE)] + [('attack', i) for i in range(ATT)] + [('hurt', i) for i in range(HURT)]
def go(names, pick=None):
    fo = setup(40); stage(); S.render.use_persistent_data = True; S.cycles.seed = 3
    for name in names:
        reset(); random.seed(name); T(); JOBS[name](); T()
        if name in FUZZY: fuzz(90 if name == 'fly' else 50)
        parts = rig(); lights(); bpy.ops.object.camera_add(location=(1.1, -8, 1.6)); c = bpy.context.object; c.data.type = 'ORTHO'; S.camera = c; c.rotation_euler = (Vector((0, 0, .82)) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.ortho_scale = 4.6
        S.render.resolution_x = S.render.resolution_y = SIZE.get(name, 460 if name.startswith('boss') or name == 'octopus' else 380); fr = frames()
        for k, (clip, i) in enumerate(fr):
            if pick and k not in pick: continue
            apply(parts, (guy_field if name in GUYS else beast_field)(Pose(clip, i), name)); shoot(fo, f'{OUT}/{name}_{k:02d}')
        print('ГОТОВ', name, flush=True)
NAMES = [k for k in JOBS if not k.startswith('p_') and k[:2] != 'f1']
if __name__ == '__main__':
    a = R.A[1:]; pick = [int(x) for x in a.pop(0)[1:].split(',')] if a and a[0].startswith('=') else None; go(a or NAMES, pick)
