"""Make the day's 3 videos.  Usage: python3 gen/make.py 2026-12-05 [--only ball,race,puzzle] [--still]
Writes videos/<date>_<name>.mp4 and videos/<date>.json, prints the JSON."""
import sys, os, json, hashlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ball, race, puzzle

FORMATS = [('ball', 'top', ball), ('race', 'yaris', race), ('puzzle', 'bulmaca', puzzle)]


def base_seed(date, fmt):
    return int(hashlib.sha256(f'{date}-{fmt}'.encode()).hexdigest()[:7], 16)


def main():
    date = sys.argv[1]
    only = None
    if '--only' in sys.argv:
        only = sys.argv[sys.argv.index('--only') + 1].split(',')
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    vdir = os.path.join(root, 'videos'); os.makedirs(vdir, exist_ok=True)
    out = []
    for fmt, short, mod in FORMATS:
        if only and fmt not in only:
            continue
        s0 = base_seed(date, fmt); meta = None
        for k in range(60):
            meta = mod.good(s0 + k)
            if meta:
                break
        if not meta:
            raise SystemExit(f'no good seed for {fmt}')
        path = os.path.join(vdir, f'{date}_{short}.mp4')
        t = time.time(); dur = mod.render(meta['seed'], path)
        meta.update(file=f'videos/{date}_{short}.mp4', duration_seconds=round(dur, 1), render_seconds=round(time.time() - t))
        out.append(meta)
        print(json.dumps(meta, ensure_ascii=False), flush=True)
    with open(os.path.join(vdir, f'{date}.json'), 'w') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
