#!/usr/bin/env python3
"""Compares two images (or two folders with identically named images) as a number: does the change have any effect at all?
Usage:  python3 -I co-director/tools/render_diff.py OLD.png NEW.png [--min 0.5]
        python3 -I co-director/tools/render_diff.py OLD_FOLDER NEW_FOLDER
Output per pair: mean absolute difference (0-255) and share of strongly differing values; "UNCHANGED" below --min (default 0.5).
Returns 1 if at least one pair is unchanged (lesson: identical images mean the change does not take effect)."""
import argparse, os, sys
from PIL import Image


def diff(a, b):
    ia = Image.open(a).convert("RGB"); ib = Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return None
    ia.thumbnail((320, 180)); ib = ib.resize(ia.size)
    ra, rb = ia.tobytes(), ib.tobytes()
    d = [abs(x - y) for x, y in zip(ra, rb)]
    return sum(d) / len(d), sum(1 for v in d if v > 24) / len(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("--min", type=float, default=0.5)
    a = ap.parse_args()
    if os.path.isdir(a.old):
        pairs = [(os.path.join(a.old, f), os.path.join(a.new, f)) for f in sorted(os.listdir(a.old)) if f.lower().endswith(".png") and os.path.exists(os.path.join(a.new, f))]
    else:
        pairs = [(a.old, a.new)]
    same = 0
    for x, y in pairs:
        r = diff(x, y)
        if r is None:
            print(f"{os.path.basename(x)}: different size")
            continue
        m, frac = r
        flag = "UNCHANGED" if m < a.min else "changed"
        same += m < a.min
        print(f"{os.path.basename(x)}: difference {m:.2f}, {frac*100:.1f} % of values differ strongly, {flag}")
    return 1 if same else 0


if __name__ == "__main__":
    sys.exit(main())
