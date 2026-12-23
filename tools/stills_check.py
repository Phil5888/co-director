#!/usr/bin/env python3
"""Brightness report for stills or preview frames (Pillow).

Call:  python3 -I co-director/tools/stills_check.py IMAGE_OR_FOLDER [...] [--min-mean 30] [--max-mean 200] [--min-range 45] [--strict]
       [--prefix S05-] [--max-age-hours 2]
Filters apply to folders only: --prefix (repeatable) takes only files whose name starts so; --max-age-hours skips older pictures.
Per picture: mean brightness (0–255, Rec. 709), 5th and 95th percentile, share of nearly black/nearly white pixels.
WARNING if too dark (mean < min-mean), too bright (> max-mean) or too flat (p95−p5 < min-range).
Night scenes are dark on purpose: lower the threshold with --min-mean. Returns 1 only with --strict and warnings.
"""
import argparse, os, sys, time
from PIL import Image


def luminance_stats(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((320, 180))
    raw = im.tobytes()
    ys = sorted(0.2126 * raw[i] + 0.7152 * raw[i + 1] + 0.0722 * raw[i + 2] for i in range(0, len(raw), 3))
    n = len(ys)
    mean = sum(ys) / n
    p5, p95 = ys[int(0.05 * (n - 1))], ys[int(0.95 * (n - 1))]
    black = sum(1 for y in ys if y < 8) / n
    white = sum(1 for y in ys if y > 247) / n
    return mean, p5, p95, black, white


def collect(paths, prefixes=(), max_age_h=None):
    """Returns (files, number of pictures skipped because of age). Single files are never filtered."""
    out, old, now = [], 0, time.time()
    pfx = tuple(x.lower() for x in prefixes)
    for p in paths:
        if os.path.isdir(p):
            for f in sorted(os.listdir(p)):
                if not f.lower().endswith((".png", ".jpg", ".jpeg")):
                    continue
                if pfx and not f.lower().startswith(pfx):
                    continue
                full = os.path.join(p, f)
                if max_age_h is not None and now - os.path.getmtime(full) > max_age_h * 3600:
                    old += 1
                    continue
                out.append(full)
        else:
            out.append(p)
    return out, old


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--min-mean", type=float, default=30.0)
    ap.add_argument("--max-mean", type=float, default=200.0)
    ap.add_argument("--min-range", type=float, default=45.0)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--prefix", action="append", default=[], help="only folder files whose name starts so (e.g. S05-)")
    ap.add_argument("--max-age-hours", type=float, default=None, help="skip folder pictures older than this")
    a = ap.parse_args()
    files, old = collect(a.paths, a.prefix, a.max_age_hours)
    if not files:
        msg = "No images found"
        if old:
            msg += f" ({old} older than {a.max_age_hours:g} h skipped; use ./film stills-check PATH or SCENE to check older ones too)"
        print(msg, file=sys.stderr)
        return 2
    warns = 0
    print(f"{'Image':40s} {'Mean':>6s} {'p5':>5s} {'p95':>5s} {'black':>8s} {'white':>6s}  Verdict")
    for f in files:
        m, p5, p95, b, w = luminance_stats(f)
        flags = []
        if m < a.min_mean: flags.append("TOO DARK")
        if m > a.max_mean: flags.append("TOO BRIGHT")
        if p95 - p5 < a.min_range: flags.append("TOO FLAT")
        warns += bool(flags)
        print(f"{os.path.basename(f)[:40]:40s} {m:6.1f} {p5:5.0f} {p95:5.0f} {b*100:7.1f}% {w*100:5.1f}%  {', '.join(flags) or 'ok'}")
    print(f"--- {warns} of {len(files)} images with a warning" + (f" ({old} older than {a.max_age_hours:g} h skipped)" if old else ""))
    return 1 if (a.strict and warns) else 0


if __name__ == "__main__":
    sys.exit(main())
