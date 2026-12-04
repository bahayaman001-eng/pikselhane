"""Format: hypnotic loop (pendulum wave / orbits). Everything starts aligned and realigns exactly at the end = seamless loop."""
import math, colorsys, os
import numpy as np
import skia
from common import *

TITLES = ['Sonunda hepsi hizalanıyor', 'Bu döngüyü bitiremeyeceksin', 'Sesi aç ve rahatla', 'Kaç kez izledin?']
SCALE = [0, 2, 4, 7, 9]  # major pentatonic steps


def setup(seed):
    rng = np.random.default_rng(seed)
    return dict(style='pendulum' if rng.uniform() < 0.5 else 'orbit', n=int(rng.integers(12, 19)),
                K=int(rng.integers(10, 17)), Tc=float(rng.choice([20, 22, 24])), hue=rng.uniform(0, 1),
                title=TITLES[int(rng.integers(len(TITLES)))], root=float(rng.choice([196.0, 220.0, 246.9, 261.6])),
                connect=bool(rng.uniform() < 0.6))


def good(seed):
    S = setup(seed)
    return dict(format='loop', seed=seed, style=S['style'], dots=S['n'], loop_seconds=S['Tc'], title_on_screen=S['title'])


def render(seed, out):
    S = setup(seed); n, K, Tc = S['n'], S['K'], S['Tc']
    freqs = [(K + k) / Tc for k in range(n)]  # cycles per second; all integer cycles in Tc
    nfr = int(Tc * FPS)

    def col(k, l=0.6):
        r, g, b = colorsys.hls_to_rgb((S['hue'] + k / n * 0.9) % 1, l, 0.9)
        return skia.Color(int(r * 255), int(g * 255), int(b * 255))

    notes = []
    for k in range(n):
        f = freqs[k]
        for c in range(int(f * Tc) + 1):
            t = c / f
            if t < Tc - 1e-6:
                notes.append((t, k))
    surf = skia.Surface(W, H); vtmp = out[:-4] + '.v.mp4'; proc = open_writer(vtmp)
    for fi in range(nfr):
        t = fi / FPS; c = surf.getCanvas(); c.clear(skia.Color(10, 10, 20))
        text(c, S['title'], W / 2, 230, 72)
        pts = []
        if S['style'] == 'pendulum':
            top, bot, A = 420, 1700, 400
            for k in range(n):
                y = top + (k + 0.5) * (bot - top) / n
                x = W / 2 + A * math.cos(2 * math.pi * freqs[k] * t)
                c.drawLine(W / 2 - A, y, W / 2 + A, y, skia.Paint(AntiAlias=True, Color=skia.Color(30, 30, 52), StrokeWidth=4))
                pts.append((x, y))
        else:
            cx, cy = W / 2, 1060
            for k in range(n):
                r = 60 + k * (420 / max(1, n - 1))
                c.drawCircle(cx, cy, r, skia.Paint(AntiAlias=True, Color=skia.Color(30, 30, 52), Style=skia.Paint.kStroke_Style, StrokeWidth=3))
                a = -math.pi / 2 + 2 * math.pi * freqs[k] * t
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        if S['connect']:
            path = skia.Path(); path.moveTo(*pts[0])
            for p in pts[1:]:
                path.lineTo(*p)
            c.drawPath(path, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(110, 255, 255, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=3))
        for k, (x, y) in enumerate(pts):
            ph = (freqs[k] * t) % 1; flash = max(0, 1 - min(ph, 1 - ph) * 12)
            c.drawCircle(x, y, 26 + 10 * flash, skia.Paint(AntiAlias=True, Color=col(k), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8 + 10 * flash)))
            c.drawCircle(x, y, 20, skia.Paint(AntiAlias=True, Color=col(k, 0.62 + 0.25 * flash)))
        if t > Tc - 2.2:
            text(c, 'Yine hizalandılar!', W / 2, 1820, 64, 0xFFFFD84A)
        else:
            text(c, 'Hepsi aynı anda başladı...', W / 2, 1820, 46, 0xFF9FA6D8)
        proc.stdin.write(frame_bytes(surf))
    proc.stdin.close(); proc.wait()
    nS = int(SR * Tc); buf = np.zeros(nS + SR * 2)
    for (t, k) in notes:
        step = SCALE[k % 5] + 12 * (k // 5)
        f = S['root'] * 2 ** (step / 12); s = pluck(f, 0.7, 0.16, 0.8); i = int(t * SR); buf[i:i + len(s)] += s
    # make the tail wrap into the head so the loop is seamless in sound too
    tail = buf[nS:].copy(); buf[:len(tail)] += tail
    wav = out[:-4] + '.wav'; write_wav(wav, buf[:nS]); mux(vtmp, wav, out); os.remove(vtmp); os.remove(wav)
    return Tc
