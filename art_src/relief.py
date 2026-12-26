"""relief.py ../art ПАПКА_ИЗРАЗЦОВ : карты, рамки, кнопки и изразцы из карт высот.
Каждый рисунок получает имя.png (цвет со светом), n_имя.png (нормали), s_имя.png (блеск)."""
import sys, os, numpy as np
from PIL import Image, ImageFilter
from paint import boxsum, cloud, strokes, tile, hexc, ramp
OUT, TEX = sys.argv[1:3]
def blur(a, r): k = max(1, round(r * .6)); return boxsum(boxsum(boxsum(a, k), k), k)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def grid(h, w): yy, xx = np.mgrid[:h, :w].astype(np.float32); return yy + .5, xx + .5
def rbox(h, w, m, r):  # расстояние до скруглённого прямоугольника с отступом m, внутри минус
    y, x = grid(h, w); a = np.abs(x - w / 2) - (w / 2 - m - r); b = np.abs(y - h / 2) - (h / 2 - m - r); return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r
def cbox(h, w, m, c):  # срезанные углы
    y, x = grid(h, w); a = np.abs(x - w / 2) - (w / 2 - m); b = np.abs(y - h / 2) - (h / 2 - m); return np.maximum(np.maximum(a, b), (a + b + c) / 2 ** .5)
def ridge(d, at, w): return np.sqrt(np.clip(1 - ((d - at) / w) ** 2, 0, 1))   # валик шириной 2w вдоль линии d = at
def normal(h, k=1.):
    gy, gx = np.gradient(h); n = np.dstack([-gx * k, -gy * k, np.ones_like(h)]); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def bake(h, col, metal, gloss, k=1.):
    """Свет сверху слева, тени в углублениях, у металла отражается вода сверху и тёмное дно."""
    n = normal(h, k); L = np.array([-.42, -.62, .66]); d = np.clip(n @ L, 0, 1); ao = np.clip(1 - np.maximum(blur(h, 9) - h, 0) * .11 * k, .35, 1) * np.clip(1 - np.maximum(blur(h, 3) - h, 0) * .16 * k, .5, 1)
    H = L + np.array([0, 0, 1]); H = H / np.linalg.norm(H); s = np.clip(n @ H, 0, 1); r = 2 * n[..., 2:] * n - np.array([0, 0, 1]); H_, W_ = h.shape; yy, xx = grid(H_, W_)
    e = np.clip(.5 - r[..., 1] * .62 - r[..., 0] * .3 + .10 * np.sin(xx * .011 + yy * .017 + r[..., 0] * 5), 0, 1); env = ramp(e, ['120a10', '4a2c1c', 'a87038', 'f2d08c', 'fff8dc', '9fe0dc'])
    body = col * (.34 + .86 * d[..., None]) * ao[..., None] + (s ** 40 * .5 * gloss)[..., None]; met = col * env * 1.32 * ao[..., None] + (s ** 60 * .8)[..., None]; m = metal[..., None]
    return np.clip(body * (1 - m) + met * m, 0, 1), n
def out(name, h, col, metal, gloss, alpha=None, k=1., maps=True, plain=True, to=None):
    c, n = bake(h, col, metal, gloss, k); a = np.ones(h.shape) if alpha is None else alpha; U = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)); to = to or OUT
    if plain: U(np.dstack([c, a])).save(f'{to}/{name}.png')
    if maps:
        U(np.dstack([n[..., 0] * .5 + .5, -n[..., 1] * .5 + .5, n[..., 2] * .5 + .5])).save(f'{to}/n_{name}.png'); m = metal[..., None]; U(np.dstack([np.clip(np.array([1, .78, .42]) * m + (1 - m) * gloss[..., None] * .5, 0, 1), np.clip(.35 + .4 * metal + .3 * gloss, 0, 1)])).save(f'{to}/s_{name}.png')
def girih(h, w, s, ox=0, oy=0):   # восьмиконечная звезда и крест: расстояние до линий узора, 0..1 и номер плитки
    y, x = grid(h, w); u = ((x + ox) / s) % 1 - .5; v = ((y + oy) / s) % 1 - .5; q = np.maximum(np.abs(u), np.abs(v)); d = (np.abs(u) + np.abs(v)) / 2 ** .5; star = np.minimum(q, d) - .27; star2 = np.maximum(q, d) - .30
    return np.abs(np.minimum(star, 1)), star < 0, np.abs(star2)
def vines(h, w, s, seed, th=.1):   # ислими: завитки как линии уровня закрученного поля
    y, x = grid(h, w); u = x / s; v = y / s; a = np.zeros((h, w)); g = np.random.default_rng(seed)
    for i in range(3): p = g.random(4) * 6.28; a += np.sin(u * 2 * np.pi * (1 + i) + p[0] + 1.6 * np.sin(v * 2 * np.pi * (1 + i) + p[1])) * np.cos(v * 2 * np.pi * (1 + i) + p[2] + 1.3 * np.sin(u * 2 * np.pi + p[3])) / (1 + i)
    return np.clip(1 - np.abs(a) / th, 0, 1)
def spiral(h, w, cx, cy, R, turn=2.2, dirn=1, ph=0.):   # завиток с листьями
    y, x = grid(h, w); r = np.hypot(x - cx, y - cy) / R; a = np.arctan2(y - cy, x - cx) * dirn; t = r * turn * 2 * np.pi + a + ph; k = np.abs((t / (2 * np.pi)) % 1 - .5) * 2; line = np.clip(1 - (1 - k) * 2.8, 0, 1) if False else np.clip(1 - k * 3.2, 0, 1); leaf = np.clip(1 - np.abs(((a * 3 + r * 9) / np.pi) % 1 - .5) * 3, 0, 1) * np.clip(1 - np.abs(k - .45) * 4, 0, 1); return np.maximum(line, leaf * .8) * (r < 1)
def mirror4(a): h, w = a.shape; q = a[:(h + 1) // 2, :(w + 1) // 2]; t = np.concatenate([q, q[:, ::-1][:, w % 2:]], 1); return np.concatenate([t, t[::-1][h % 2:]], 0)
GOLD = hexc('f2ab56')
def paper(h, w, seed): f = strokes(h, w, seed); c = cloud(h, w, 120, seed + 3); return f * .22 + cloud(h, w, 9, seed + 5) * .9, ramp(.2 + c * .7, ['fbf0d8', 'f0dfb8', 'd8bd8c'])
def arch(h, w, x0, x1, top, bot):  # стрельчатая арка, внутри минус
    y, x = grid(h, w); cx = (x0 + x1) / 2; W = (x1 - x0) / 2; s = top + W * 1.05; R = W * 1.62; a = np.hypot(np.abs(x - cx) + (R - W), (y - s)) - R; b = np.abs(x - cx) - W; d = np.where(y < s, a, b); return np.maximum(d, y - bot)
SUIT = ['c8741a', '1f4fc0', '2f7a5a', 'c01c34']; DEEP = ['4a1f0a', '0b1a4c', '0a3428', '4c0818']
def cards():
    h, w = 584, 416; d = rbox(h, w, 3, 26); alpha = sm(1, -1, d); inner = rbox(h, w, 36, 12); y, x = grid(h, w)
    ph, pc = paper(h, w, 4); border = sm(1, -1, d) * sm(-1, 1, inner); v = vines(h, w, 104, 3, .34); v = mirror4(v); lines = np.maximum(ridge(d, -5, 5), ridge(inner, 0, 5)); thin = ridge(inner, -13, 2.2)
    cor = np.zeros((h, w))
    for cx, cy, s in ((78, 78, 1), (w - 78, 78, -1), (78, h - 78, -1), (w - 78, h - 78, 1)): cor = np.maximum(cor, spiral(h, w, cx, cy, 34, 1.5, s, .6))
    keep = np.ones((h, w)); keep[:170, :150] = 0; keep[-170:, -150:] = 0; cor *= keep * (inner < -14)
    for i in range(4):
        en = hexc(SUIT[i]); dk = hexc(DEEP[i]); gold = np.clip(np.maximum.reduce([lines, thin, border * v * .9]), 0, 1); m = sm(.25, .5, gold)
        en_c = dk + (en - dk) * (.55 + .6 * cloud(h, w, 60, i))[..., None]; pat, isst, _ = girih(h, w, 58, w % 58 / -2, h % 58 / -2); ink = sm(.035, .012, pat) * (inner < -14)
        # числовая: бумага с едва заметным тиснением
        col = np.where((border > .5)[..., None], en_c, pc * (1 - .16 * ink[..., None] * (1 - en))); col = col * (1 - (cor * .75)[..., None] * (1 - en)); H = lines * 5 + thin * 2 + border * (v * 2.6 - 1) + ph * (inner < 0) - ink * .9 + cor * 1.2 + sm(0, -12, d) * 3
        col = col * (1 - m[..., None]) + GOLD * m[..., None]; out(f'card_n{i}', H, col, m, border * .8 + .05, alpha, 1., i == 0)
        # старшая: арка с шёлком внутри
        A = arch(h, w, 64, w - 64, 92, h - 64); inside = sm(1, -1, A); ik = np.asarray(Image.open(f'{OUT}/ikat{i}.png').convert('RGB').resize((416, 416), Image.LANCZOS)).astype(np.float32) / 255; ik = np.concatenate([ik, ik])[:h]
        rays = .5 + .5 * np.cos(np.arctan2(y - h * .55, x - w / 2) * 22); glow = np.exp(-np.hypot(x - w / 2, (y - h * .45)) / 150); back = dk * .7 + (en - dk) * (glow * (.75 + .35 * rays))[..., None] + .22 * ik * (1 - glow)[..., None] + (glow ** 2 * .25)[..., None] * hexc('ffe0a0')
        ar = np.maximum(ridge(A, 4, 7), ridge(A, 16, 2.5)); sp = np.zeros((h, w))
        for cx, s in ((w - 98, -1),): sp = np.maximum(sp, spiral(h, w, cx, 88, 46, 1.6, s))
        sp = np.maximum(sp, sp[:, ::-1] * 0) * (A > 18) * (inner < -14); g2 = np.maximum.reduce([gold, ar, sp * .9]); m2 = sm(.25, .5, g2); col = np.where((border > .5)[..., None], en_c, pc) * (1 - inside[..., None]) + back * inside[..., None]; H = lines * 5 + thin * 2 + border * (v * 2.6 - 1) + ph * (1 - inside) * (inner < 0) * (1 - m2) + ar * 7 + sp * 2.4 - inside * sm(0, -26, A) * 9 + inside * (1 - m2) * strokes(h, w, 8) * .15 + sm(0, -12, d) * 3
        col = col * (1 - m2[..., None]) + GOLD * m2[..., None]; out(f'card_f{i}', H, col, m2, border * .8 + inside * .35, alpha, 1., i == 0)
    # рубашка: гирих золотом по лазури, в центре открытый глаз
    p, isst, p2 = girih(h, w, 95, 95 / 2 - w / 2, 95 / 2 - h / 2); r = np.hypot(x - w / 2, y - h / 2); med = sm(100, 97, r); L = np.maximum(ridge(p, 0, .03), ridge(p2, 0, .022) * .8) * (inner < -6) * (1 - med); ringr = np.maximum(ridge(r, 100, 8), ridge(r, 84, 2.5)); g = np.maximum.reduce([lines, thin, border * v * .9, L, ringr]); m = sm(.25, .5, g)
    col = np.where(isst[..., None], hexc('0d6070'), hexc('701430')) * (.6 + .7 * cloud(h, w, 40, 8))[..., None]; col = np.where((border > .5)[..., None], hexc('0a1530'), col); ey = np.hypot((x - w / 2), (y - h / 2)); lid = np.abs(y - h / 2) - 62 * np.sqrt(np.clip(1 - ((x - w / 2) / 80) ** 2, 0, 1)); white = sm(1, -1, lid) * (np.abs(x - w / 2) < 80)
    ang = np.arctan2(y - h / 2, x - w / 2); iris = ramp(np.clip(ey / 46 + .18 * np.sin(ang * 26) * (ey / 46), 0, 1), ['061018', '0a5a60', '38d0b0', '0c3c4c']); eye = np.where((ey < 46)[..., None], iris, hexc('efe2cc') * (1 - .3 * sm(40, 80, ey))[..., None]); eye[ey < 17] = hexc('020306'); eye[np.hypot(x - w / 2 + 16, y - h / 2 + 18) < 9] = 1
    lidr = ridge(lid, 0, 4) * (np.abs(x - w / 2) < 82); col = np.where((med > .5)[..., None], hexc('060a14'), col); col = col * (1 - white[..., None]) + eye * white[..., None]; g = np.maximum(g, lidr); m = sm(.25, .5, g); col = col * (1 - m[..., None]) + GOLD * m[..., None]
    H = lines * 5 + thin * 2 + border * v * 2.6 + L * 5 + ringr * 7 + lidr * 4 + white * np.sqrt(np.clip(1 - (ey / 84) ** 2, 0, 1)) * 26 + sm(0, -12, d) * 3; out('back', H, col, m, .5 + .5 * white, alpha)
def wood(h, w, seed, a='2a1710', b='150a0c', cc='3c2216'):
    y, x = grid(h, w); q = cloud(h, w, 150, seed); g = np.sin((y + q * 60) * .32 + 5 * cloud(h, w, 60, seed + 1)) * .5 + .5; f = strokes(h, w, seed); n = np.random.default_rng(seed).random((h, 1)); fine = blur(np.random.default_rng(seed).random((h, w)) * 1., .1); fine = np.asarray(Image.fromarray(np.random.default_rng(seed).random((h, w // 16 + 1)).astype(np.float32)).resize((w, h), Image.BICUBIC)); t = np.clip(.55 * g + .45 * fine, 0, 1); return t * 1.6 + fine * 1.2, ramp(t, [b, a, cc])
def ui():
    # панель: резной орех в латуни. Кромка 48 точек при масштабе 0,5
    n = 384; d = cbox(n, n, 4, 30); H, C = wood(256, 256, 6); fx = lambda a: 1 - np.abs(np.linspace(-1, 1, 256)); mixx = lambda a: a * fx(a)[(None, slice(None)) + (None,) * (a.ndim - 2)] + np.roll(a, 128, 1) * (1 - fx(a))[(None, slice(None)) + (None,) * (a.ndim - 2)]; mixy = lambda a: a * fx(a)[(slice(None), None) + (None,) * (a.ndim - 2)] + np.roll(a, 128, 0) * (1 - fx(a))[(slice(None), None) + (None,) * (a.ndim - 2)]; J = (np.arange(n) - 64) % 256; H, C = [mixy(mixx(q))[J][:, J] for q in (H, C)]; p, isst, p2 = girih(n, n, 128, -64, -64); carve = sm(.05, .02, p) * (d < -34); H = H - carve * 3.2 + isst * (d < -34) * .8; C = C * (1 - .45 * carve[..., None]); fr = np.maximum(ridge(d, -8, 8), ridge(d, -26, 3)); m = sm(.2, .45, fr); band = (d > -26) & (d < -14); v = mirror4(vines(n, n, 96, 5, .3)) * band; m = np.maximum(m, sm(.3, .6, v) * .9); C = np.where(band[..., None], hexc('0b2a3c'), C); y, x = grid(n, n)
    for cx, cy in ((34, 34), (n - 34, 34), (34, n - 34), (n - 34, n - 34)): r = np.hypot(x - cx, y - cy); a = np.arctan2(y - cy, x - cx); ro = np.clip(1 - r / (15 + 4 * np.abs(np.cos(a * 4))), 0, 1); fr = np.maximum(fr, np.sqrt(ro) * 1.3); m = np.maximum(m, sm(0, .1, ro))
    out('panel', H * .9 * (1 - m) + fr * 7 + v * 2.5 + sm(0, -8, d) * 2, C * (1 - m[..., None]) + GOLD * m[..., None], m, .25 + 0 * d, sm(1, -1, d) * .97)
    # кнопка: выпуклая глазурь (серая, красится в игре) и золотая оправа отдельным слоем
    h, w = 160, 320; d = cbox(h, w, 6, 34); fr = np.maximum(ridge(d, -8, 8), ridge(d, -21, 2.2) * .8); m = sm(.15, .4, fr); en = sm(-13, -17, d); dome = np.sqrt(np.clip(1 - sm(-46, -14, d) * .9, 0, 1)); cr = cloud(h, w, 40, 3); H = dome * 12 + cr * 1.4; g = .74 + .22 * cr; out('btn', H, np.dstack([g, g, g]) * en[..., None], 0 * d, en, en)
    out('btn_rim', fr * 8, np.ones((h, w, 3)) * GOLD, np.ones((h, w)), 0 * d, np.maximum(m, sm(1, -1, d) * (d > -10)))
    # гнездо под карту, гнездо под предмет
    for nm, h, w, c in (('slot', 624, 456, 22), ('socket', 256, 256, 22)):
        d = cbox(h, w, 6, c * 1.6); fr = np.maximum(ridge(d, -9, 9), ridge(d, -30, 2.5) * .7); m = sm(.2, .45, fr); H, C = wood(h, w, 9, '10202a', '081018', '183440'); p, isst, _ = girih(h, w, 114 if nm == 'slot' else 122, (57 if nm == 'slot' else 61) - w / 2, (57 if nm == 'slot' else 61) - h / 2); car = sm(.045, .02, p) * (d < -34); H = H * .5 - sm(-10, -44, d) * 13 - car * 2.4; C = C * (1 + .5 * isst[..., None] * (d < -34)[..., None]); out(nm, H * (1 - m) + fr * 8, C * (1 - m[..., None]) + GOLD * m[..., None], m, .5 + 0 * d, sm(1, -1, d) * (1 - .22 * (d < -34)))
    # шкала: латунная трубка со стеклом, жидкость внутри рисует шейдер
    h, w = 80, 400; d = rbox(h, w, 4, 30); fr = ridge(d, -7, 7); y, x = grid(h, w); m = sm(.2, .45, fr); m = np.maximum(m, ((x < 34) | (x > w - 34)) * (d < 0)); knob = ((x < 34) | (x > w - 34)) * np.sqrt(np.clip(1 - ((y - h / 2) / 36) ** 2, 0, 1)); gl = np.exp(-((y - h * .3) / 5) ** 2) * .22 * (d < -12); a = np.maximum(m, gl); out('tube', fr * 8 + knob * 12, GOLD * m[..., None] + (1 - m[..., None]), m, 1 - m, a * sm(1, -1, d))
    # бит: чеканный круг со стрелками, как у компаса
    n = 512; y, x = grid(n, n); r = np.hypot(x - n / 2, y - n / 2); a = np.arctan2(y - n / 2, x - n / 2); fr = np.maximum(ridge(r, 232, 16), ridge(r, 196, 4)); ticks = (np.cos(a * 16) > .93) * sm(200, 204, r) * sm(220, 216, r); pt = np.clip(1 - np.abs(np.sin(a * 4)) * 5, 0, 1) * sm(196, 200, r) * sm(222, 214, r); fr = np.maximum.reduce([fr, ticks * .7, pt]); m = sm(.2, .4, fr); band = sm(192, 196, r) * sm(226, 222, r); out('dial', fr * 10, np.where((m > .5)[..., None], GOLD, hexc('0a1c2c')), m, .5 + 0 * r, np.maximum(m, band * .85) * (r < 250))
    # жетон атаки
    h, w = 72, 176; d = cbox(h, w, 4, 24); fr = ridge(d, -6, 6); m = sm(.2, .45, fr); H, C = wood(h, w, 2, '1a0d14', '0c060c', '2a1420'); out('badge', H * .4 * (1 - m) + fr * 6, C * (1 - m[..., None]) + GOLD * m[..., None], m, .4 + 0 * d, sm(1, -1, d))
    from PIL import ImageDraw, ImageFont   # заглавие: литые золотые буквы с икатом внутри
    h, w = 300, 1240; im = Image.new('L', (w, h)); ImageDraw.Draw(im).text((w / 2, h / 2), 'СОН МУХИ', font=ImageFont.truetype('C:/Windows/Fonts/impact.ttf', 236), fill=255, anchor='mm'); t = np.asarray(im).astype(np.float32) / 255; inn = np.asarray(im.filter(ImageFilter.MinFilter(19))).astype(np.float32) / 255; wide = np.asarray(im.filter(ImageFilter.MaxFilter(9))).astype(np.float32) / 255
    face = blur(inn, 1.2); H = blur(wide, 5) * 26 - blur(inn, 2) * 9 + strokes(h, w, 3) * .5 * face; ik = np.concatenate([np.asarray(Image.open(f'{OUT}/ikat{i}.png').convert('RGB')).astype(np.float32) / 255 for i in (0, 2, 4, 1, 3)], 1)[:, :w]; ik = np.concatenate([ik, ik])[60:60 + h]; m = np.clip(1 - face, 0, 1); yy = grid(h, w)[0]; C = (ramp(np.clip((yy - 45) / 210, 0, 1), ['ffe9a0', 'ff9a34', 'd8203c', '8c1050']) * .8 + ik * .3) * face[..., None] + GOLD * m[..., None]; out('title', H, C, m, face * .8, np.clip(blur(wide, 1), 0, 1))
def tiles():   # бесшовные материалы для Blender: цвет c_, нормали n_, шероховатость r_
    def put(nm, H, C, R, k=1.): U = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)); H3 = np.tile(H, (3, 3)); n = normal(H3, k); q = H.shape[0]; n = n[q:2 * q, q:2 * q]; U(C).save(f'{TEX}/c_{nm}.png'); U(np.dstack([n[..., 0] * .5 + .5, -n[..., 1] * .5 + .5, n[..., 2] * .5 + .5])).save(f'{TEX}/n_{nm}.png'); U(R).save(f'{TEX}/r_{nm}.png'); U((H - H.min()) / (H.max() - H.min())).save(f'{TEX}/h_{nm}.png')
    n = 1024; T = lambda s, sd: tile(n, s, sd); y, x = grid(n, n); g = np.random.default_rng(3); wear = T(256, 1); fine = T(16, 2); mid = T(64, 4)
    # пол: звёзды и кресты, глазурь с трещинами
    p, isst, p2 = girih(n, n, 256); edge = sm(.004, .02, p); idx = (np.floor(x / 256) * 7 + np.floor(y / 256) * 13); C = np.where(isst[..., None], hexc('147a94'), hexc('0c2650')); inn = ridge(p2, 0, .012) * isst; C = C * (.6 + .7 * mid)[..., None]; C = C * (1 - inn[..., None]) + hexc('e8b860') * inn[..., None]; ros = np.hypot((x / 256) % 1 - .5, (y / 256) % 1 - .5); at = np.arctan2((y / 256) % 1 - .5, (x / 256) % 1 - .5); fl = sm(.02, 0, ros - .13 * (.7 + .3 * np.abs(np.cos(at * 4)))); C = C * (1 - fl[..., None]) + np.where((ros < .05)[..., None], hexc('c02c30'), hexc('f0e8d0')) * fl[..., None]; C = C * edge[..., None] + hexc('2c2620') * (1 - edge[..., None]); dirt = sm(.55, .85, wear); C = C * (1 - .55 * dirt[..., None]) + hexc('241c18') * .55 * dirt[..., None]; put('girih', edge * 7 + fine * 1.2 + mid * 2, C, .10 + .35 * dirt + .5 * (1 - edge) + .10 * fine)
    # майолика: ислими по лазури, плитка 128
    v = np.zeros((n, n)); v2 = np.zeros((n, n)); red = np.zeros((n, n)); fu = (x / 256) % 1 - .5; fv = (y / 256) % 1 - .5
    for cx, cy, R, k in ((0, 0, .21, 4), (.5, .5, .15, 3), (-.5, .5, .15, 3), (.5, -.5, .15, 3), (-.5, -.5, .15, 3)): r = np.hypot(fu - cx, fv - cy); a = np.arctan2(fv - cy, fu - cx); pet = R * (.55 + .45 * np.abs(np.cos(a * k))); v = np.maximum(v, sm(.008, -.008, r - pet) * sm(.01, .02, np.abs(r - pet * .72))); red = np.maximum(red, sm(.005, -.005, r - R * .33))
    for sx in (-1, 1):
        for sy in (-1, 1): r = np.hypot(fu - sx * .25, fv - sy * .25); a = np.arctan2(fv - sy * .25, fu - sx * .25); v2 = np.maximum(v2, ridge(r - .10 - .03 * np.cos(a * 2 + sx * sy), 0, .010)); v2 = np.maximum(v2, sm(.006, -.004, np.hypot(fu - sx * .25, fv - sy * .25) - .035 * (1 + .6 * np.cos(a * 5))))
    v = np.maximum(v, ridge(np.abs(fu * fv) ** .5 * 0 + np.maximum(np.abs(fu), np.abs(fv)), .462, .012)); ed = sm(.5, .487, np.maximum(np.abs((x / 256) % 1 - .5), np.abs((y / 256) % 1 - .5))); C = ramp(.2 + .7 * mid, ['08205c', '0c3a94', '1460b4']); C = C * (1 - .8 * v2[..., None]) + hexc('28b0b8') * .8 * v2[..., None]; C = C * (1 - v[..., None]) + hexc('f0ead4') * v[..., None]; C = C * (1 - red[..., None]) + hexc('d8482c') * red[..., None]; C = C * ed[..., None] + hexc('3a3430') * (1 - ed[..., None]); C = C * (1 - .5 * dirt[..., None]) + hexc('2a2420') * .5 * dirt[..., None]; put('majolica', ed * 6 + v * 1.5 + mid * 2.5, C, .08 + .45 * dirt + .5 * (1 - ed))
    # кирпич жжёный, перевязка
    bh, bw = 64, 256; row = np.floor(y / bh); u = ((x + (row % 2) * 128) % bw); vv = y % bh; e = np.minimum(np.minimum(u, bw - u), np.minimum(vv, bh - vv)); ed = sm(3, 9, e + 3 * fine); bid = (row * 17 + np.floor((x + (row % 2) * 128) / bw) % 4 * 5) % 11 / 11; C = ramp(np.clip(.15 + .5 * bid + .4 * mid, 0, 1), ['6a3a24', 'a86a3c', 'd09a5c']); C = C * ed[..., None] + hexc('4a3c30') * (1 - ed[..., None]); C *= (.75 + .4 * fine)[..., None]; put('brick', ed * 9 + fine * 5 + bid * 3, C, .7 + .2 * fine)
    # саман и штукатурка
    cr = np.clip(1 - np.abs(T(128, 21) - .5) * 40, 0, 1) * sm(.45, .7, wear); C = ramp(.15 + .7 * (mid * .5 + wear * .5), ['8a5c38', 'c08c58', 'e4bc84']) * (.82 + .3 * fine)[..., None] * (1 - .6 * cr[..., None]); put('adobe', mid * 9 + fine * 5 - cr * 7, C, .85 + 0 * x)
    # бетонные панели
    e = np.minimum(np.minimum(x % 512, 512 - x % 512), np.minimum(y % 512, 512 - y % 512)); ed = sm(2, 8, e); C = ramp(.2 + .6 * mid, ['3a4248', '68737a', '98a0a0']) * (.8 + .3 * fine)[..., None]; st = sm(.5, .9, T(128, 31) * (.6 + .4 * np.cos(y / 512 * 2 * np.pi))); C = C * (1 - .5 * st[..., None]) + hexc('2a2018') * .5 * st[..., None]; C *= (.4 + .6 * ed)[..., None]; put('panelka', ed * 8 + fine * 3 + mid * 3, C, .75 + .1 * fine)
    # дерево ящиков: доски
    pl = np.floor(x / 128); fy = np.asarray(Image.fromarray(np.tile(g.random((16, 128)), (1, 1)).astype(np.float32)).resize((n, n), Image.BICUBIC)); u = x % 128; ed = sm(1, 6, np.minimum(u, 128 - u)); t = np.clip(.35 * fy + .35 * ((pl * 37) % 8 / 8) + .4 * mid, 0, 1); C = ramp(t, ['3c2212', '7a4c24', 'b07c40']) * (.35 + .65 * ed)[..., None]; put('planks', ed * 8 + fy * 5 + fine * 2, C, .6 + .2 * fy)
    # резьба по дереву
    p, isst, p2 = girih(n, n, 256); v = vines(n, n, 256, 5, .3) * isst; car = sm(.05, .02, p); C = ramp(np.clip(.3 + .5 * mid + .2 * v, 0, 1), ['2c140a', '5c3014', '9a6028']); C = C * (1 - .5 * (1 - v)[..., None] * isst[..., None]); put('carved', car * 14 + v * 10 + fine * 1.5, C, .45 + .15 * fine)
    # скала
    r = np.abs(T(256, 41) - .5) * 2; r2 = np.abs(T(64, 42) - .5) * 2; C = ramp(.1 + .5 * r + .4 * r2, ['0c1218', '26323c', '50606a']); put('rock', (1 - r) * 40 + (1 - r2) * 16 + fine * 5, C, .5 + .3 * r2)
if __name__ == '__main__':
    os.makedirs(TEX, exist_ok=True); from multiprocessing import Process
    ps = [Process(target=f) for f in ((cards, ui, tiles) if len(sys.argv) < 4 else (ui,))]; [p.start() for p in ps]; [p.join() for p in ps]; print('ГОТОВО', [p.exitcode for p in ps])
