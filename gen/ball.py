"""Format 1: ball escaping rotating rings. No trails."""
import math, colorsys, os
import numpy as np
import skia
from common import *

TITLES = ['Top kaçabilecek mi?', 'Top çıkabilecek mi?', 'Kaç saniyede kaçar?', 'Bu top kurtulabilir mi?']
BGS = [(14, 14, 24), (16, 12, 30), (10, 18, 26), (20, 12, 20)]
CX, CY, BR, G, SUB = W / 2, 1050, 22, 1500.0, 10


def params(seed):
    rng = np.random.default_rng(seed)
    n = int(rng.integers(3, 6))
    radii = [150 + i * (320 / max(1, n - 1)) for i in range(n)]
    gaps = sorted([math.radians(rng.uniform(44, 64)) for _ in range(n)], reverse=True)
    spins = [rng.uniform(0.7, 1.8) * (1 if i % 2 == 0 else -1) for i in range(n)]
    return dict(n=n, radii=radii, gaps=gaps, spins=spins, hue=rng.uniform(0, 1),
                title=TITLES[int(rng.integers(len(TITLES)))], bg=BGS[int(rng.integers(len(BGS)))],
                v0=rng.uniform(250, 450), melody_shift=int(rng.integers(0, 6)))


def simulate(seed, max_t=40):
    P = params(seed); rng = np.random.default_rng(seed + 999)
    n = P['n']
    pos = np.array([CX + 10.0, CY - 60.0]); vel = np.array([P['v0'], 0.0])
    alive = [True] * n; frames, events = [], []
    bounces = 0; t = 0.0; esc = None; dt = 1 / FPS / SUB
    while True:
        for _ in range(SUB):
            t += dt; vel[1] += G * dt; pos += vel * dt
            if esc is not None:
                continue
            k = next((i for i in range(n) if alive[i]), None)
            R = P['radii'][k]
            d = pos - [CX, CY]; dist = math.hypot(*d)
            rot = P['spins'][k] * t - math.pi / 2 + k * 0.9
            ang = (math.atan2(d[1], d[0]) - rot + math.pi) % (2 * math.pi) - math.pi
            in_gap = abs(ang) < P['gaps'][k] / 2 - math.asin(min(1, BR / max(dist, 1)))
            if dist - BR > R and in_gap:
                alive[k] = False; events.append((t, 'break', k))
                if not any(alive):
                    esc = t
            elif dist + BR >= R and not in_gap:
                nrm = d / dist; vn = vel @ nrm
                if vn > 0:
                    vel -= 2 * vn * nrm
                    vel += np.array([-nrm[1], nrm[0]]) * rng.normal(0, 40)
                    sp = math.hypot(*vel)
                    if sp < 950:
                        vel *= 950 / sp
                    bounces += 1; events.append((t, 'bounce', bounces))
                pos[:] = [CX, CY] + nrm * (R - BR - 0.5)
        frames.append((pos.copy(), list(alive), t))
        if (esc is not None and t > esc + 3.0) or t > max_t:
            break
    return P, frames, events, esc


def good(seed):
    P, frames, events, esc = simulate(seed)
    breaks = [e[0] for e in events if e[1] == 'break']
    if esc is None or not (14 <= esc <= 27) or breaks[0] < 1.0:
        return None
    gaps = np.diff([0] + breaks)
    if gaps.max() > 11:
        return None
    return dict(format='ball', seed=seed, rings=P['n'], escape_seconds=round(esc, 1),
                bounces=sum(1 for e in events if e[1] == 'bounce'), title_on_screen=P['title'])


def render(seed, out):
    P, frames, events, esc = simulate(seed)
    rng = np.random.default_rng(seed + 5)
    n = P['n']

    def hue(i, l=0.6):
        r, g, b = colorsys.hls_to_rgb((P['hue'] + i * 0.22) % 1, l, 0.9)
        return skia.Color(int(r * 255), int(g * 255), int(b * 255))

    parts = []
    for (te, kind, k) in events:
        if kind == 'break':
            for _ in range(140):
                a = rng.uniform(0, 2 * math.pi); R = P['radii'][k]; s = rng.uniform(150, 650)
                parts.append((te, CX + R * math.cos(a), CY + R * math.sin(a), math.cos(a) * s, math.sin(a) * s - 200, k))

    def draw(c, fi):
        p, al, tf = frames[fi]
        c.clear(skia.Color(*P['bg']))
        for k in range(n):
            if not al[k]:
                continue
            rot = P['spins'][k] * tf - math.pi / 2 + k * 0.9
            start = math.degrees(rot + P['gaps'][k] / 2); sweep = 360 - math.degrees(P['gaps'][k])
            r = P['radii'][k]; rect = skia.Rect(CX - r, CY - r, CX + r, CY + r)
            glow = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=26, Color=hue(k),
                              StrokeCap=skia.Paint.kRound_Cap,
                              MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
            glow.setAlphaf(0.55)
            c.drawArc(rect, start, sweep, False, glow)
            c.drawArc(rect, start, sweep, False, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                      StrokeWidth=12, Color=hue(k), StrokeCap=skia.Paint.kRound_Cap))
        for (t0, x, y, vx, vy, k) in parts:
            age = tf - t0
            if 0 <= age < 1.4:
                pt = skia.Paint(AntiAlias=True, Color=hue(k, 0.65)); pt.setAlphaf(max(0, 1 - age / 1.4))
                c.drawCircle(x + vx * age, y + vy * age + 450 * age * age, 6, pt)
        c.drawCircle(p[0], p[1], BR + 10, skia.Paint(AntiAlias=True, Color=skia.ColorSetARGB(70, 255, 255, 255),
                     MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10)))
        c.drawCircle(p[0], p[1], BR, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF))
        text(c, P['title'], W / 2, 300, 78)
        text(c, f'Kalan çember: {sum(al)}', W / 2, 400, 52, 0xFFB8C0FF)
        if esc is not None and tf > esc:
            a = min(1, (tf - esc) / 0.3); sc = 1 + 0.25 * max(0, 1 - (tf - esc) / 0.3)
            c.save(); c.translate(W / 2, 1650); c.scale(sc, sc)
            text(c, 'KAÇTI!', 0, 0, 150, skia.Color4f(1, 0.85, 0.2, a).toColor(), stroke=12)
            c.restore()
            text(c, 'Sence kaç saniye sürdü? Yoruma yaz', W / 2, 1760, 44, 0xFFDDDDDD)

    vtmp = out[:-4] + '.v.mp4'
    proc = open_writer(vtmp); surf = skia.Surface(W, H)
    for fi in range(len(frames)):
        draw(surf.getCanvas(), fi); proc.stdin.write(frame_bytes(surf))
    proc.stdin.close(); proc.wait()
    dur = len(frames) / FPS
    buf = np.zeros(int(SR * (dur + 2)))
    for (te, kind, k) in events:
        i = int(te * SR)
        if kind == 'bounce':
            s = pluck(PENTA[min(9, MELODY[(k - 1 + P['melody_shift']) % len(MELODY)])], 0.6, 0.35)
        else:
            s = sum(pluck(f, 1.6, 0.3, 0.6) for f in (523.3, 659.3, 784.0, 1046.5))
        buf[i:i + len(s)] += s[:len(buf) - i]
    wav = out[:-4] + '.wav'
    write_wav(wav, buf[:int(SR * dur)])
    mux(vtmp, wav, out)
    os.remove(vtmp); os.remove(wav)
    return dur
