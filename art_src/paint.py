"""py paint.py СЫРЫЕ ../art : рендеры -> мазки масла (фильтр Кувахары), фоны, рубашка карты, икат и сюзане."""
import sys, os, glob, re, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter
RAW, OUT = (sys.argv + ['', ''])[1:3]; rng = np.random.default_rng(5)
def boxsum(a, r):
    p = np.pad(a, [(r + 1, r), (r + 1, r)] + [(0, 0)] * (a.ndim - 2), mode='edge').cumsum(0).cumsum(1); k = 2 * r + 1; return (p[k:, k:] - p[:-k, k:] - p[k:, :-k] + p[:-k, :-k]) / k ** 2
def kuwahara(x, r):
    m = boxsum(x, r // 2); v = (boxsum(x ** 2, r // 2) - m ** 2).sum(-1); h = r // 2 + 1; best = None
    for dy, dx in ((-h, -h), (-h, h), (h, -h), (h, h), (0, -h), (0, h), (-h, 0), (h, 0)):
        mm, vv = np.roll(m, (dy, dx), (0, 1)), np.roll(v, (dy, dx), (0, 1))
        if best is None: best, bv = mm.copy(), vv.copy()
        else: k = vv < bv; best[k] = mm[k]; bv[k] = vv[k]
    return best
def tile(h, s, seed):   # бесшовное облако
    g = np.random.default_rng(seed); out = 0; a = 1
    while s >= 4: k = h // s; n = np.tile(g.random((k, k)), (3, 3)).astype(np.float32); out = out + a * np.asarray(Image.fromarray(n).resize((3 * h, 3 * h), Image.BICUBIC))[h:2 * h, h:2 * h]; a *= .5; s //= 2
    return (out - out.min()) / (out.max() - out.min())
def cloud(h, w, s, seed=0):
    g = np.random.default_rng(seed); out = np.zeros((h, w)); a = 1
    while s >= 3: n = g.random((int(h / s) + 3, int(w / s) + 3)).astype(np.float32); out += a * np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC)); a *= .55; s /= 2
    return (out - out.min()) / (out.max() - out.min())
def strokes(h, w, seed=0):   # направленный шум: следы щетины
    n = np.random.default_rng(seed).random((h, w)); c = cloud(h, w, 160, seed + 1); a = np.zeros((h, w)); yy, xx = np.mgrid[:h, :w]
    for k in range(-7, 8): a += n[(yy + (k * np.sin(c * 7)).astype(int)) % h, (xx + (k * np.cos(c * 7)).astype(int)) % w]
    a /= 15; return (a - a.mean()) / a.std()
def grade(f, big, port=False):
    """Кадр Blender -> цвет, прозрачность с тонкой тенью-обводкой, нормали, блеск."""
    im = Image.open(f).convert('RGBA'); x = np.asarray(im).astype(np.float32) / 255; al = x[..., 3:]; N = np.load(f[:-4] + '_nrm.npy').astype(np.float32); K = np.load(f[:-4] + '_spec.npy').astype(np.float32)
    a = np.clip(al, 1e-3, 1); N = np.where(al > .02, N / a, [.5, .5, 1]); K = K / a; c = x[..., :3]; c = np.clip(c + (c - boxsum(c, 2)) * .55, 0, 1); g = c.mean(-1, keepdims=True); c = np.clip(g + (c - g) * 1.42, 0, 1); c = np.clip(c * c * (3 - 2 * c) * .45 + c * .62, 0, 1)
    A = Image.fromarray((al[..., 0] * 255).astype(np.uint8)); o = np.asarray(A.filter(ImageFilter.MaxFilter(5 if big else 3)).filter(ImageFilter.GaussianBlur(1.3 if big else .8))) / 255.; ink = np.array([.02, .02, .05]); c = c * al + ink * (1 - al); oa = np.maximum(o[..., None] * .9, al)
    return c, oa, N, np.concatenate([np.clip(K, 0, 1), np.clip(.25 + K.max(-1, keepdims=True) * .6, 0, 1)], -1)
def img(q, mode): return Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8), mode)
def sprite(f):
    """Рендер с нормалями и блеском -> имя.png, n_имя.png, s_имя.png: обрезка, резкость, тонкая тень-обводка."""
    nm = os.path.basename(f)[:-4]; big = not nm.startswith('p_'); c, oa, N, K = grade(f, big); h, w = oa.shape[:2]
    b = Image.fromarray((oa[..., 0] * 255).astype(np.uint8)).getbbox(); m = 4; b = (max(0, b[0] - m), max(0, b[1] - m), min(w, b[2] + m), min(h, b[3] + m)); s = max(b[2] - b[0], b[3] - b[1]); W, H = b[2] - b[0], b[3] - b[1]; at = ((s - W) // 2, s - H if big else (s - H) // 2); port = nm[0] == 'f' and nm[1:2].isdigit(); size = 896 if nm == 'fly' else 640 if big else 256
    def put(q, name, mode, fill):
        i = Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8), mode)
        if port:   # портрет на карту: крупно, края срезаны по арке
            i = i.crop((50, 0, 445, 560)).resize((280, 396), Image.LANCZOS)
            if mode == 'RGBA' and name == nm:
                yy, xx = np.mgrid[:396, :280] / 4.; x = np.abs(xx - 35); y = yy + 30; d = np.where(y < 62, np.sqrt((x + 14) ** 2 + np.minimum(y - 62, 0) ** 2) - 48.2, x - 34.2); d = np.maximum(d, y - 127); k = np.asarray(i).copy(); k[..., 3] = (k[..., 3] * np.clip(-d / 1.5, 0, 1)).astype(np.uint8); i = Image.fromarray(k, mode)
            i.save(f'{OUT}/{name}.png'); return
        i = i.crop(b); z = Image.new(mode, (s, s), fill); z.paste(i, at); z.resize((size, size), Image.LANCZOS).save(f'{OUT}/{name}.png')
    put(np.concatenate([c, oa], -1), nm, 'RGBA', (0, 0, 0, 0)); put(N, 'n_' + nm, 'RGB', (128, 128, 255)); put(K, 's_' + nm, 'RGBA', (0, 0, 0, 90))
def actor(a):
    """32 кадра anim.py -> листы 8x4: a_имя (цвет), an_имя (нормали, вдвое мельче), as_имя (блеск, вчетверо). Кадр общий для всех, рост считается по стойке."""
    raw, n = a; F = [f'{raw}/{n}_{i:02d}.png' for i in range(32)]; G = [grade(f, True) for f in F]; box = lambda oa: Image.fromarray((oa[..., 0] > .1).astype(np.uint8) * 255).getbbox(); r = box(G[5][1]); al = [box(g[1]) for g in G]; u = [min(b[0] for b in al), min(b[1] for b in al), max(b[2] for b in al), max(b[3] for b in al)]
    s0 = max(r[2] - r[0], r[3] - r[1]); cx = (r[0] + r[2]) / 2; half = max(cx - u[0], u[2] - cx) + 5; bot = u[3] + 5; s1 = int(np.ceil(max(half * 2, bot - u[1] + 5))); x0 = int(round(cx - s1 / 2)); y0 = bot - s1; cell = {'fly': 560, 'abyss': 640}.get(n, 560 if n[:4] == 'tear' else 400 if 'boss' in n or 'octopus' in n else 320)
    for k, mode, pre, d, fill in ((0, 'RGBA', 'a_', 1, (0, 0, 0, 0)), (1, 'RGB', 'an_', 2, (128, 128, 255)), (2, 'RGBA', 'as_', 4, (0, 0, 0, 90))):
        z = Image.new(mode, (8 * cell // d, 4 * cell // d), fill)
        for i, (c, oa, N, K) in enumerate(G): t = Image.new(mode, (s1, s1), fill); t.paste(img((np.concatenate([c, oa], -1), N, K)[k], mode), (-x0, -y0)); z.paste(t.resize((cell // d, cell // d), Image.LANCZOS), (i % 8 * cell // d, i // 8 * cell // d))
        z.save(f'{OUT}/{pre}{n}.png')
    return n, round(s1 / s0, 4), round((bot - r[3]) / s0, 4)
def actors(raw, gd):
    names = sorted({os.path.basename(f)[:-7] for f in glob.glob(raw + '/*_31.png')})
    with Pool(6) as q: M = q.map(actor, [(raw, n) for n in names], 1)
    import json; old = {k: v for k, v in json.loads(re.search(r'META := (\{.*\})', open(gd, encoding='utf8').read())[1]).items()} if os.path.exists(gd) else {}   # остальные остаются как были
    old.update({n: [k, b] for n, k, b in M}); open(gd, 'w', encoding='utf8', newline='\n').write('class_name Anim\n## Пишет art_src/paint.py. Имя: во сколько раз клетка листа больше роста, насколько низ клетки ниже ног.\nconst META := ' + json.dumps(old) + '\n'); print(M)
def hexc(c): return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)]) / 255
def ramp(t, cols): t = np.clip(t, 0, 1) * (len(cols) - 1); i = np.minimum(t.astype(int), len(cols) - 2); f = (t - i)[..., None]; C = np.array([hexc(c) for c in cols]); return C[i] * (1 - f) + C[i + 1] * f
def save(x, n): Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/{n}.png')
def ikat(n, a, b, c, seed):   # шёлк абр: размытые по вертикали ромбы
    h, w = 256, 256; yy, xx = np.mgrid[:h, :w].astype(float); g = np.random.default_rng(seed); j = np.repeat(g.normal(0, 7, w)[None], h, 0); y = (yy + j) % 128 - 64; u = np.abs(xx % 128 - 64) / 64; v = np.abs(y) / 64; d = u + v; x = np.where((d < .35)[..., None], hexc(c), np.where((d < .68)[..., None], hexc(a), np.where((d < .8)[..., None], hexc('f0e2c8'), hexc(b)))); x = x * (1 + .06 * g.normal(0, 1, (h, w, 1))); save(boxsum(x, 1), n)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[3:] == ['живые']: actors(RAW, OUT + '/../core/anim.gd'); sys.exit()
    with Pool(8) as q: q.map(sprite, [f for f in glob.glob(RAW + '/*.png') if os.path.exists(f[:-4] + '_nrm.npy')])
    if len(sys.argv) > 3: sys.exit()   # только спрайты
    for i, k in enumerate((('c02840', '1a4c78', 'f0b040'), ('14806c', '50184c', 'f0a030'), ('e08020', '1c2c50', 'c02840'), ('6a2c98', '0c5460', 'f0d050'), ('202030', '8c1428', 'e0b850'))): ikat(f'ikat{i}', *k, i)
    save(np.dstack([tile(256, 64, 70 + i) for i in range(3)]), 'noise')
