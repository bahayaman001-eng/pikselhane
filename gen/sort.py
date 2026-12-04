"""Format: colour bars sorting themselves with a sorting algorithm; every step plays a tone."""
import math, colorsys, os
import numpy as np
import skia
from common import *

ALGOS = {'insertion': 'Insertion Sort', 'selection': 'Selection Sort', 'quick': 'Quick Sort', 'merge': 'Merge Sort',
         'cocktail': 'Cocktail Sort', 'shell': 'Shell Sort', 'heap': 'Heap Sort'}
TITLES = ['Renkler sıraya giriyor', 'Sesi aç, sonuna kadar izle', 'Bu karmaşa düzene giriyor']


def ops_for(algo, a):
    a = list(a); ops = []  # (kind, i, j) kind: 'cmp' or 'set' (set index i to value j)
    def sw(i, j):
        a[i], a[j] = a[j], a[i]; ops.append(('set', i, a[i])); ops.append(('set', j, a[j]))
    n = len(a)
    if algo == 'insertion':
        for i in range(1, n):
            j = i
            while j > 0:
                ops.append(('cmp', j, j - 1))
                if a[j - 1] > a[j]: sw(j, j - 1); j -= 1
                else: break
    elif algo == 'selection':
        for i in range(n):
            m = i
            for j in range(i + 1, n):
                ops.append(('cmp', j, m))
                if a[j] < a[m]: m = j
            if m != i: sw(i, m)
    elif algo == 'cocktail':
        lo, hi, ch = 0, n - 1, True
        while ch:
            ch = False
            for i in range(lo, hi):
                ops.append(('cmp', i, i + 1))
                if a[i] > a[i + 1]: sw(i, i + 1); ch = True
            hi -= 1
            for i in range(hi, lo, -1):
                ops.append(('cmp', i, i - 1))
                if a[i - 1] > a[i]: sw(i, i - 1); ch = True
            lo += 1
    elif algo == 'shell':
        gap = n // 2
        while gap:
            for i in range(gap, n):
                j = i
                while j >= gap:
                    ops.append(('cmp', j, j - gap))
                    if a[j - gap] > a[j]: sw(j, j - gap); j -= gap
                    else: break
            gap //= 2
    elif algo == 'quick':
        def qs(lo, hi):
            if lo >= hi: return
            p = a[hi]; i = lo
            for j in range(lo, hi):
                ops.append(('cmp', j, hi))
                if a[j] < p: sw(i, j); i += 1
            sw(i, hi); qs(lo, i - 1); qs(i + 1, hi)
        qs(0, n - 1)
    elif algo == 'merge':
        def ms(lo, hi):
            if hi - lo < 1: return
            mid = (lo + hi) // 2; ms(lo, mid); ms(mid + 1, hi)
            L, Rr = a[lo:mid + 1], a[mid + 1:hi + 1]; i = j = 0; k = lo
            while i < len(L) and j < len(Rr):
                ops.append(('cmp', lo + i, mid + 1 + j))
                if L[i] <= Rr[j]: a[k] = L[i]; i += 1
                else: a[k] = Rr[j]; j += 1
                ops.append(('set', k, a[k])); k += 1
            for v in L[i:] + Rr[j:]:
                a[k] = v; ops.append(('set', k, v)); k += 1
        ms(0, n - 1)
    elif algo == 'heap':
        def sift(s, e):
            r = s
            while 2 * r + 1 <= e:
                c = 2 * r + 1; sw_ = r
                ops.append(('cmp', sw_, c))
                if a[sw_] < a[c]: sw_ = c
                if c + 1 <= e:
                    ops.append(('cmp', sw_, c + 1))
                    if a[sw_] < a[c + 1]: sw_ = c + 1
                if sw_ == r: return
                sw(r, sw_); r = sw_
        for s in range((n - 2) // 2, -1, -1): sift(s, n - 1)
        for e in range(n - 1, 0, -1): sw(e, 0); sift(0, e - 1)
    assert a == sorted(a)
    return ops


def setup(seed):
    rng = np.random.default_rng(seed)
    algo = list(ALGOS)[int(rng.integers(len(ALGOS)))]
    n = int(rng.choice([40, 48, 56, 64])) if algo in ('quick', 'merge', 'heap', 'shell') else int(rng.choice([28, 32, 36]))
    arr = list(rng.permutation(n))
    return dict(algo=algo, n=n, arr=arr, hue=rng.uniform(0, 1), title=TITLES[int(rng.integers(len(TITLES)))],
                style='bars' if rng.uniform() < 0.6 else 'ring')


def good(seed):
    S = setup(seed)
    return dict(format='sort', seed=seed, algorithm=ALGOS[S['algo']], bars=S['n'], style=S['style'],
                title_on_screen=S['title'], ops=len(ops_for(S['algo'], S['arr'])))


def render(seed, out):
    S = setup(seed); n = S['n']; ops = ops_for(S['algo'], S['arr'])
    SORT_T, INTRO, END = 18.0, 1.0, 3.5
    total = INTRO + SORT_T + END; nfr = int(total * FPS); per = len(ops) / (SORT_T * FPS)
    state = list(S['arr']); oi = 0; tones = []; frames_state = []

    def col(v, l=0.58):
        r, g, b = colorsys.hls_to_rgb((S['hue'] + v / n * 0.85) % 1, l, 0.85)
        return skia.Color(int(r * 255), int(g * 255), int(b * 255))

    surf = skia.Surface(W, H); vtmp = out[:-4] + '.v.mp4'; proc = open_writer(vtmp)
    acc = 0.0
    for fi in range(nfr):
        t = fi / FPS; hl = set()
        if INTRO <= t < INTRO + SORT_T:
            acc += per; k = int(acc); acc -= k
            for _ in range(k):
                if oi >= len(ops): break
                kind, i, j = ops[oi]; oi += 1
                if kind == 'set': state[i] = j; hl.add(i)
                else: hl.update((i, j))
                if len(tones) == 0 or t - tones[-1][0] > 1 / 45:
                    tones.append((t, state[i] if kind == 'set' else state[i]))
        elif t >= INTRO + SORT_T and oi < len(ops):
            for kind, i, j in ops[oi:]:
                if kind == 'set': state[i] = j
            oi = len(ops)
        sweep = None
        if t >= INTRO + SORT_T:
            sweep = (t - INTRO - SORT_T) / 1.2 * n
            k = int(sweep)
            if 0 <= k < n and (not tones or t - tones[-1][0] > 1 / 40):
                tones.append((t, k))
        c = surf.getCanvas(); c.clear(skia.Color(12, 12, 22))
        text(c, S['title'], W / 2, 230, 74)
        text(c, ALGOS[S['algo']], W / 2, 320, 46, 0xFFB8C0FF)
        if S['style'] == 'bars':
            x0, x1, base, top = 70, W - 70, 1600, 520; bw = (x1 - x0) / n
            for i, v in enumerate(state):
                h = (v + 1) / n * (base - top)
                done = sweep is not None and i < sweep
                pt = skia.Paint(AntiAlias=True, Color=0xFFFFFFFF if (i in hl and not done) else col(v, 0.68 if done else 0.58))
                c.drawRect(skia.Rect(x0 + i * bw + 1.5, base - h, x0 + (i + 1) * bw - 1.5, base), pt)
        else:
            cx, cy, r0, r1 = W / 2, 1060, 120, 470
            for i, v in enumerate(state):
                a0 = -90 + i * 360 / n; rr = r0 + (v + 1) / n * (r1 - r0)
                done = sweep is not None and i < sweep
                pt = skia.Paint(AntiAlias=True, Color=0xFFFFFFFF if (i in hl and not done) else col(v, 0.68 if done else 0.58))
                path = skia.Path(); path.moveTo(cx, cy)
                path.arcTo(skia.Rect(cx - rr, cy - rr, cx + rr, cy + rr), a0, 360 / n - 0.6, False); path.close()
                c.drawPath(path, pt)
            c.drawCircle(cx, cy, r0 - 10, skia.Paint(AntiAlias=True, Color=skia.Color(12, 12, 22)))
        if t >= INTRO + SORT_T + 1.3:
            text(c, 'TAMAMLANDI!', W / 2, 1760, 100, 0xFF3CDC78, stroke=8)
        proc.stdin.write(frame_bytes(surf))
    proc.stdin.close(); proc.wait()
    nS = int(SR * total); buf = np.zeros(nS + SR)
    tk = np.arange(int(SR * 0.07)) / SR
    for (t, v) in tones:
        f = 220 * 2 ** ((v / n) * 2.5); i = int(t * SR)
        s = 0.22 * (np.sin(2 * np.pi * f * tk) + 0.3 * np.sin(4 * np.pi * f * tk)) * np.exp(-tk * 30) * np.minimum(1, tk * 800)
        buf[i:i + len(s)] += s
    s = sum(pluck(f, 2.0, 0.3, 0.7) for f in (523.3, 659.3, 784.0, 1046.5)); i = int((INTRO + SORT_T + 1.3) * SR); buf[i:i + len(s)] += s
    wav = out[:-4] + '.wav'; write_wav(wav, buf[:nS]); mux(vtmp, wav, out); os.remove(vtmp); os.remove(wav)
    return total
