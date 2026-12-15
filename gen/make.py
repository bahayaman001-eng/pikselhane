"""Make the day's 3 videos.
Usage: python3 gen/make.py 2026-12-05            -> the 3 formats picked for that date
       python3 gen/make.py 2026-12-05 --only arena,sort   -> just these formats (testing)
Writes videos/<date>_<name>.mp4 and videos/<date>.json (in posting order with "slot" times), prints the JSON.

Daily rotation (12-day cycle, every combination appears):
  12:00  A: ball | arena            (Instagram only)
  17:00  B: race | galton            (Instagram only)
  21:00  C: puzzle | sort | loop     (YouTube + Instagram)
"""
import sys, os, json, hashlib, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ball, race, puzzle, arena, galton, sort, loop

MODS = {'ball': ('top', ball), 'arena': ('arena', arena), 'race': ('yaris', race), 'galton': ('bilye', galton),
        'puzzle': ('bulmaca', puzzle), 'sort': ('siralama', sort), 'loop': ('dongu', loop)}
A, B, C = ['ball', 'arena'], ['race', 'galton'], ['puzzle', 'sort', 'loop']
SLOTS = ['12:00', '17:00', '21:00']
# Buffer free plan allows 2 YouTube posts per rolling 24 h; fixed daily times hit that edge, so YouTube gets only the 21:00 video.
YOUTUBE = [False, False, True]


def pick(date):
    d = datetime.date.fromisoformat(date).toordinal() + 1
    return [A[d % 2], B[(d // 2) % 2], C[d % 3]]


def base_seed(date, fmt):
    return int(hashlib.sha256(f'{date}-{fmt}'.encode()).hexdigest()[:7], 16)


def main():
    date = sys.argv[1]
    fmts = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else pick(date)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    vdir = os.path.join(root, 'videos'); os.makedirs(vdir, exist_ok=True)
    out = []
    for slot, yt, fmt in zip(SLOTS, YOUTUBE, fmts):
        short, mod = MODS[fmt]
        s0 = base_seed(date, fmt); meta = None
        for k in range(80):
            meta = mod.good(s0 + k)
            if meta:
                break
        if not meta:
            raise SystemExit(f'no good seed for {fmt}')
        path = os.path.join(vdir, f'{date}_{short}.mp4')
        t = time.time(); dur = mod.render(meta['seed'], path)
        meta.update(slot=slot, youtube=yt, instagram=True, file=f'videos/{date}_{short}.mp4', duration_seconds=round(dur, 1), render_seconds=round(time.time() - t))
        out.append(meta)
        print(json.dumps(meta, ensure_ascii=False), flush=True)
    with open(os.path.join(vdir, f'{date}.json'), 'w') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
