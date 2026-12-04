"""Format: arena battle. Balls with spinning swords; a sword tip that touches another ball takes 1 HP. Last one wins. No trails."""
import math, os
import numpy as np
import skia
from common import *

PALETTE = [('KIRMIZI', (255, 70, 85)), ('MAVİ', (60, 150, 255)), ('YEŞİL', (60, 220, 120)), ('SARI', (255, 205, 40)),
           ('MOR', (170, 100, 255)), ('TURUNCU', (255, 140, 40)), ('PEMBE', (255, 110, 190)), ('TURKUAZ', (60, 220, 230))]
CLASH = [{'KIRMIZI', 'PEMBE'}, {'KIRMIZI', 'TURUNCU'}, {'MAVİ', 'TURKUAZ'}, {'SARI', 'TURUNCU'}, {'MOR', 'PEMBE'}]
TITLES = ['Son kalan kazanır!', 'Arena savaşı başlıyor!', 'Kim hayatta kalacak?']
CX, CY, AR, BR, SUB = W / 2, 1060, 470, 46, 8


def setup(seed):
    rng = np.random.default_rng(seed)
    n = int(rng.choice([3, 4, 4, 5]))
    while True:
        rs = [PALETTE[i] for i in rng.permutation(len(PALETTE))[:n]]
        if not any(c <= {r[0] for r in rs} for c in CLASH):
            break
    hp = int(rng.choice([6, 8, 10]))
    return rng, n, rs, hp, TITLES[int(rng.integers(len(TITLES)))], float(rng.uniform(560, 720))


def simulate(seed, max_t=45):
    rng, n, rs, hp0, title, speed = setup(seed)
    pos = np.array([[CX + 260 * math.cos(2 * math.pi * i / n + 0.3), CY + 260 * math.sin(2 * math.pi * i / n + 0.3)] for i in range(n)])
    ang = rng.uniform(0, 2 * math.pi, n)
    vel = np.stack([np.cos(ang), np.sin(ang)], 1) * speed
    swa = rng.uniform(0, 2 * math.pi, n); sws = rng.uniform(3.0, 4.5, n) * rng.choice([-1, 1], n)
    hp = [hp0] * n; alive = [True] * n; cool = np.zeros((n, n))
    frames, events = [], []; t = 0.0; dt = 1 / FPS / SUB; end = None; L = BR + 62
    while True:
        for _ in range(SUB):
            t += dt; swa += sws * dt; cool -= dt
            for i in range(n):
                if not alive[i]:
                    continue
                pos[i] += vel[i] * dt
                d = pos[i] - (CX, CY); dist = math.hypot(*d)
                if dist + BR > AR:
                    nrm = d / dist; vn = vel[i] @ nrm
                    if vn > 0:
                        vel[i] -= 2 * vn * nrm; events.append((t, 'wall', i))
                    pos[i] = np.array([CX, CY]) + nrm * (AR - BR)
            for i in range(n):
                for j in range(i + 1, n):
                    if not (alive[i] and alive[j]):
                        continue
                    d = pos[j] - pos[i]; dist = math.hypot(*d)
                    if 0 < dist < 2 * BR:
                        nrm = d / dist; pos[i] -= nrm * (2 * BR - dist) / 2; pos[j] += nrm * (2 * BR - dist) / 2
                        vn = (vel[j] - vel[i]) @ nrm
                        if vn < 0:
                            vel[i] += vn * nrm; vel[j] -= vn * nrm
            for i in range(n):
                if not alive[i]:
                    continue
                tip = pos[i] + L * np.array([math.cos(swa[i]), math.sin(swa[i])])
                for j in range(n):
                    if j == i or not alive[j] or cool[i, j] > 0:
                        continue
                    if math.hypot(*(tip - pos[j])) < BR + 4:
                        hp[j] -= 1; cool[i, j] = 0.45
                        kb = pos[j] - pos[i]; kb /= max(1e-6, math.hypot(*kb)); vel[j] += kb * 260
                        sws[i] *= -1
                        events.append((t, 'hit', j))
                        if hp[j] <= 0:
                            alive[j] = False; events.append((t, 'die', j))
                            if sum(alive) == 1:
                                end = t
            for i in range(n):  # keep speed steady
                sp = math.hypot(*vel[i])
                if sp > 0:
                    vel[i] *= (speed + (sp - speed) * 0.98) / sp
        frames.append((pos.copy(), swa.copy(), list(hp), list(alive), t))
        if (end is not None and t > end + 3.0) or t > max_t:
            break
    return (n, rs, hp0, title), frames, events, end


def good(seed):
    (n, rs, hp0, title), frames, events, end = simulate(seed)
    if end is None or not (14 <= end <= 34):
        return None
    deaths = [e[0] for e in events if e[1] == 'die']
    if deaths[0] < 5:
        return None
    winner = [rs[i][0] for i in range(n) if frames[-1][3][i]][0]
    return dict(format='arena', seed=seed, fighters=[r[0] for r in rs], hp=hp0, winner=winner,
                end_seconds=round(end, 1), title_on_screen=title)


def render(seed, out):
    (n, rs, hp0, title), frames, events, end = simulate(seed)
    rng = np.random.default_rng(seed + 11)
    cols = [skia.Color(*r[1]) for r in rs]; names = [r[0] for r in rs]
    parts = []
    for (te, kind, j) in events:
        if kind in ('hit', 'die'):
            fi = min(len(frames) - 1, int(te * FPS)); x, y = frames[fi][0][j]
            for _ in range(18 if kind == 'hit' else 120):
                a = rng.uniform(0, 2 * math.pi); s = rng.uniform(120, 500 if kind == 'hit' else 900)
                parts.append((te, x, y, math.cos(a) * s, math.sin(a) * s, j, kind == 'die'))
    winner = [i for i in range(n) if frames[-1][3][i]][0] if end else None

    def draw(c, fi):
        pos, swa, hp, alive, tf = frames[fi]
        c.clear(skia.Color(15, 14, 26))
        c.drawCircle(CX, CY, AR + 14, skia.Paint(AntiAlias=True, Color=skia.Color(70, 70, 120), Style=skia.Paint.kStroke_Style, StrokeWidth=14))
        c.drawCircle(CX, CY, AR, skia.Paint(AntiAlias=True, Color=skia.Color(22, 22, 40)))
        for (t0, x, y, vx, vy, j, big) in parts:
            age = tf - t0
            if 0 <= age < (1.2 if big else 0.5):
                pt = skia.Paint(AntiAlias=True, Color=cols[j]); pt.setAlphaf(max(0, 1 - age / (1.2 if big else 0.5)))
                c.drawCircle(x + vx * age, y + vy * age, 7 if big else 5, pt)
        for i in range(n):
            if not alive[i]:
                continue
            x, y = pos[i]; a = swa[i]
            bx, by = x + (BR - 4) * math.cos(a), y + (BR - 4) * math.sin(a)
            tx, ty = x + (BR + 62) * math.cos(a), y + (BR + 62) * math.sin(a)
            c.drawLine(bx, by, tx, ty, skia.Paint(AntiAlias=True, Color=0xFFE8E8F0, StrokeWidth=12, StrokeCap=skia.Paint.kRound_Cap))
            c.drawCircle(x, y, BR, skia.Paint(AntiAlias=True, Color=cols[i]))
            c.drawCircle(x, y, BR, skia.Paint(AntiAlias=True, Color=0x55000000, Style=skia.Paint.kStroke_Style, StrokeWidth=5))
            text(c, str(hp[i]), x, y + 16, 44, 0xFFFFFFFF, stroke=6)
        text(c, title, W / 2, 230, 80)
        # roster
        for k in range(n):
            x0 = W / 2 + (k - (n - 1) / 2) * 200
            pt = skia.Paint(AntiAlias=True, Color=cols[k])
            if not alive[k]:
                pt.setAlphaf(0.25)
            c.drawCircle(x0, 340, 30, pt)
            text(c, names[k] if alive[k] else 'ELENDİ', x0, 420, 28, cols[k] if alive[k] else 0xFF777788)
        if end is not None and tf > end:
            sc = 1 + 0.3 * max(0, 1 - (tf - end) / 0.25)
            c.save(); c.translate(W / 2, 1700); c.scale(sc, sc)
            text(c, 'KAZANAN', 0, 0, 70); text(c, names[winner], 0, 120, 120, cols[winner], stroke=10)
            c.restore()
        elif tf < 2.5:
            text(c, 'Favorini yoruma yaz!', W / 2, 1720, 56, 0xFFFFD84A)

    vtmp = out[:-4] + '.v.mp4'; proc = open_writer(vtmp); surf = skia.Surface(W, H)
    for fi in range(len(frames)):
        draw(surf.getCanvas(), fi); proc.stdin.write(frame_bytes(surf))
    proc.stdin.close(); proc.wait()
    dur = len(frames) / FPS; nS = int(SR * dur); buf = np.zeros(nS + SR * 3)
    last = -1
    for (te, kind, j) in events:
        i = int(te * SR)
        if kind == 'wall':
            if te - last < 0.06:
                continue
            last = te; tk = np.arange(int(SR * 0.05)) / SR
            buf[i:i + len(tk)] += 0.12 * np.sin(2 * np.pi * 420 * tk) * np.exp(-tk * 70)
        elif kind == 'hit':
            tk = np.arange(int(SR * 0.18)) / SR
            s = 0.35 * (np.sin(2 * np.pi * 1800 * tk) + 0.6 * np.sin(2 * np.pi * 2650 * tk)) * np.exp(-tk * 25)
            s += 0.2 * rng.normal(0, 1, len(tk)) * np.exp(-tk * 60); buf[i:i + len(s)] += s
        else:
            tk = np.arange(int(SR * 0.6)) / SR
            s = 0.6 * np.sin(2 * np.pi * (90 + 120 * np.exp(-tk * 8)) * tk) * np.exp(-tk * 6) + 0.25 * rng.normal(0, 1, len(tk)) * np.exp(-tk * 9)
            buf[i:i + len(s)] += s
    if end:
        s = sum(pluck(f, 2.0, 0.3, 0.7) for f in (392.0, 493.9, 587.3, 784.0)); i = int(end * SR); buf[i:i + len(s)] += s
    wav = out[:-4] + '.wav'; write_wav(wav, buf[:nS]); mux(vtmp, wav, out); os.remove(vtmp); os.remove(wav)
    return dur
