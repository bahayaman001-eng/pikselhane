"""Format 2: marble race down a varied course. No trails."""
import math, os
import numpy as np
import skia
from common import *

PALETTE = [('KIRMIZI', (255, 70, 85)), ('MAVİ', (60, 150, 255)), ('YEŞİL', (60, 220, 120)),
           ('SARI', (255, 205, 40)), ('MOR', (170, 100, 255)), ('TURUNCU', (255, 140, 40)),
           ('PEMBE', (255, 110, 190)), ('TURKUAZ', (60, 220, 230))]
TITLES = [('Hangi renk kazanır?', 'Tahminini yoruma yaz!'), ('Sence kim birinci olur?', 'Yoruma yaz, bakalım bilecek misin!'),
          ('Favorini seç!', 'Kazananı yorumlarda tahmin et!')]
WL, WR, R, G, VMAX, SUB = 60, W - 60, 26, 1300.0, 1150.0, 12


def build(seed):
    rng = np.random.default_rng(seed)
    pegs, segs, bars = [], [], []

    def peg_field(y0, y1, dy, dx, pr):
        for row, y in enumerate(np.arange(y0, y1, dy)):
            off = dx / 2 if row % 2 else 0
            for x in np.arange(WL + 70 + off, WR - 40, dx):
                pegs.append((float(x), float(y), pr))

    y = 500
    sections = ['pegs', 'zigzag', 'bars', 'pegs2', 'funnel']
    order = [sections[0]] + list(rng.permutation(sections[1:4])) + ['funnel']
    for sec in order:
        if sec in ('pegs', 'pegs2'):
            h = rng.uniform(900, 1300); peg_field(y, y + h, rng.uniform(105, 130), rng.uniform(120, 155), 12); y += h + 150
        elif sec == 'zigzag':
            n = int(rng.integers(3, 6)); slope = rng.uniform(110, 160)
            for i in range(n):
                segs.append((WL, y, WR - 190, y + slope) if i % 2 == 0 else (WR, y, WL + 190, y + slope)); y += 230
            y += 100
        elif sec == 'bars':
            n = int(rng.integers(3, 6))
            for i in range(n):
                cx = [330, 750, 540][i % 3] if rng.uniform() < 0.8 else 540
                bars.append((cx, y + 150, rng.uniform(150, 185), rng.uniform(1.8, 2.9) * (1 if i % 2 == 0 else -1), i)); y += 240
            y += 200
        else:
            segs += [(WL, y, 470, y + 300), (WR, y, 610, y + 300)]; y += 500
            for i in range(2):
                segs.append((WL, y, WR - 230, y + 120) if i % 2 == 0 else (WR, y, WL + 230, y + 120)); y += 230
    finish = y + 150
    clash = [{'KIRMIZI', 'PEMBE'}, {'KIRMIZI', 'TURUNCU'}, {'MAVİ', 'TURKUAZ'}, {'SARI', 'TURUNCU'}, {'MOR', 'PEMBE'}]
    while True:
        racers = [PALETTE[i] for i in rng.permutation(len(PALETTE))[:4]]
        names = {r[0] for r in racers}
        if not any(c <= names for c in clash):
            break
    return dict(pegs=pegs, segs=segs, bars=bars, finish=finish, racers=racers,
                title=TITLES[int(rng.integers(len(TITLES)))], bpm=float(rng.choice([120, 124, 128, 132])))


def simulate(seed, max_t=40):
    C = build(seed); rng = np.random.default_rng(seed + 77)
    pegs, segs, bars, FIN = C['pegs'], C['segs'], C['bars'], C['finish']
    rows = {}
    for p in pegs:
        rows.setdefault(int(p[1] // 100), []).append(p)
    segs_np = [(np.array([a, b]), np.array([c, d]), min(b, d), max(b, d)) for (a, b, c, d) in segs]
    pos = np.array([[260.0 + i * 190 + rng.uniform(-8, 8), 200.0] for i in range(4)])
    vel = np.array([[rng.uniform(-40, 40), 0.0] for _ in range(4)])
    fin = [None] * 4; frames, hits = [], []; dt = 1 / FPS / SUB; t = 0.0; step = 0

    def hit(i, cx, cy, rad, svx=0.0, svy=0.0, e=0.55):
        d = pos[i] - (cx, cy); dist = math.hypot(d[0], d[1])
        if dist >= rad + R or dist == 0:
            return
        nrm = d / dist; pos[i] = np.array([cx, cy]) + nrm * (rad + R)
        rv = vel[i] - (svx, svy); vn = rv @ nrm
        if vn < 0:
            vel[i] -= (1 + e) * vn * nrm; vel[i][0] += rng.normal(0, 15)
            if -vn > 120:
                hits.append((t, min(1, -vn / 900)))

    def closest(p, a, b):
        ab = b - a; u = min(1, max(0, (p - a) @ ab / (ab @ ab))); return a + u * ab

    while True:
        t += dt; step += 1
        for i in range(4):
            if fin[i] is not None and pos[i][1] > FIN + 600:
                continue
            vel[i][1] += G * dt
            sp = math.hypot(*vel[i])
            if sp > VMAX:
                vel[i] *= VMAX / sp
            pos[i] += vel[i] * dt
            x, y = pos[i]
            if x < WL + R: pos[i][0] = WL + R; vel[i][0] = abs(vel[i][0]) * 0.6
            if x > WR - R: pos[i][0] = WR - R; vel[i][0] = -abs(vel[i][0]) * 0.6
            ky = int(y // 100)
            for k in (ky - 1, ky, ky + 1):
                for (px, py, pr) in rows.get(k, ()):
                    if abs(px - pos[i][0]) < 60 and abs(py - pos[i][1]) < 60:
                        hit(i, px, py, pr)
            for (a, b, y0, y1) in segs_np:
                if y0 - 40 < pos[i][1] < y1 + 40:
                    c = closest(pos[i], a, b); hit(i, c[0], c[1], 7, e=0.25)
            for (cx, cy, hl, spd, ph) in bars:
                if abs(cy - pos[i][1]) < hl + 40:
                    ang = spd * t + ph; u = np.array([math.cos(ang), math.sin(ang)]) * hl
                    c = closest(pos[i], np.array([cx, cy]) - u, np.array([cx, cy]) + u)
                    hit(i, c[0], c[1], 10, -spd * (c[1] - cy), spd * (c[0] - cx), e=0.5)
            if fin[i] is None and pos[i][1] > FIN:
                fin[i] = t
        for i in range(4):
            for j in range(i + 1, 4):
                d = pos[j] - pos[i]; dist = math.hypot(*d)
                if 0 < dist < 2 * R:
                    nrm = d / dist; ov = 2 * R - dist
                    pos[i] -= nrm * ov / 2; pos[j] += nrm * ov / 2
                    vn = (vel[j] - vel[i]) @ nrm
                    if vn < 0:
                        vel[i] += 0.9 * vn * nrm; vel[j] -= 0.9 * vn * nrm
        if step % SUB == 0:
            frames.append((pos.copy(), list(fin), t))
            first = min([f for f in fin if f is not None], default=None)
            if (first is not None and t > first + 3.2) or t > max_t:
                break
    return C, frames, hits, fin


def good(seed):
    C, frames, hits, fin = simulate(seed)
    done = sorted(f for f in fin if f is not None)
    if len(done) < 2 or not (15 <= done[0] <= 32) or done[1] - done[0] > 1.2:
        return None
    order = sorted(range(4), key=lambda i: fin[i] if fin[i] is not None else 1e9)
    return dict(format='race', seed=seed, winner=C['racers'][order[0]][0], second=C['racers'][order[1]][0],
                racers=[r[0] for r in C['racers']], win_seconds=round(done[0], 1),
                margin_seconds=round(done[1] - done[0], 2), title_on_screen=C['title'][0])


def render(seed, out):
    C, frames, hits, fin = simulate(seed)
    rng = np.random.default_rng(seed + 3)
    FIN = C['finish']; names = [r[0] for r in C['racers']]; cols = [skia.Color(*r[1]) for r in C['racers']]
    order = sorted(range(4), key=lambda i: fin[i] if fin[i] is not None else 1e9)
    cams, cam = [], 0.0
    for (p, f, tf) in frames:
        ys = np.minimum(p[:, 1], FIN + 300); lead = ys.max()
        target = max(0, min(max(ys.mean() - 1000, lead - 1600), lead - 700))
        cam += (target - cam) * 0.12; cams.append(cam)

    def draw(c, fi):
        p, f, tf = frames[fi]; cy = cams[fi]
        c.clear(skia.Color(16, 16, 30))
        sp = skia.Paint(AntiAlias=True, Color=skia.Color(26, 26, 46))
        for k in range(-1, 12):
            yy = k * 200 - (cy * 0.5) % 200; c.drawRect(skia.Rect(0, yy, W, yy + 90), sp)
        c.save(); c.translate(0, -cy)
        wall = skia.Paint(AntiAlias=True, Color=skia.Color(90, 90, 140))
        c.drawRect(skia.Rect(0, cy - 10, WL, cy + H + 10), wall); c.drawRect(skia.Rect(WR, cy - 10, W, cy + H + 10), wall)
        pp = skia.Paint(AntiAlias=True, Color=skia.Color(225, 225, 245))
        for (px, py, pr) in C['pegs']:
            if cy - 50 < py < cy + H + 50:
                c.drawCircle(px, py, pr, pp)
        sg = skia.Paint(AntiAlias=True, Color=skia.Color(70, 220, 230), StrokeWidth=14, StrokeCap=skia.Paint.kRound_Cap)
        for (x1, y1, x2, y2) in C['segs']:
            c.drawLine(x1, y1, x2, y2, sg)
        bp = skia.Paint(AntiAlias=True, Color=skia.Color(255, 140, 50), StrokeWidth=20, StrokeCap=skia.Paint.kRound_Cap)
        for (bx, by, hl, spd, ph) in C['bars']:
            a = spd * tf + ph; ux, uy = math.cos(a) * hl, math.sin(a) * hl
            c.drawLine(bx - ux, by - uy, bx + ux, by + uy, bp); c.drawCircle(bx, by, 14, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF))
        sq = 30
        for k in range(int((WR - WL) / sq) + 1):
            for r in range(2):
                c.drawRect(skia.Rect(WL + k * sq, FIN + r * sq, WL + (k + 1) * sq, FIN + (r + 1) * sq),
                           skia.Paint(Color=0xFFFFFFFF if (k + r) % 2 == 0 else 0xFF111111))
        for i in range(4):
            x, y = p[i]
            c.drawCircle(x, y, R + 8, skia.Paint(AntiAlias=True, Color=cols[i], MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9)))
            c.drawCircle(x, y, R, skia.Paint(AntiAlias=True, Color=cols[i]))
            c.drawCircle(x - 8, y - 9, 8, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(150, 255, 255, 255)))
        c.restore()
        c.drawRect(skia.Rect(0, 0, W, 330), skia.Paint(Color=skia.ColorSetARGB(200, 10, 10, 20)))
        if tf < 3.0:
            text(c, C['title'][0], W / 2, 150, 76); text(c, C['title'][1], W / 2, 245, 48, 0xFFFFD84A)
        else:
            rank = sorted(range(4), key=lambda i: (f[i] if f[i] is not None else 1e6, -p[i][1]))
            for slot, i in enumerate(rank):
                x0 = 100 + slot * 245
                c.drawCircle(x0, 140, 26, skia.Paint(AntiAlias=True, Color=cols[i]))
                text(c, f'{slot + 1}.', x0, 230, 46); text(c, names[i], x0, 290, 30, cols[i])
        c.drawRect(skia.Rect(W - 30, 400, W - 18, 1800), skia.Paint(Color=skia.ColorSetARGB(90, 255, 255, 255)))
        for i in range(4):
            fr = min(1, max(0, (p[i][1] - 200) / (FIN - 200)))
            c.drawCircle(W - 24, 400 + fr * 1400, 13, skia.Paint(AntiAlias=True, Color=cols[i]))
        first = min([x for x in f if x is not None], default=None)
        if first is not None and tf > first:
            w = order[0]; sc = 1 + 0.3 * max(0, 1 - (tf - first) / 0.25)
            c.drawRect(skia.Rect(0, 1380, W, 1680), skia.Paint(Color=skia.ColorSetARGB(210, 0, 0, 0)))
            c.save(); c.translate(W / 2, 1510); c.scale(sc, sc)
            text(c, 'KAZANAN', 0, 0, 70); text(c, names[w], 0, 120, 120, cols[w], stroke=10)
            c.restore()

    vtmp = out[:-4] + '.v.mp4'
    proc = open_writer(vtmp); surf = skia.Surface(W, H)
    for fi in range(len(frames)):
        draw(surf.getCanvas(), fi); proc.stdin.write(frame_bytes(surf))
    proc.stdin.close(); proc.wait()
    dur = len(frames) / FPS; n = int(SR * dur); buf = np.zeros(n + SR * 3)
    bt = 60 / C['bpm']; kt = np.arange(int(SR * 0.25)) / SR
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 14) * 0.5
    hat = rng.normal(0, 1, int(SR * 0.05)) * np.exp(-np.arange(int(SR * 0.05)) / SR * 90) * 0.08
    first = min(x for x in fin if x is not None)
    bass = [55.0, 55.0, 65.4, 49.0]; k = 0
    while k * bt < first + 0.2:
        i = int(k * bt * SR); buf[i:i + len(kick)] += kick
        j = int((k + 0.5) * bt * SR); buf[j:j + len(hat)] += hat
        bl = np.arange(int(SR * bt * 0.9)) / SR
        buf[i:i + len(bl)] += 0.12 * np.sign(np.sin(2 * np.pi * bass[(k // 4) % 4] * bl)) * np.exp(-bl * 4)
        k += 1
    last = -1
    for (th, s) in hits:
        if th - last < 0.035:
            continue
        last = th; i = int(th * SR); tk = np.arange(int(SR * 0.07)) / SR
        buf[i:i + len(tk)] += 0.18 * s * np.sin(2 * np.pi * rng.uniform(1300, 2200) * tk) * np.exp(-tk * 60)
    i = int(first * SR)
    win = sum(pluck(fq, 2.0, 0.3, 0.7) for fq in (392.0, 493.9, 587.3, 784.0)); buf[i:i + len(win)] += win
    wav = out[:-4] + '.wav'; write_wav(wav, buf[:n]); mux(vtmp, wav, out)
    os.remove(vtmp); os.remove(wav)
    return dur
