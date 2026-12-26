"""sound.py ../audio : музыка 90 ударов в минуту (петли по 16 тактов) и звуки."""
import sys, os, wave, numpy as np
OUT = sys.argv[1]; SR = 44100; B = 60 / 90; N = int(64 * B * SR); g = np.random.default_rng(9); TAU = 2 * np.pi
def tt(d): return np.arange(int(d * SR)) / SR
def fft(x, f): X = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * f(q), len(x))
def lp(x, f, o=2): return fft(x, lambda q: 1 / np.sqrt(1 + (q / f) ** (2 * o)))
def hp(x, f, o=2): return fft(x, lambda q: 1 / np.sqrt(1 + (f / np.maximum(q, 1e-3)) ** (2 * o)))
def noise(d): return g.normal(0, 1, int(d * SR))
def hz(n): return 440 * 2 ** ((n - 69) / 12)
def soft(x, a=.0006, r=.012):   # мягкий край: звук, оборванный на полуслове, щёлкает
    n = len(x); i, o = max(2, min(n // 4, int(a * SR))), max(2, min(n // 3, int(r * SR))); y = np.array(x, float); e = np.ones(n); e[:i] = np.linspace(0, 1, i); e[n - o:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, o)); return y * (e if y.ndim == 1 else e[:, None])
def add(b, t, x, v=1., pan=0.):
    x = soft(x)
    i = int(t * SR) % len(b); k = np.arange(i, i + len(x)) % len(b); b[k, 0] += x * v * min(1, 1 - pan); b[k, 1] += x * v * min(1, 1 + pan)
def env(d, a=.005, r=.08): t = tt(d); return np.minimum(1, t / a) * np.minimum(1, (d - t) / r)
def kick(p=48, d=.4): t = tt(d); return np.sin(TAU * (p * t + 11 * (1 - np.exp(-t * 28)))) * np.exp(-t * 7) + .3 * hp(noise(d), 2500) * np.exp(-t * 300)
def clap(): t = tt(.28); x = hp(lp(noise(.28), 6000), 900); return x * (np.exp(-t * 22) + sum(np.exp(-np.abs(t - o) * 260) for o in (0, .012, .024))) * .4
def hat(d=.05): return hp(noise(d + .02), 8000) * np.exp(-tt(d + .02) / d * 3) * .5
def dum(): t = tt(.4); return (np.sin(TAU * (92 * t + 1.5 * (1 - np.exp(-t * 30)))) * np.exp(-t * 10) + .15 * lp(noise(.4), 900) * np.exp(-t * 40)) * .9
def tak(): t = tt(.16); return (np.sin(TAU * 410 * t) * .4 + np.sin(TAU * 655 * t) * .3 + hp(noise(.16), 3000) * .35) * np.exp(-t * 42)
def jing(): t = tt(.18); return sum(np.sin(TAU * f * t) for f in (6100, 7350, 8900)) * np.exp(-t * 30) * .08
def pluck(n, d=1.2, br=.5):
    f = hz(n); P = int(SR / f); b = g.uniform(-1, 1, P); m = int(d * SR); r = np.zeros(m); q = b.copy(); i = 0
    while i < m: k = min(P, m - i); r[i:i + k] = q[:k]; q = .996 * (br * q + (1 - br) * np.roll(q, 1)); i += P
    return hp(r, 120) * env(d, .002, .1)
def bass(n, d, dr=1.5): t = tt(d); f = hz(n); return np.tanh((np.sin(TAU * f * t) + .35 * np.sin(TAU * 2 * f * t)) * dr) * env(d, .01, .06)
def lead(ns, vib=.25):  # свистящий синт с подъездами
    d = sum(x[1] for x in ns) * B; t = tt(d); f = np.zeros(len(t)); a = np.zeros(len(t)); i = 0
    for n, l in ns:
        k = min(int(l * B * SR), len(t) - i)
        if n: f[i:i + k] = n; a[i:i + k] = env(k / SR, .02, .05)[:k] if k > 5000 else 1
        else: f[i:i + k] = f[i - 1] if i else 69
        i += k
    f[f == 0] = 69; k = int(.05 * SR); f = np.convolve(np.pad(f, (k, 0), 'edge'), np.exp(-np.arange(k) / k * 4) / np.exp(-np.arange(k) / k * 4).sum(), 'valid')[:len(t)]; ph = TAU * np.cumsum(hz(f + vib * np.sin(TAU * 5.4 * t))) / SR; return (np.sin(ph) + .3 * np.sin(2 * ph) + .22 * np.sign(np.sin(ph)) * .5) * lp(a, 40)
def pad(ns, d, f=900): t = tt(d); x = sum(((hz(n + c) * t + g.random()) % 1) - .5 for n in ns for c in (-.07, .06)); return lp(x, f) * env(d, .4, .5) / len(ns)
def keys(ns, d): t = tt(d); return sum(np.sin(TAU * hz(n) * t + 1.3 * np.sin(TAU * hz(n) * t) * np.exp(-t * 4)) for n in ns) * np.exp(-t * 1.6) * env(d, .004, .1) / len(ns) * (1 + .25 * np.sin(TAU * 4.5 * t))
def rev(b, w=.25, d=1.8): n = int(d * SR); r = noise(d) * np.exp(-tt(d) * 3.2); r = lp(r, 4500); R = [np.fft.irfft(np.fft.rfft(b[:, c]) * np.fft.rfft(np.roll(r, c * 700), len(b)), len(b)) for c in (0, 1)]; R = np.stack(R, 1); return b + R / (R.std() + 1e-9) * b.std() * w
def save(n, x, v=.8, st=True):
    x = soft(np.asarray(x), .0008, .03); x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.25); x = x / np.abs(x).max() * v
    if not st and x.ndim > 1: x = x.mean(1)
    with wave.open(f'{OUT}/{n}.wav', 'wb') as w: w.setnchannels(x.ndim); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
A = 57  # ля
def tempo(bpm, beats=64): global B, N; B = 60 / bpm; N = int(beats * B * SR); return np.zeros((N, 2))
DOR = (0, 2, 3, 5, 7, 9, 10); MIX = (0, 2, 4, 5, 7, 9, 10); PHR = (0, 1, 3, 5, 7, 8, 10)
def deg(d, m, root=A): return root + 12 * (d // 7) + m[d % 7]
def fm(f, amps, breath=0., cut=6000):   # тон с заданными гармониками по кривой высоты
    ph = TAU * np.cumsum(f) / SR; return sum(a * np.sin((k + 1) * ph) for k, a in enumerate(amps) if a) 
def line(ns, m, root, nola=.35, slide=.035, grace=True):
    """Мелодия (ступень или None, доли) -> кривая высоты и громкости. Нола: дрожание, которое растёт к концу ноты; форшлаги на сильных нотах."""
    d = sum(x[1] for x in ns) * B; n = int(d * SR); f = np.zeros(n); a = np.zeros(n); i = 0; last = None
    for q, l in ns:
        k = min(int(round(l * B * SR)), n - i); t = np.arange(k) / SR
        if q is None: f[i:i + k] = last or root; i += k; continue
        p = deg(q, m, root); c = np.full(k, float(p)); g_ = int(.055 * SR)
        if grace and l >= 1 and k > 4 * g_: c[:g_] = deg(q + 1, m, root)
        if grace and l >= 2 and k > 8 * g_: u = int(k * .5); c[u:u + g_] = deg(q + 1, m, root); c[u + g_:u + 2 * g_] = deg(q - 1, m, root)
        c += nola * np.sin(TAU * 5.6 * t) * np.clip((t - .18) / .5, 0, 1); f[i:i + k] = c; e = np.minimum(1, t / .03) * np.minimum(1, (k / SR - t) / .05); a[i:i + k] = np.clip(e, 0, 1) * (1 - .18 * t / max(t[-1], .01)); last = p; i += k
    w = max(2, int(slide * SR)); f = np.convolve(np.pad(f, (w, 0), 'edge'), np.hanning(w) / np.hanning(w).sum(), 'valid')[:n]; return f, a
def nay(ns, m=DOR, root=A + 24):
    f, a = line(ns, m, root); h = hz(f); x = fm(h, (1, .28, .16, .05)); w = noise(len(f) / SR + .01)[:len(f)]; w = hp(lp(w, 5200), 1500); return (x * .8 + w * .17) * a
def bow(ns, m=DOR, root=A + 12):   # гиджак
    f, a = line(ns, m, root, .5, .06); h = hz(f); x = fm(h, [1 / (k + 1) for k in range(14)]); x = fft(x, lambda q: .25 + 1.5 * np.exp(-((q - 700) / 350) ** 2) + 1.1 * np.exp(-((q - 1900) / 500) ** 2) + .5 * np.exp(-((q - 3100) / 600) ** 2)); r = 1 + .05 * lp(noise(len(f) / SR + .01)[:len(f)], 60) * 8; return x * a * np.clip(r, .6, 1.4) * .5
def surnay(ns, m=MIX, root=A + 12):
    f, a = line(ns, m, root, .3, .025); h = hz(f); x = np.tanh(fm(h, [1] * 12) * .8); x = fft(x, lambda q: .12 + 1.6 * np.exp(-((q - 1300) / 420) ** 2) + 1.2 * np.exp(-((q - 2800) / 700) ** 2)); return x * a * .5
def karnay(n, l, up=0):   # длинная медная труба
    d = l * B; t = tt(d); f = hz(n + up * np.clip((t - d * .55) / .05, 0, 1)) * (1 + .012 * np.exp(-t * 14)); x = fm(f, [1 / (k + 1) ** .55 for k in range(18)]); x = np.tanh(x * .9); br = np.clip(t / .12, 0, 1) * np.clip((d - t) / .12, 0, 1); lo, hi = lp(x, 420), lp(x, 2600); return (lo + (hi - lo) * br ** 2) * br * .6
def chang(n, d=1.6, tr=False):   # цимбалы
    t = tt(d); x = sum(a * np.sin(TAU * hz(n + c) * k * (1 + .0004 * k * k) * t + g.random() * 6) * np.exp(-t * (2.2 + k * 1.5)) for k, a in ((1, 1), (2, .55), (3, .4), (4.02, .22), (6.1, .12)) for c in (-.045, .05)); return (x * .5 + hp(noise(d), 3500) * np.exp(-t * 220) * .3) * env(d, .001, .1)
def dutar2(n, d=.9, br=.55): return pluck(n, d, br) + .75 * np.pad(pluck(n - 5, d, br), (90, 0))[:len(pluck(n, d, br))]   # две струны в кварту
def chant(n, d, v=(620, 1050)):   # мужской хор
    t = tt(d); x = sum(fm(hz(n + c + .2 * np.sin(TAU * (4.6 + c) * t)), [1 / (k + 1) ** .8 for k in range(20)]) for c in (-.12, 0, .1, -12.06)); x = fft(x, lambda q: .08 + np.exp(-((q - v[0]) / 130) ** 2) + .8 * np.exp(-((q - v[1]) / 170) ** 2) + .25 * np.exp(-((q - 2600) / 350) ** 2)); return x * env(d, .03, .12) * .25
def sub(n, d, to=None, dr=2.2): t = tt(d); p = np.full(len(t), float(n)); p = p if to is None else p + (to - n) * np.clip((t - d * .5) / .09, 0, 1); f = hz(p) * (1 + 1.6 * np.exp(-t * 45)); return np.tanh(np.sin(TAU * np.cumsum(f) / SR) * dr) * env(d, .003, .08) * np.exp(-t * .9)
def snare(): t = tt(.3); return (hp(noise(.3), 1400) * np.exp(-t * 17) * .5 + np.sin(TAU * 190 * t) * np.exp(-t * 28) * .7)
def rim(): t = tt(.07); return np.sin(TAU * 1700 * t) * np.exp(-t * 90) + tak()[:len(t)] * .6
def openhat(): return hp(noise(.35), 7000) * np.exp(-tt(.35) * 11) * .35
def naghora(p=300): t = tt(.18); return np.sin(TAU * p * t * (1 + .15 * np.exp(-t * 60))) * np.exp(-t * 26) * .7 + hp(noise(.18), 2000) * np.exp(-t * 60) * .3
def usul(b, pat, bars, v, beats=4, sixteenth=.25, pan=-.25):
    """Рисунок дойры: D бум, t бак, r дробь, точка пауза."""
    for bar in bars:
        for i, ch in enumerate(pat):
            T = (bar * beats + i * sixteenth) * B
            if ch == 'D': add(b, T, dum(), v, pan); add(b, T, jing(), v * .7, pan)
            elif ch == 't': add(b, T, tak(), v * .55, pan); add(b, T, jing(), v * .8, pan)
            elif ch == 'r': [add(b, T + k * sixteenth * B / 3, tak(), v * (.25 + .1 * k), pan) for k in range(3)]
def strum(b, seq, bars, v, m, root=A, pan=.3, beats=4):   # (доля, ступень)
    for bar in bars: [add(b, (bar * beats + q) * B, dutar2(deg(d, m, root), .8), v * (1 if q % 1 == 0 else .75), pan) for q, d in seq]
def drums(b, bars, kicks, snares, hats, v=1., sw=.0, sn=None, hh=.3):
    sn = sn or clap
    for bar in bars:
        T = bar * 4 * B; [add(b, T + q * B, kick(), v) for q in kicks]; [add(b, T + q * B, sn(), v * .85) for q in snares]
        for i, ch in enumerate(hats):
            t = T + (i * .25 + (sw if i % 2 else 0)) * B
            if ch == 'x': add(b, t, hat(.04), v * hh, .25)
            elif ch == 'o': add(b, t, openhat(), v * hh, .25)
            elif ch == 'r': [add(b, t + k * B / 12, hat(.025), v * hh * (.6 + .2 * k), -.2) for k in range(3)]
def menu():     # тихий макам: дутар и най над водой
    b = tempo(72); 
    for bar in range(16): r = [0, 0, 3, 0, 5, 3, 4, 0][bar % 8]; add(b, bar * 4 * B, pad([deg(r + k, DOR, A - 12) for k in (0, 4, 7, 9)], 4.6 * B, 850), .8); add(b, bar * 4 * B, bass(deg(r, DOR, A - 24), 3.6 * B, 1), .32)
    strum(b, ((0, 0), (.75, 2), (1, 3), (1.5, 4), (2, 3), (2.5, 2), (3, 1), (3.5, 0)), range(0, 16, 4), .4, DOR); strum(b, ((0, 4), (.5, 5), (1, 4), (1.5, 3), (2, 2), (3, 3), (3.5, 1)), range(1, 16, 4), .36, DOR); strum(b, ((0, 2), (1, 3), (1.5, 4), (2, 6), (2.5, 5), (3, 4)), range(2, 16, 4), .36, DOR); strum(b, ((0, 1), (.5, 2), (1, 1), (2, 0)), range(3, 16, 4), .4, DOR)
    usul(b, 'D...t.D.D...t.t.', range(4, 16), .2); add(b, 16 * B, nay([(4, 3), (5, 1), (4, 2), (3, 1), (2, 1), (3, 3), (1, 1), (0, 4), (None, 2), (2, 1), (3, 1), (4, 2), (6, 2), (5, 1), (4, 1), (3, 2), (2, 1), (1, 1), (0, 4)]), .2, .15)
    for q in range(8): add(b, (q * 8 + 6) * B, chang(deg((7, 9, 11, 9)[q % 4], DOR, A)), .12, -.4)
    w = lp(noise(N / SR + .01)[:N], 420); t = np.arange(N) / N; b += (w * (1 + .6 * np.sin(TAU * 6 * t)))[:, None] * .14; return rev(b, .42, 2.6)
def fight0():   # хауз: бум-бэп на сэмпле дутара
    b = tempo(90); drums(b, range(16), (0, 1.75, 2.5), (1, 3), 'x.x.x.x.x.x.x.xo', 1., .03); usul(b, 'D..tt.D.D..tt.tt', range(2, 16), .26)
    hook = ((0, 0), (.5, 0), (.75, 2), (1, 3), (1.5, 4), (2, 3), (2.5, 2), (2.75, 3), (3, 2), (3.5, 0)); ans = ((0, 4), (.5, 4), (.75, 5), (1, 4), (1.5, 3), (2, 2), (2.5, 1), (3, 0), (3.25, 1), (3.5, 0)); strum(b, hook, range(0, 16, 2), .42, DOR); strum(b, ans, range(1, 16, 2), .42, DOR)
    for bar in range(16): dg = [0, 0, 3, 0][bar % 4]; r = deg(dg, DOR, A - 24); [add(b, (bar * 4 + q) * B, bass(r + n, l * B), .6) for q, l, n in ((0, .7, 0), (.75, .4, 0), (1.75, .5, 12), (2.5, .6, 0), (3.5, .4, 7))]; add(b, (bar * 4 + 1.5) * B, keys([deg(dg + k, DOR, A) for k in (0, 2, 4, 6)], .6), .28, -.3)
    add(b, 16 * B, nay([(4, 1.5), (5, .5), (4, 1), (2, 1), (3, 2), (2, 1), (1, 1), (2, 1.5), (3, .5), (2, 1), (0, 1), (0, 4)]), .3, .1); add(b, 48 * B, nay([(7, 1.5), (6, .5), (5, 1), (4, 1), (5, 2), (4, 2), (3, 1), (4, 1), (2, 1), (1, 1), (0, 4)]), .3, .1); return rev(b, .16)
def fight1():   # двор: джи-фанк, свистящий синт против чанга
    b = tempo(95); drums(b, range(16), (0, .75, 2, 2.75), (1, 3), 'x.xxx.x.x.xxx.o.', 1., .02); usul(b, '....t.....t.t...', range(16), .22, pan=.35)
    for bar in range(16):
        dg = [0, 0, 3, 3, 4, 3, 0, 0][bar % 8]; r = deg(dg, DOR, A - 24); [add(b, (bar * 4 + q) * B, bass(r + n, l * B, 2.4), .6) for q, l, n in ((0, .45, 0), (.5, .2, 12), (.75, .5, 0), (1.5, .3, 10), (2, .45, 0), (2.5, .2, 12), (2.75, .4, 7), (3.25, .3, 10), (3.5, .4, 12))]
        for q in (.5, 1.5, 2.5, 3.5): add(b, (bar * 4 + q) * B, keys([deg(dg + k, DOR, A) for k in (2, 4, 6, 8)], .28), .32, -.25)
        if bar % 2: [add(b, (bar * 4 + q) * B, chang(deg(d, DOR, A + 12), 1.), .2, .4) for q, d in ((0, 4), (.25, 5), (.5, 4), (1, 2), (1.5, 3), (1.75, 2), (2, 1), (3, 0))]
    D = lambda ns: [(deg(d, DOR, A + 24) if d is not None else 0, l) for d, l in ns]; add(b, 0, lead(D([(None, 1), (4, 1.5), (3, .5), (4, 1), (6, 2), (4, 1), (3, 1), (2, 2), (None, 2), (3, 1), (4, .5), (3, .5), (2, 1), (0, 2)]), .35), .24, .12); add(b, 32 * B, lead(D([(7, 2), (6, 1), (4, 1), (6, 3), (4, 1), (3, 1.5), (4, .5), (3, 1), (2, 1), (0, 4)]), .35), .24, .12); return rev(b, .15)
def fight2():   # точка Б: трэп, карнай и сурнай
    b = tempo(76); 
    for bar in range(16):
        T = bar * 4 * B; dg = [0, 0, 1, 0, 0, 3, 1, 0][bar % 8]; r = deg(dg, PHR, A - 24)
        for q, l, to in ((0, 1.4, None), (1.75, .7, None), (2.5, 1.3, r + (12 if bar % 2 else -2))): add(b, T + q * B, sub(r, l * B, to), .85); add(b, T + q * B, kick(50, .3), .8)
        add(b, T + 1 * B, snare(), .9); add(b, T + 3 * B, snare(), .9); add(b, T + 3 * B, clap(), .6)
        for i, ch in enumerate('x.x.x.r.x.x.r.xx' if bar % 2 else 'x.x.x.x.x.r.x.x.'): t = T + i * .25 * B; (add(b, t, hat(.035), .3, .2) if ch == 'x' else [add(b, t + k * B / 12, hat(.022), .14 + .05 * k, -.3) for k in range(6)] if ch == 'r' else None)
        if bar % 4 == 0: add(b, T, karnay(A - 12, 3.4, 7), .5, -.2); add(b, T, karnay(A - 24, 3.4), .35, .2)
        if bar % 4 == 2: add(b, T, karnay(A - 12, 1.4), .42, -.2); add(b, T + 2 * B, karnay(A - 5, 1.6), .42, .2)
        add(b, T, pad([deg(dg + k, PHR, A - 12) for k in (0, 4, 7)], 4 * B, 600), .4)
    usul(b, 'D.t.D.t.D.trD.tt', range(4, 16), .24); add(b, 16 * B, surnay([(0, .5), (1, .5), (2, 1), (1, .5), (2, .5), (3, 1), (2, .5), (1, .5), (0, 2), (None, 1), (4, 1), (3, .5), (2, .5), (3, .5), (2, .5), (1, 1), (0, 4)], PHR), .3, .1); add(b, 40 * B, surnay([(4, 1), (5, .5), (4, .5), (3, 1), (4, 1), (2, .5), (3, .5), (2, .5), (1, .5), (0, 2), (7, 1.5), (6, .5), (5, 1), (4, 1), (3, .5), (2, .5), (1, 1), (0, 2)], PHR), .3, .1); return rev(b, .2)
def fight3():   # дно: мемфис, гиджак и цепи
    b = tempo(82); drums(b, range(16), (0, .5, 2.25), (2,), 'x..x..x.x..x..xr', 1., 0, snare, .22)
    for bar in range(16):
        T = bar * 4 * B; r = deg([0, 0, 5, 4][bar % 4], PHR, A - 24); add(b, T, sub(r, 2. * B, None, 3), .8); add(b, T + 2.25 * B, sub(r, 1.5 * B, r - 1, 3), .7); add(b, T, pad([r + 12, r + 19, r + 24.12], 4.4 * B, 480), .7)
        [add(b, T + q * B, chang(deg(d, PHR, A + 12) - .12, 1.8), .22, (-.5, .5)[i % 2]) for i, (q, d) in enumerate(((0, 0), (.5, 2), (1, 1), (1.5, 0), (2.5, 4), (3, 1)))]
        if bar % 2: add(b, T + 3.5 * B, hp(sum(np.sin(TAU * q * tt(.5)) for q in (1210, 1873, 2650, 3900)) * np.exp(-tt(.5) * 9), 800), .06, .6)
        if bar % 8 == 7: add(b, T + 2 * B, chant(A - 12, 2 * B, (420, 850)), .5)
    add(b, 8 * B, bow([(0, 3), (1, 1), (2, 2), (1, 1), (0, 1), (-1, 3), (1, 1), (0, 4)], PHR), .4, -.1); add(b, 40 * B, bow([(4, 2), (5, 1), (4, 1), (3, 2), (2, 2), (1, 1), (2, 1), (1, 1), (-1, 1), (0, 4)], PHR), .4, -.1); usul(b, 'D.....t...D...t.', range(8, 16), .25); return rev(b, .34, 2.4)
def boss0():    # хорезмский шаг на шесть восьмых: свадьба, на которой дерутся
    b = tempo(112, 64); six = 1 / 6
    for bar in range(32):
        T = bar * 2 * B; r = deg([0, 0, 3, 0, 0, 6, 4, 0][bar // 2 % 8], MIX, A - 24)
        for i, ch in enumerate('D.tD.t' if bar % 2 == 0 else 'D.ttDt'): t = T + i / 3 * B; add(b, t, dum() if ch == 'D' else tak(), {'D': .8, 't': .45, '.': 0}[ch], -.2); add(b, t, jing(), .5, -.3); add(b, t, naghora(330 if i % 3 else 240), .3 if ch != '.' else .12, .35)
        add(b, T, kick(48, .4), 1.); add(b, T + B, clap(), .8); add(b, T + B, kick(48, .3), .6); [add(b, T + i / 3 * B, hat(.03), .22, .3) for i in range(6)]
        [add(b, T + q * B, bass(r + n, l * B, 3.5), .55) for q, l, n in ((0, .6, 0), (2 / 3, .3, 0), (1, .6, 7), (5 / 3, .3, 12))]; [add(b, T + i / 3 * B, dutar2(deg(d, MIX), .5), .3, .3) for i, d in enumerate((0, 0, 2, 4, 3, 2) if bar % 2 == 0 else (3, 3, 2, 1, 0, 0))]
        if bar % 8 == 0: add(b, T, karnay(A - 12, 3., 7), .5, -.3); add(b, T, karnay(A - 24, 3.), .4, .3)
    q = 1 / 3; th = [(4, q), (4, q), (5, q), (4, 2 * q), (3, q), (4, q), (3, q), (2, q), (3, 1), (3, q), (3, q), (4, q), (3, 2 * q), (2, q), (3, q), (2, q), (1, q), (0, 1)]; th2 = [(7, 1), (6, 2 * q), (5, q), (6, q), (5, q), (4, q), (5, 1), (4, 2 * q), (3, q), (4, q), (3, q), (2, q), (1, 2 * q), (2, q), (0, 1)]
    for at, x in ((8, th), (16, th), (24, th2), (40, th), (48, th2), (56, th)): add(b, at * B, surnay(x, MIX), .34, .1)
    return rev(b, .17)
def boss1():    # хор, гиджак и тяжёлый бас
    b = tempo(100)
    for bar in range(16):
        T = bar * 4 * B; r = deg([0, 0, 1, 1, 0, 0, 5, 4][bar % 8], PHR, A - 24); [add(b, T + q * B, kick(44, .5), 1.1) for q in (0, .75, 1.5, 2.75)]; add(b, T + 1 * B, clap(), .7); add(b, T + 3 * B, snare(), 1.); add(b, T, sub(r, 1.4 * B, None, 3.5), .8); add(b, T + 1.5 * B, sub(r, 1.1 * B, r + 1, 3.5), .8); add(b, T + 2.75 * B, sub(r + 12, B, r, 3.5), .6)
        [add(b, T + i * .25 * B, hat(.03), .28 if i % 4 == 0 else .16, .3) for i in range(16)]; [add(b, T + i * .5 * B, bow([(d, .45)], PHR, A), .34, -.25) for i, d in enumerate((0, 0, 1, 0, 2, 0, 1, -1))]
        for q, n in (((0, 12), (2, 12), (2.5, 13)) if bar % 2 == 0 else ((0, 12), (1.5, 15), (2, 13))): add(b, T + q * B, chant(A - 24 + n + (r - A + 24), .42 * B * (2 if q == 0 else 1)), .55)
        if bar % 4 == 3: add(b, T + 2 * B, karnay(A - 12, 1.8, 6), .5)
    usul(b, 'DttDttDtDttDttrr', range(16), .34); add(b, 32 * B, surnay([(7, 2), (8, .5), (7, .5), (6, 1), (5, 1), (6, .5), (5, .5), (4, 2), (4, 1), (5, 1), (4, .5), (3, .5), (2, 1), (1, 1), (2, .5), (1, .5), (0, 2)], PHR), .26, .15); return rev(b, .24)
def shop():     # чайхана: лоу-фай, чанг и пиалы
    b = tempo(80)
    for bar in range(16):
        T = bar * 4 * B; r, q7 = [(A + 5, (0, 3, 7, 10, 14)), (A - 2, (0, 4, 7, 10, 14)), (A + 3, (0, 4, 7, 11, 14)), (A, (0, 3, 7, 10, 14))][bar % 4]; [add(b, T + q * B, lp(kick(), 1400), .75) for q in (0, 2.5)]; [add(b, T + q * B, rim(), .3) for q in (1, 3)]; [add(b, T + (q * .5 + (.1 if q % 2 else 0)) * B, lp(hat(), 9000), .18, .2) for q in range(8)]
        add(b, T, keys([r + k for k in q7], 2.6), .7, -.15); add(b, T + 2.6 * B, keys([r + k for k in q7[1:]], .8), .4, .2); [add(b, T + q * B, bass(r - 24 + n, .7 * B, 1), .45) for q, n in ((0, 0), (1.5, 7), (2.5, 12), (3.5, 10))]
        for q, d in (((0, 7), (.5, 9), (.75, 8), (1.5, 7), (2, 6), (3, 4)) if bar % 2 == 0 else ((.5, 4), (1, 5), (1.5, 6), (2.5, 5), (3, 4))): add(b, T + (q + .02) * B, chang(deg(d, DOR, A), 1.4), .24, .35)
        if bar % 4 == 2: [add(b, T + (3 + k * .3) * B, np.sin(TAU * f * tt(.6)) * np.exp(-tt(.6) * 9), .05, -.6) for k, f in enumerate((2960, 3520))]
    strum(b, ((0, 0), (1, 2), (1.5, 3), (2, 4), (3, 2)), (3, 7, 11, 15), .26, DOR); add(b, 32 * B, nay([(4, 2), (3, 1), (4, 1), (2, 3), (1, 1), (0, 2), (2, 1), (1, 1), (0, 4)], DOR, A + 12), .2, -.1); return rev(b, .26)
def fight4():   # свадебный двор: гиджак рубит рифф, чанг рассыпает
    b = tempo(88); drums(b, range(16), (0, .75, 2.5), (1, 3), 'x.x.xrx.x.x.x.xo', 1., .04); usul(b, 'D.t.t.D.D.t.trt.', range(16), .3)
    rf = [(0, .75), (0, .25), (2, .5), (3, .5), (4, .75), (3, .25), (2, .5), (1, .5)]; r2 = [(4, .75), (4, .25), (5, .5), (4, .5), (3, .5), (2, .5), (0, 1)]
    for bar in range(16):
        T = bar * 4 * B; dg = [0, 0, 3, 4][bar // 2 % 4]; r = deg(dg, MIX, A - 24); [add(b, T + q * B, bass(r + n, l * B, 2), .62) for q, l, n in ((0, .6, 0), (.75, .4, 0), (1.5, .4, 7), (2.5, .6, 0), (3.25, .5, 12))]; add(b, T, bow(rf if bar % 2 == 0 else r2, MIX, A), .42, -.15)
        if bar >= 4: [add(b, T + (q * .25) * B, chang(deg(dg + (0, 2, 4, 7, 4, 2, 4, 9)[q % 8], MIX, A + 12), .7), .13 if q % 4 else .2, .4) for q in range(0, 16, 1 if bar % 4 == 3 else 2)]
    add(b, 32 * B, surnay([(7, 1), (6, .5), (5, .5), (4, 1), (5, .5), (6, .5), (4, 2), (None, 1), (2, .5), (3, .5), (4, 1), (3, .5), (2, .5), (1, 1), (0, 3)], MIX), .26, .15); return rev(b, .18)
def fight5():   # базар: быстрый фанк на дойре, клавиши и найный припев
    b = tempo(102); drums(b, range(16), (0, 1.5, 2.25), (1, 3), 'xrx.x.x.xrx.x.o.', .95, .015, snare, .26); usul(b, 'DtttDttDtttDttrr', range(16), .34)
    for bar in range(16):
        T = bar * 4 * B; dg = [0, 0, 6, 6, 5, 5, 4, 4][bar % 8]; r = deg(dg, DOR, A - 24); [add(b, T + q * B, bass(r + n, .22 * B, 2.6), .6) for q, n in ((0, 0), (.5, 0), (.75, 12), (1.25, 0), (1.75, 10), (2, 12), (2.5, 0), (2.75, 7), (3.25, 12), (3.5, 10))]; [add(b, T + q * B, keys([deg(dg + k, DOR, A) for k in (0, 2, 4, 6)], .22), .36, -.3) for q in (.75, 1.5, 2.75, 3.5)]
        if bar % 4 == 3: [add(b, T + (2 + k * .25) * B, dutar2(deg(7 - k, DOR), .4), .3, .35) for k in range(8)]
    m = [(4, .5), (4, .5), (6, .5), (5, .5), (4, 1), (2, 1), (3, .5), (3, .5), (5, .5), (4, .5), (3, 1), (1, 1), (2, .5), (3, .5), (4, 1), (2, .5), (1, .5), (0, 1), (0, 4)]; add(b, 8 * B, nay(m), .3, .12); add(b, 40 * B, nay([(d + 2 if d < 5 else d, l) for d, l in m]), .3, .12); return rev(b, .14)
def fight6():   # ночь в махалле: дрилл, скользкий бас и одинокий дутар
    b = tempo(71)
    for bar in range(12):
        T = bar * 4 * B; r = deg([0, 0, 5, 4, 0, 3][bar % 6], PHR, A - 24); [add(b, T + q * B, sub(r + n, l * B, None if to is None else r + to, 2.4), .8) for q, l, n, to in ((0, 1.1, 0, None), (1.25, .7, 0, 7), (2.5, .8, 12, 0), (3.375, .55, 3, 0))]; [add(b, T + q * B, kick(50, .3), .8) for q in (0, 1.25, 2.5)]; add(b, T + 1.5 * B, snare(), .7); add(b, T + 3 * B, snare(), .95); add(b, T + 3 * B, clap(), .5)
        for i in range(24): (add(b, T + i / 6 * B, hat(.03), .27 if i % 3 == 0 else .13, .25 if i % 2 else -.1) if i % 6 != 4 else None)
        for q, d in (((0, 0), (.5, 4), (.75, 5), (1.5, 4), (2.25, 2), (3, 1)) if bar % 2 == 0 else ((0, 7), (.75, 5), (1, 4), (2, 5), (2.5, 4), (3.25, 1))): add(b, T + q * B, dutar2(deg(d, PHR, A), 1.), .4, .25)
        add(b, T, pad([deg(k, PHR, A - 12) for k in (0, 2, 4)], 4.3 * B, 700), .4)
        if bar % 4 == 0: add(b, T + 2 * B, chant(A - 12, 1.6 * B, (420, 850)), .35)
    add(b, 16 * B, bow([(4, 2), (5, .5), (4, .5), (3, 1), (2, 2), (1, 1), (0, 3), (None, 2), (2, 1), (3, 1), (1, 1), (0, 1)], PHR), .34, -.15); usul(b, 'D...t.r.D..t..t.', range(4, 12), .24); return rev(b, .26, 2.2)
def fight7():   # кабриолет по Навои: солнечный джи-фанк с дутаром
    b = tempo(93); drums(b, range(16), (0, 1.75, 2.25), (1, 3), 'x.x.x.xxx.x.x.o.', 1., .03); usul(b, '..t...t.D.t..tt.', range(16), .24, pan=.3)
    for bar in range(16):
        T = bar * 4 * B; dg = [0, 3, 4, 3][bar % 4]; r = deg(dg, MIX, A - 24); [add(b, T + q * B, bass(r + n, l * B, 2.2), .6) for q, l, n in ((0, .7, 0), (1, .3, 12), (1.75, .5, 0), (2.25, .6, 0), (3, .3, 7), (3.5, .4, 12))]; add(b, T, keys([deg(dg + k, MIX, A) for k in (0, 2, 4, 6)], 1.4 * B), .4, -.25); add(b, T + 2.5 * B, keys([deg(dg + k, MIX, A) for k in (2, 4, 6, 8)], .8 * B), .3, .2)
        strum(b, ((0, 0), (.5, 2), (.75, 4), (1.5, 4), (2, 5), (2.5, 4), (3, 2), (3.5, 1)) if bar % 2 == 0 else ((0, 3), (.5, 4), (1, 2), (1.75, 1), (2.5, 0)), (bar,), .32, MIX)
    D = lambda ns: [(deg(d, MIX, A + 24) if d is not None else 0, l) for d, l in ns]; add(b, 16 * B, lead(D([(4, 1), (5, 1), (4, 1), (2, 1), (3, 2), (1, 2), (2, 1), (3, .5), (2, .5), (1, 1), (0, 1), (0, 3)]), .3), .2, .1); add(b, 48 * B, lead(D([(7, 1.5), (6, .5), (4, 2), (5, 1), (4, .5), (3, .5), (2, 2), (1, 1), (2, 1), (4, 1), (1, 1), (0, 3)]), .3), .2, .1); return rev(b, .17)
def boss2():    # карнаи против бочки: тяжёлый марш
    b = tempo(118, 80)
    for bar in range(20):
        T = bar * 4 * B; r = deg([0, 0, 1, 0, 3][bar // 2 % 5], PHR, A - 24); [add(b, T + q * B, kick(46, .4), 1.05) for q in range(4)]; add(b, T + B, clap(), .7); add(b, T + 3 * B, snare(), .85); [add(b, T + (q + .5) * B, openhat(), .3, .2) for q in range(4)]; [add(b, T + i * .25 * B, bass(r + (12 if i % 8 == 6 else 0), .2 * B, 4), .5) for i in range(16) if i % 4]
        if bar % 4 == 0: [add(b, T + q * B, karnay(A - 12, l, up), .5, p) for q, l, up, p in ((0, 1.8, 0, -.3), (2, 1.8, 7, .3))]
        if bar % 4 == 2: [add(b, T + q * B, karnay(A - 12 + n, .45), .42, p) for q, n, p in ((0, 0, -.3), (.5, 0, .3), (1, 7, -.3), (1.5, 0, .3), (2, 7, 0))]
        if bar % 2: [add(b, T + i * .5 * B, chant(A - 12 + n, .4 * B), .34) for i, n in enumerate((0, 0, 1, 0, 3, 1, 0, 0))]
    usul(b, 'DtrtDttDtrtDDttr', range(20), .4); th = [(0, .5), (1, .5), (2, .5), (1, .5), (0, 1), (4, 1), (3, .5), (2, .5), (3, .5), (1, .5), (2, 1), (0, 1)]; [add(b, at * B, surnay(th if k % 2 == 0 else [(d + 3, l) for d, l in th], PHR), .32, .1) for k, at in enumerate((8, 16, 40, 48, 64))]; return rev(b, .18)
def doors():    # развилка: шаги, чанг и дутар вполголоса
    b = tempo(84); usul(b, 'D..t..t.D..t.t..', range(16), .34); drums(b, range(4, 16), (0, 2.5), (), '..x...x...x...x.', .6, .03, None, .3)
    for bar in range(16):
        T = bar * 4 * B; dg = [0, 5, 3, 4][bar % 4]; add(b, T, bass(deg(dg, DOR, A - 24), 1.6 * B, 1), .5); add(b, T + 2.5 * B, bass(deg(dg, DOR, A - 24) + 12, .8 * B, 1), .4); add(b, T, pad([deg(dg + k, DOR, A - 12) for k in (0, 2, 4)], 4.4 * B, 800), .5); [add(b, T + (.5 * i) * B, chang(deg(dg + (0, 4, 7, 9, 7, 4, 2, 4)[i], DOR, A), 1.2), .2, (-.35, .35)[i % 2]) for i in range(8)]
        if bar % 4 > 1: strum(b, ((0, 4), (.5, 3), (1, 2), (2, 1), (2.5, 2), (3, 0)), (bar,), .34, DOR)
    add(b, 32 * B, nay([(2, 2), (3, 1), (4, 1), (4, 3), (3, 1), (2, 1), (1, 1), (2, 2), (0, 4)], DOR), .2, .1); return rev(b, .3, 2.2)
def shop2():    # вторая чайхана: ленивый свинг, гиджак и пиалы
    b = tempo(86); sw = .12
    for bar in range(16):
        T = bar * 4 * B; r, ch = [(A - 2, (0, 4, 9, 14)), (A + 3, (0, 4, 7, 14)), (A - 4, (0, 4, 7, 11)), (A, (0, 3, 7, 10))][bar % 4]; add(b, T, keys([r + k for k in ch], 1.8), .55, -.2); add(b, T + 1.5 * B, keys([r + k for k in ch], 1.), .35, .2); add(b, T + 3 * B, keys([r + 12 + k for k in ch[:3]], .7), .28, .2); [add(b, T + q * B, bass(r - 24 + n, .85 * B, 1), .5) for q, n in ((0, 0), (1, 7), (2, 12), (3, 7 if bar % 2 else 5))]
        [add(b, T + q * B, rim(), .3) for q in (1, 3)]; add(b, T, lp(kick(), 1400), .6); add(b, T + (2.5 + sw) * B, lp(kick(), 1400), .5); [add(b, T + (i * .5 + (sw if i % 2 else 0)) * B, lp(hat(.05), 9000), .2 if i % 2 else .13, .25) for i in range(8)]
    for at, ns in ((8, [(4, 1), (5, .5), (4, .5), (2, 1), (1, 1), (2, 3), (None, 1)]), (24, [(2, 1), (3, .5), (4, .5), (5, 2), (4, 1), (2, 1), (1, 2)]), (40, [(7, 1.5), (5, .5), (4, 1), (2, 1), (3, 2), (1, 1), (0, 1)]), (52, [(4, 1), (2, 1), (1, 1), (0, 5)])): add(b, at * B, bow(ns, DOR, A), .3, .1)
    usul(b, 'D...t...D.t.t...', range(8, 16), .2); return rev(b, .24)
def abyss():    # страх: низкий гул вразнобой, хор без слов сползает вниз, далеко скребёт металл. Петля 32 с
    global N; N = 32 * SR; t = np.arange(N) / SR; L = 32.; f = lambda q: round(q * L) / L; b = np.zeros((N, 2))
    for q, v, w, p in ((32.7, 1.2, .09, 0), (34.6, 1., .12, .2), (46.2, .7, .06, -.3), (49., .6, .09, .3), (69.3, .28, .15, -.5), (98.1, .16, .03, .5), (103.8, .16, .06, -.5)): x = np.sin(TAU * f(q) * t + 2.2 * np.sin(TAU * f(w) * t)) * v * (.7 + .3 * np.sin(TAU * f(w) * t + q)); b += np.stack([x * (1 - p), x * (1 + p)], 1)
    w = lp(noise(L)[:N], 220); w = w / w.std() * (.35 + .35 * np.sin(TAU * 4 / L * t) ** 3); b += np.stack([w, np.roll(w, 9000)], 1)
    for k in range(6):   # голоса: полутон рядом, съезжают на тон
        d = 7.; s = tt(d); e = np.sin(np.pi * s / d) ** 2
        for n, p in ((50, -.6), (51, .6), (56, .1)): h = hz(n + (k % 3) * 2 - 1.6 * s / d + .18 * np.sin(TAU * 4.3 * s + n)); x = sum(np.sin((m + 1) * TAU * np.cumsum(h) / SR + m) / (m + 1) * a for m, a in enumerate((.6, 1, .8, .25, .1))); add(b, .6 + k * 5.2, lp(x, 750) * e, .16, p)
    for k in range(4): d = 3.4; s = tt(d); h = 1240 * (1 + .05 * np.sin(TAU * .4 * s + k)) - 90 * s; x = np.sin(TAU * np.cumsum(h) / SR + 5 * np.sin(TAU * np.cumsum(h * 1.414) / SR)) * (.5 + .5 * np.sin(TAU * 19 * s + 3 * np.sin(TAU * 1.3 * s))) * np.sin(np.pi * s / d) ** 3; add(b, 3.5 + k * 7.9, lp(x, 2600), .05, (-.8, .7, -.3, .9)[k])
    return rev(b, .7, 4)
def mix(*p): n = max(int((o) * SR) + len(x) for o, x in p); y = np.zeros(n); [y.__setitem__(slice(int(o * SR), int(o * SR) + len(x)), y[int(o * SR):int(o * SR) + len(x)] + x) for o, x in p]; return y
E1 = lambda d, k: np.exp(-tt(d) * k); tone = lambda f, d, k: np.sin(TAU * f * tt(d)) * E1(d, k); sweep = lambda a, b, d: np.sin(TAU * np.cumsum(a * (b / a) ** (tt(d) / d)) / SR)
FX = {'card': lambda: hp(noise(.09), 1800) * E1(.09, 60) + tone(210, .09, 60) * .8, 'pick': lambda: hp(noise(.05), 3000) * E1(.05, 90), 'tick': lambda: tone(900, .06, 60) + tone(1350, .06, 70) * .5, 'click': lambda: tak(), 'hit': lambda: mix((0, kick(60, .3)), (0, lp(noise(.2), 2500) * E1(.2, 25) * .8)),
 'shot': lambda: np.tanh(mix((0, noise(.4) * E1(.4, 16)), (0, kick(70, .4) * 2)) * 1.5), 'awp': lambda: np.tanh(mix((0, noise(1.4) * E1(1.4, 5)), (0, kick(45, .6) * 3)) * 1.8), 'boom': lambda: np.tanh(mix((0, lp(noise(1.6), 900) * E1(1.6, 3.5) * 4), (0, kick(36, .8) * 3))), 'flash': lambda: mix((0, noise(.1) * E1(.1, 30)), (0, tone(3400, 1.4, 2.5) * .5)), 'smoke': lambda: lp(noise(.9), 3000) * E1(.9, 4), 'fire': lambda: lp(noise(1.), 1500) * E1(1., 3) * (1 + .5 * np.clip(lp(noise(1.), 14) * 30, -1, 1)),
 'kill': lambda: mix((0, sweep(500, 70, .4) * E1(.4, 6)), (0, hp(noise(.3), 1000) * E1(.3, 18) * .5)), 'coin': lambda: mix((0, tone(1975, .4, 12)), (.07, tone(2637, .5, 9))), 'beat': lambda: mix((0, keys([81, 85, 88, 93], .7)), (0, jing() * 3)), 'heal': lambda: mix(*[(i * .07, tone(hz(76 + n), .5, 8)) for i, n in enumerate((0, 4, 7, 12))]), 'tear': lambda: mix((0, hp(noise(.35), 900) * np.sign(np.sin(TAU * 38 * tt(.35))) * E1(.35, 7)), (.1, sweep(1400, 300, .5) * E1(.5, 6) * .7)), 'dice': lambda: mix(*[(q, tak() * v) for q, v in ((0, 1), (.09, .8), (.16, .9), (.25, .6), (.31, .7), (.4, .4))]),
 'win': lambda: mix(*[(i * B / 4, keys([A + 12 + n, A + 24 + n], 1.2)) for i, n in enumerate((0, 4, 7, 10, 12))]), 'lose': lambda: mix(*[(i * .32, lead([(A + n, .9)])) for i, n in enumerate((7, 6, 4, 1))], (1.2, bass(A - 24, 1.8))), 'ok': lambda: mix((0, keys([76, 80, 83], .5)), (.12, keys([81, 85, 88], .9))), 'bad': lambda: mix((0, bass(40, .3, 5)), (.2, bass(39, .6, 5))), 'panic': lambda: mix((0, sweep(60, 900, 1.2) * tt(1.2)), (0, lp(noise(2.), 500) * E1(2., 1.5) * 2), (1.1, kick(34, .9) * 3)), 'boss': lambda: np.tanh(mix(*[(i * .5, bass(A - 24 + n, 1.2, 5)) for i, n in enumerate((0, 1, -4))], (0, lp(noise(2.2), 400) * E1(2.2, 1.6) * 3))), 'buzz': lambda: np.sign(np.sin(TAU * np.cumsum(190 + 25 * np.sin(TAU * 9 * tt(.5))) / SR)) * np.sin(np.pi * tt(.5) / .5) * .5, 'hurt': lambda: mix((0, kick(80, .3) * 1.5), (0, sweep(300, 120, .3) * E1(.3, 9)))}
def thump(p, d):   # удар сердца: низ для колонок, обертоны, чтобы было слышно и на ноутбуке
    t = tt(d); h = p * (1 + 1.1 * np.exp(-t * 45)); ph = TAU * np.cumsum(h) / SR; return lp((np.sin(ph) + .55 * np.sin(2 * ph) + .35 * np.sin(3 * ph) + .15 * np.sin(5 * ph)) * np.exp(-t * 13) * np.minimum(1, t / .006), 420)
def breathy(sy, d, p):   # шёпот: шум через гласные, слова не разобрать
    x = np.zeros(int(d * SR)); t0 = 0.
    for k in range(sy):
        l = g.uniform(.11, .26); f1, f2 = [(700, 1200), (320, 2300), (500, 900), (300, 700), (450, 1900)][g.integers(5)]; n = noise(l); e = np.sin(np.pi * tt(l) / l) ** .7; v = (hp(lp(n, f1 * 1.25, 3), f1 * .8, 3) * 1.2 + hp(lp(n, f2 * 1.15, 3), f2 * .88, 3) * 1.6) * e; q = int(t0 * SR)
        if g.random() < .6: c = noise(.09); v[:len(c)] += hp(c, 4200)[:len(v)] * np.sin(np.pi * tt(.09) / .09)[:len(v)] * .5
        v = v[:max(0, len(x) - q)]; x[q:q + len(v)] += v; t0 += l * g.uniform(.75, 1.15)
    y = np.stack([x * (1 - p), x * (1 + p)], 1); return rev(y, .5, 2.)
def wet(d, n, lo=300, hi=2400):   # влажные щелчки рвущейся ткани
    x = np.zeros(int(d * SR))
    for _ in range(n): l = g.uniform(.008, .03); c = lp(noise(l + .01), g.uniform(lo, hi)) * np.exp(-tt(l + .01) * 140); q = int(g.uniform(0, d - .05) * SR); x[q:q + len(c)] += c * g.uniform(.4, 1.4)
    return x
def howl(d=2.6):   # крик глубины: много глоток сразу
    t = tt(d); y = np.zeros((len(t), 2))
    for k in range(9): h = (180 + 95 * k) * (1 + .9 * np.exp(-((t - .28) / .2) ** 2)) * np.exp(-.28 * t) * (1 + .03 * np.sin(TAU * (6 + k) * t + k)); r = lp(noise(d), 60); x = np.sin(TAU * np.cumsum(h * (1 + .05 * r / r.std())) / SR); x = np.tanh(x * 3 + .6 * np.sin(2.01 * TAU * np.cumsum(h) / SR)); p = g.uniform(-.7, .7); y += np.stack([x * (1 - p), x * (1 + p)], 1) / (1 + k * .25)
    e = np.minimum(1, t / .03) * np.exp(-1.25 * t); y = y * e[:, None] + (lp(noise(d), 3800) * e * 1.6)[:, None]; q = kick(34, 1.2) * 5; y[:len(q)] += q[:, None]; return rev(np.tanh(y * .8), .35, 2.5)
def glug(n, d):
    x = np.zeros(int(d * SR))
    for _ in range(n): l = g.uniform(.05, .13); f0 = g.uniform(160, 520); s = tt(l); c = np.sin(TAU * np.cumsum(f0 * (1 + 1.6 * s / l)) / SR) * np.sin(np.pi * s / l); q = int(g.uniform(0, d - .15) * SR); x[q:q + len(c)] += c * g.uniform(.3, 1)
    return x
FX.update({'heart': lambda: np.tanh(mix((0, thump(58, .34)), (.25, thump(47, .4) * .8)) * 2.2), 'whisper0': lambda: breathy(9, 2.6, -.8), 'whisper1': lambda: breathy(6, 2., .8), 'whisper2': lambda: breathy(12, 3.2, .1), 'panic': howl,
 'creak': lambda: lp(np.sin(TAU * np.cumsum(70 + 60 * tt(2.2) + 25 * np.sin(TAU * .9 * tt(2.2))) / SR) ** 15 * (1 + .4 * lp(noise(2.2), 9)[:len(tt(2.2))]) * np.sin(np.pi * tt(2.2) / 2.2), 1500),
 'strain': lambda: mix((0, wet(.95, 90) * np.linspace(.25, 1.3, int(.95 * SR))), (0, lp(np.sin(TAU * np.cumsum(120 + 260 * tt(.95) ** 2) / SR) ** 9, 1600) * np.linspace(0, .7, len(tt(.95))))), 'rip': lambda: np.tanh(mix((0, hp(noise(.05), 1500) * E1(.05, 60) * 2.5), (0, wet(.55, 120, 500, 5200) * E1(.55, 5) * 2.2), (.0, kick(70, .3) * 1.6), (.1, lp(noise(.5), 700) * E1(.5, 7) * 1.4)) * 1.3),
 'drip': lambda: mix((0, glug(1, .3)), (.0, tone(620, .2, 26) * .4)), 'glug': lambda: glug(9, 1.2), 'drown': lambda: mix((0, glug(46, 3.2) * np.linspace(1.2, .1, int(3.2 * SR))), (0, lp(noise(3.4), 260) * np.sin(np.pi * tt(3.4) / 3.4) * 1.5)), 'open': lambda: mix((0, wet(.5, 40, 200, 1500) * 1.2), (.05, lp(sweep(90, 38, 1.2) * E1(1.2, 2.2), 300) * 1.5))})
TRACKS = dict(menu=menu, fight0=fight0, fight1=fight1, fight2=fight2, fight3=fight3, boss0=boss0, boss1=boss1, shop=shop, abyss=abyss, fight4=fight4, fight5=fight5, fight6=fight6, fight7=fight7, boss2=boss2, doors=doors, shop2=shop2)
def one(n):
    global g; g = np.random.default_rng(len(n) * 7 + ord(n[-1])); x = TRACKS[n](); eq = lambda q: np.interp(np.log(np.maximum(q, 20)), np.log([20, 90, 160, 400, 700, 4500, 9000, 20000]), [.36, .40, .55, 1.0, 1.9, 2.1, 1.9, 1.6]); x = x if n == 'abyss' else np.stack([fft(x[:, 0], eq), fft(x[:, 1], eq)], 1); x = hp(x[:, 0], 28)[:, None] * [1, 0] + hp(x[:, 1], 28)[:, None] * [0, 1]; x = x / np.sqrt((x ** 2).mean()) * {'menu': .13, 'shop': .14, 'shop2': .14, 'doors': .13, 'abyss': .15}.get(n, .19); x = np.tanh(x * 1.15) / 1.15
    with wave.open(f'{OUT}/m_{n}.wav', 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
    return n
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); tempo(90)
    if len(sys.argv) < 3:
        for n, f in FX.items(): save(n, f(), .7)
    if sys.argv[2:3] == ['звуки']: [save(n, FX[n](), .7) for n in sys.argv[3:]]; sys.exit()
    from multiprocessing import Pool
    with Pool(6) as p: print('ГОТОВО', p.map(one, sys.argv[2:] or list(TRACKS)))
