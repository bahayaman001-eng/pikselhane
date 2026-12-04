"""Format: bead board (Galton / plinko). Hundreds of beads fall into numbered bins; guess the fullest bin. No trails."""
import math, colorsys, os
import numpy as np
import skia
from common import *

TITLES = [('Hangi kutu en çok dolar?', 'Tahminini yoruma yaz!'), ('Kazanan kutu hangisi?', 'Bir numara seç, yoruma yaz!'),
          ('Şansına güveniyor musun?', 'En çok dolacak kutuyu tahmin et!')]
SUB, G, R = 6, 1800.0, 9
PEG_R = 10


def setup(seed):
    rng = np.random.default_rng(seed)
    nb = int(rng.choice([7, 9]))
    rows = int(rng.integers(9, 13))
    bw = (W - 120) / nb
    pegs = []
    top = 520; dy = 62
    for r in range(rows):
        k = r + 3
        sp = min(bw, (W - 160) / (k + 1))
        for j in range(k):
            pegs.append((W / 2 + (j - (k - 1) / 2) * sp, top + r * dy))
    bins_top = top + rows * dy + 40
    n = int(rng.integers(220, 300))
    return dict(rng=rng, nb=nb, bw=bw, pegs=pegs, bins_top=bins_top, n=n, hue=rng.uniform(0, 1),
                title=TITLES[int(rng.integers(len(TITLES)))], spawn=float(rng.uniform(11, 15)))


def simulate(seed):
    S = setup(seed); rng = np.random.default_rng(seed + 21)
    pegs = S['pegs']; rows = {}
    for p in pegs:
        rows.setdefault(int(p[1] // 60), []).append(p)
    nb, bw, btop = S['nb'], S['bw'], S['bins_top']; floor = H - 140
    pos = np.zeros((S['n'], 2)); vel = np.zeros((S['n'], 2)); state = np.zeros(S['n'], int)  # 0 wait,1 fall,2 settled
    born = np.arange(S['n']) / S['spawn']
    counts = [0] * nb; stack = [0] * nb; settle_pos = {}
    frames, ticks = [], []; t = 0.0; dt = 1 / FPS / SUB; done_t = None
    while True:
        for _ in range(SUB):
            t += dt
            for i in range(S['n']):
                if state[i] == 0 and t >= born[i]:
                    state[i] = 1; pos[i] = (W / 2 + rng.uniform(-6, 6), 420); vel[i] = (rng.uniform(-20, 20), 0)
                if state[i] != 1:
                    continue
                vel[i][1] += G * dt; pos[i] += vel[i] * dt
                x, y = pos[i]
                if y < btop:
                    for k in (int(y // 60) - 1, int(y // 60), int(y // 60) + 1):
                        for (px, py) in rows.get(k, ()):
                            dx, dy_ = x - px, y - py; d = math.hypot(dx, dy_)
                            if d < PEG_R + R and d > 0:
                                nx, ny = dx / d, dy_ / d
                                pos[i] = (px + nx * (PEG_R + R), py + ny * (PEG_R + R))
                                vn = vel[i][0] * nx + vel[i][1] * ny
                                if vn < 0:
                                    vel[i] -= 1.45 * vn * np.array([nx, ny]); vel[i][0] += rng.normal(0, 30)
                                    vel[i] *= 0.75
                                    if rng.uniform() < 0.25:
                                        ticks.append(t)
                else:
                    b = int(min(nb - 1, max(0, (x - 60) // bw)))
                    cx = 60 + (b + 0.5) * bw
                    pos[i][0] += (cx - x) * 0.0  # stay in lane
                    lo, hi = 60 + b * bw + R + 4, 60 + (b + 1) * bw - R - 4
                    if x < lo: pos[i][0] = lo; vel[i][0] = abs(vel[i][0]) * 0.3
                    if x > hi: pos[i][0] = hi; vel[i][0] = -abs(vel[i][0]) * 0.3
                    per_row = max(1, int((bw - 8) // (2 * R)))
                    level = stack[b] // per_row
                    land = floor - R - level * (2 * R - 1)
                    if pos[i][1] >= land:
                        col = stack[b] % per_row
                        settle_pos[i] = (60 + b * bw + 4 + R + col * 2 * R + ((bw - 8) - per_row * 2 * R) / 2, land)
                        stack[b] += 1; counts[b] += 1; state[i] = 2; pos[i] = settle_pos[i]
        frames.append((pos.copy(), state.copy(), list(counts), t))
        if done_t is None and (state == 2).all():
            done_t = t
        if (done_t is not None and t > done_t + 3.0) or t > 45:
            break
    return S, frames, ticks, done_t


def good(seed):
    S, frames, ticks, done = simulate(seed)
    if done is None or not (16 <= done <= 32):
        return None
    c = frames[-1][2]; srt = sorted(c, reverse=True)
    if srt[0] == srt[1] or srt[0] - srt[1] > 8:
        return None
    return dict(format='galton', seed=seed, bins=S['nb'], beads=S['n'], winner_bin=c.index(max(c)) + 1,
                counts=c, title_on_screen=S['title'][0], end_seconds=round(done, 1))


def render(seed, out):
    S, frames, ticks, done = simulate(seed)
    nb, bw, btop = S['nb'], S['bw'], S['bins_top']; floor = H - 140
    win = frames[-1][2].index(max(frames[-1][2]))

    def bcol(b, l=0.6):
        r, g, bb = colorsys.hls_to_rgb((S['hue'] + b / nb * 0.8) % 1, l, 0.85)
        return skia.Color(int(r * 255), int(g * 255), int(bb * 255))

    def draw(c, fi):
        pos, st, cnt, tf = frames[fi]
        c.clear(skia.Color(14, 14, 26))
        text(c, S['title'][0], W / 2, 200, 74)
        if done is None or tf < done:
            text(c, S['title'][1], W / 2, 290, 46, 0xFFFFD84A)
        pp = skia.Paint(AntiAlias=True, Color=skia.Color(225, 225, 245))
        for (px, py) in S['pegs']:
            c.drawCircle(px, py, PEG_R, pp)
        wall = skia.Paint(AntiAlias=True, Color=skia.Color(90, 90, 140), StrokeWidth=6)
        for b in range(nb + 1):
            x = 60 + b * bw; c.drawLine(x, btop + 30, x, floor, wall)
        c.drawLine(56, floor, W - 56, floor, wall)
        for i in range(len(pos)):
            if st[i] == 0:
                continue
            x, y = pos[i]
            b = int(min(nb - 1, max(0, (x - 60) // bw))) if y > btop else int(min(nb - 1, max(0, (x - 60) // bw)))
            c.drawCircle(x, y, R, skia.Paint(AntiAlias=True, Color=bcol(b) if y > btop else 0xFFFFE070))
        for b in range(nb):
            x = 60 + (b + 0.5) * bw
            text(c, str(b + 1), x, floor + 60, 44, bcol(b, 0.7))
            text(c, str(cnt[b]), x, btop + 10, 34, 0xFFDDDDEE)
        if done is not None and tf > done:
            x = 60 + win * bw
            c.drawRect(skia.Rect(x + 3, btop + 30, x + bw - 3, floor), skia.Paint(AntiAlias=True, Color=0xFFFFFFFF, Style=skia.Paint.kStroke_Style, StrokeWidth=8))
            sc = 1 + 0.3 * max(0, 1 - (tf - done) / 0.25)
            c.save(); c.translate(W / 2, 330); c.scale(sc, sc)
            text(c, f'KAZANAN: {win + 1}. KUTU', 0, 0, 64, bcol(win, 0.65), stroke=8); c.restore()

    vtmp = out[:-4] + '.v.mp4'; proc = open_writer(vtmp); surf = skia.Surface(W, H)
    for fi in range(len(frames)):
        draw(surf.getCanvas(), fi); proc.stdin.write(frame_bytes(surf))
    proc.stdin.close(); proc.wait()
    rng = np.random.default_rng(seed + 4)
    dur = len(frames) / FPS; nS = int(SR * dur); buf = np.zeros(nS + SR * 3)
    last = -1
    for th in ticks:
        if th - last < 0.025:
            continue
        last = th; i = int(th * SR); tk = np.arange(int(SR * 0.05)) / SR
        buf[i:i + len(tk)] += 0.12 * np.sin(2 * np.pi * rng.uniform(1500, 2600) * tk) * np.exp(-tk * 80)
    pt = np.arange(nS) / SR
    buf[:nS] += 0.04 * (np.sin(2 * np.pi * 110 * pt) + np.sin(2 * np.pi * 164.8 * pt)) * np.minimum(1, pt)
    if done:
        s = sum(pluck(f, 2.0, 0.3, 0.7) for f in (523.3, 659.3, 784.0, 1046.5)); i = int(done * SR); buf[i:i + len(s)] += s
    wav = out[:-4] + '.wav'; write_wav(wav, buf[:nS]); mux(vtmp, wav, out); os.remove(vtmp); os.remove(wav)
    return dur
