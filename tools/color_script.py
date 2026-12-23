#!/usr/bin/env python3
"""Color script (end of P4): one still per scene side by side, below it a color strip (5 main colors) and numbers.

Reads the key shots from a Markdown table (first two columns `| S01 | S01-01 | …`, e.g. `docs/story/COLOR_SCRIPT.md`) and the
stills from `<stills>/<ID>.png` (`./film stills`). Prints per scene brightness (mean 0-255) and warmth (mean R - B, + = warm, - = cool),
so that jumps between neighbouring scenes show up as a number first (LOOP.md: numbers first, then pictures).
  python3 -I co-director/tools/color_script.py --table docs/story/COLOR_SCRIPT.md --stills renders/layout_v2/stills -o renders/sheets/color_script.png
Options: --cols 5  --width 384
"""
import argparse, os, re, sys
from PIL import Image, ImageDraw, ImageStat


def keys_of(table):
    out = []
    for line in open(table, encoding="utf-8"):
        m = re.match(r"\|\s*(S\d+)\s*\|\s*(S\d+-\d+)\s*\|", line)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def numbers(im):
    st = ImageStat.Stat(im)
    r, g, b = st.mean
    return 0.2126 * r + 0.7152 * g + 0.0722 * b, r - b


def palette(im, n=5):
    q = im.resize((96, 54)).quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal, counts = q.getpalette(), sorted(q.getcolors(), reverse=True)
    return [(tuple(pal[3 * i:3 * i + 3]), c) for c, i in counts]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", required=True)
    ap.add_argument("--stills", required=True)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--width", type=int, default=384)
    a = ap.parse_args()
    keys = keys_of(a.table)
    if not keys:
        sys.exit(f"no rows | Sxx | Sxx-yy | in {a.table}")
    w, band, txt = a.width, 18, 20
    tiles, prev, rows = [], None, []
    for scene, shot in keys:
        path = os.path.join(a.stills, f"{shot}.png")
        if not os.path.exists(path):
            print(f"{scene}  missing: {path}")
            continue
        im = Image.open(path).convert("RGB")
        lum, warm = numbers(im)
        jump = "" if prev is None else f"  jump {lum - prev:+.0f}" if abs(lum - prev) > 20 else ""
        prev = lum
        rows.append(f"{scene}  {shot:7}  light {lum:5.1f}  warmth {warm:+6.1f}{jump}")
        th = im.resize((w, round(w * im.height / im.width)))
        tile = Image.new("RGB", (w, th.height + band + txt), (20, 20, 20))
        tile.paste(th, (0, 0))
        d = ImageDraw.Draw(tile)
        x, tot = 0, sum(c for _, c in palette(im))
        for col, c in palette(im):
            x1 = x + round(w * c / tot)
            d.rectangle([x, th.height, x1, th.height + band], fill=col)
            x = x1
        d.text((6, th.height + band + 3), f"{shot}  L {lum:.0f}  W {warm:+.0f}", fill=(230, 230, 230))
        tiles.append(tile)
    print("\n".join(rows))
    if not tiles:
        sys.exit("no images")
    cols = min(a.cols, len(tiles))
    th = max(t.height for t in tiles)
    sheet = Image.new("RGB", (cols * w + (cols + 1) * 6, ((len(tiles) + cols - 1) // cols) * (th + 6) + 6), (10, 10, 10))
    for k, t in enumerate(tiles):
        sheet.paste(t, (6 + (k % cols) * (w + 6), 6 + (k // cols) * (th + 6)))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    sheet.save(a.out)
    print(f"Color script: {a.out} ({len(tiles)} scenes)")


if __name__ == "__main__":
    main()
