"""Format 3: 'find the different colour' puzzle, 3 levels with countdown + reveal."""
import math, colorsys, os
import numpy as np
import skia
from common import *

HEADS = [('Farklı rengi bul!', 'Her seviyede 5 saniyen var'), ('Gözlerine güveniyor musun?', 'Farklı olanı 5 saniyede bul'),
         ('Sadece %1 bulabiliyor!', 'Farklı rengi yakala')]
INTRO, LEVEL_T, REVEAL_T, OUTRO = 1.2, 5.0, 1.8, 2.5


def params(seed):
    rng = np.random.default_rng(seed)
    levels = []
    for li, (n, delta) in enumerate([(4, 0.13), (5, 0.085), (6, 0.055)]):
        h = rng.uniform(0, 1); s = rng.uniform(0.55, 0.85); l = rng.uniform(0.45, 0.6)
        sign = 1 if rng.uniform() < 0.5 else -1
        levels.append(dict(n=n, base=(h, l, s), odd=(h, l + sign * delta, s), pos=int(rng.integers(n * n))))
    return dict(levels=levels, shape='circle' if rng.uniform() < 0.6 else 'square',
                head=HEADS[int(rng.integers(len(HEADS)))], bg=[(14, 14, 24), (18, 14, 30), (10, 18, 26)][int(rng.integers(3))])


def good(seed):
    P = params(seed)
    return dict(format='puzzle', seed=seed, levels=3, grid_sizes=[l['n'] for l in P['levels']],
                title_on_screen=P['head'][0], duration_seconds=round(INTRO + 3 * (LEVEL_T + REVEAL_T) + OUTRO, 1))


def rgb(hls):
    r, g, b = colorsys.hls_to_rgb(hls[0], min(0.95, max(0.05, hls[1])), hls[2])
    return skia.Color(int(r * 255), int(g * 255), int(b * 255))


def render(seed, out):
    P = params(seed)
    total = INTRO + 3 * (LEVEL_T + REVEAL_T) + OUTRO
    nfr = int(total * FPS)
    ticks, dings = [], []

    def phase(t):
        if t < INTRO:
            return ('intro', 0, t)
        t2 = t - INTRO
        for li in range(3):
            if t2 < LEVEL_T:
                return ('play', li, t2)
            t2 -= LEVEL_T
            if t2 < REVEAL_T:
                return ('reveal', li, t2)
            t2 -= REVEAL_T
        return ('outro', 2, t2)

    for li in range(3):
        t0 = INTRO + li * (LEVEL_T + REVEAL_T)
        ticks += [t0 + k for k in range(5)]
        dings.append(t0 + LEVEL_T)

    def draw(c, t):
        ph, li, lt = phase(t)
        c.clear(skia.Color(*P['bg']))
        text(c, P['head'][0], W / 2, 260, 74)
        text(c, P['head'][1], W / 2, 350, 44, 0xFFB8C0FF)
        if ph == 'outro':
            a = min(1, lt / 0.3)
            text(c, 'Kaçını buldun?', W / 2, 900, 110, skia.Color4f(1, 0.85, 0.2, a).toColor(), stroke=10)
            text(c, '1, 2 yoksa 3 mü?', W / 2, 1040, 64, skia.Color4f(1, 1, 1, a).toColor())
            text(c, 'Yoruma yaz', W / 2, 1160, 54, skia.Color4f(0.27, 0.86, 0.9, a).toColor())
            return
        L = P['levels'][li]; n = L['n']
        text(c, f'SEVİYE {li + 1}', W / 2, 520, 64, 0xFFFFD84A)
        size = 900; x0 = (W - size) / 2; y0 = 600; cell = size / n; rad = cell * 0.40
        reveal = ph == 'reveal'
        for k in range(n * n):
            cx = x0 + (k % n + 0.5) * cell; cy = y0 + (k // n + 0.5) * cell
            col = rgb(L['odd'] if k == L['pos'] else L['base'])
            pt = skia.Paint(AntiAlias=True, Color=col)
            if reveal and k != L['pos']:
                pt.setAlphaf(0.25)
            if ph == 'intro':
                sc = min(1, t / INTRO * 1.4)
                pt.setAlphaf(sc)
            if P['shape'] == 'circle':
                c.drawCircle(cx, cy, rad, pt)
            else:
                c.drawRoundRect(skia.Rect(cx - rad, cy - rad, cx + rad, cy + rad), rad * 0.25, rad * 0.25, pt)
            if reveal and k == L['pos']:
                pulse = 1 + 0.08 * math.sin(lt * 12)
                c.drawCircle(cx, cy, rad * 1.25 * pulse, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                             StrokeWidth=10, Color=0xFFFFFFFF))
        # countdown bar + number
        by = 1580
        c.drawRoundRect(skia.Rect(140, by, W - 140, by + 26), 13, 13, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(60, 255, 255, 255)))
        if ph == 'play':
            fr = 1 - lt / LEVEL_T
            colr = skia.Color(60, 220, 120) if fr > 0.4 else (skia.Color(255, 205, 40) if fr > 0.2 else skia.Color(255, 70, 85))
            c.drawRoundRect(skia.Rect(140, by, 140 + (W - 280) * fr, by + 26), 13, 13, skia.Paint(AntiAlias=True, Color=colr))
            text(c, str(int(math.ceil(LEVEL_T - lt))), W / 2, 1760, 120)
        elif ph == 'reveal':
            text(c, 'İŞTE BURADA!', W / 2, 1740, 90, 0xFF3CDC78, stroke=8)

    vtmp = out[:-4] + '.v.mp4'
    proc = open_writer(vtmp); surf = skia.Surface(W, H)
    for fi in range(nfr):
        draw(surf.getCanvas(), fi / FPS); proc.stdin.write(frame_bytes(surf))
    proc.stdin.close(); proc.wait()
    n = int(SR * total); buf = np.zeros(n + SR * 3)
    tk = np.arange(int(SR * 0.09)) / SR
    tick = 0.4 * np.sin(2 * np.pi * 1050 * tk) * np.exp(-tk * 55)
    for i, tt in enumerate(ticks):
        j = int(tt * SR); buf[j:j + len(tick)] += tick * (1.4 if i % 5 == 4 else 1)
    for tt in dings:
        s = sum(pluck(f, 1.4, 0.3, 0.6) for f in (659.3, 784.0, 1046.5)); j = int(tt * SR); buf[j:j + len(s)] += s
    # soft pad under the whole clip
    pt = np.arange(n) / SR
    buf[:n] += 0.05 * (np.sin(2 * np.pi * 130.8 * pt) + np.sin(2 * np.pi * 196.0 * pt) + 0.6 * np.sin(2 * np.pi * 261.6 * pt)) * np.minimum(1, pt / 1.0)
    s = sum(pluck(f, 2.0, 0.3, 0.7) for f in (523.3, 659.3, 784.0, 1046.5)); j = int((total - OUTRO) * SR); buf[j:j + len(s)] += s
    wav = out[:-4] + '.wav'; write_wav(wav, buf[:n]); mux(vtmp, wav, out)
    os.remove(vtmp); os.remove(wav)
    return total
