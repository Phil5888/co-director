#!/usr/bin/env python3
"""Storyboard sheet (Pillow): one image per shot with its ID and two lines, "what happens" and "what you hear".

  python3 -I storyboard.py --shots renders/shots.csv --text docs/story/SHOTS.md --stills renders/final_preview/stills \
      -o renders/sheets/storyboard.png [SCENE…]

Images: <ID>.png, or for two images (SHOTS entry "stills": 2) <ID>_a.png and <ID>_b.png side by side.
Texts: columns "Action" and "Sound" of the table in SHOTS.md, matched by the column "ID".
"""
import argparse
import csv
import os
import sys

from PIL import Image, ImageDraw, ImageFont

WIDTH, PAD, SIZE, LINE = 480, 8, 18, 24


# Pillow's built-in font has no accented letters: use a system font (Mac, then Linux), otherwise transliterate
FONTS = ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc", "C:/Windows/Fonts/arial.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
PLAIN = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss", "„": '"', "“": '"', "…": "..."})


def load_font():
    """(font, can draw accented letters)."""
    for path in FONTS:
        if os.path.exists(path):
            return ImageFont.truetype(path, SIZE), True
    return ImageFont.load_default(size=SIZE), False


def texts(path):
    """{ID: (action, sound)} from all Markdown tables with these columns."""
    out, head = {}, None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.lstrip().startswith("|"):
                head = None
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if head is None:
                head = cells
            elif "ID" in head and len(cells) == len(head):
                row = dict(zip(head, cells))
                out[row["ID"]] = (row.get("Action", ""), row.get("Sound", ""))
    return out


def fit(draw, text, font, width, accents):
    """One line; text that is too long is cut with …."""
    if not accents:
        text = text.translate(PLAIN)
    end = "…" if accents else "..."
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + end, font=font) > width:
        text = text[:-1]
    return text.rstrip() + end


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--shots", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--stills", required=True)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--cols", type=int, default=3)
    a = ap.parse_args()

    with open(a.shots, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if a.scenes:
        rows = [r for r in rows if r["scene"] in a.scenes]
    else:
        rows = [r for r in rows if r["scene"] != "S00"] or rows   # S00 is the example scene
    if not rows:
        print("No shots found", file=sys.stderr)
        return 2
    words = texts(a.text)

    items, missing, silent = [], [], []
    for r in rows:
        sid = r["id"]
        pair = [os.path.join(a.stills, f"{sid}_{x}.png") for x in "ab"]
        paths = pair if all(map(os.path.exists, pair)) else [os.path.join(a.stills, f"{sid}.png")]
        if not os.path.exists(paths[0]):
            missing.append(sid)
            continue
        what, sound = words.get(sid, ("", ""))
        if not what or not sound:
            silent.append(sid)
        items.append((sid, float(r["dur_s"]), paths, what or "?", sound or "?"))
    if missing:
        print(f"Stills missing: {', '.join(missing)} (run ./film stills <SCENE> first)", file=sys.stderr)
        return 2

    font, accents = load_font()
    cells = []
    for sid, dur, paths, what, sound in items:
        cell = Image.new("RGB", (WIDTH, 0 + WIDTH * 9 // 16 + 3 * LINE + PAD), (255, 255, 255))
        w = WIDTH // len(paths)
        for i, p in enumerate(paths):
            im = Image.open(p).convert("RGB")
            im.thumbnail((w - (2 if len(paths) > 1 else 0), WIDTH * 9 // 16))
            cell.paste(im, (i * w, (WIDTH * 9 // 16 - im.height) // 2))
        d = ImageDraw.Draw(cell)
        top = WIDTH * 9 // 16 + 2
        head = f"{sid}  ({dur:.1f} s{', start and end' if len(paths) > 1 else ''})"
        for n, text in enumerate((head, what, f"Sound: {sound}")):
            d.text((PAD, top + n * LINE), fit(d, text, font, WIDTH - 2 * PAD, accents), fill=(0, 0, 0), font=font)
        cells.append(cell)

    cols = min(a.cols, len(cells))
    h = cells[0].height
    canvas = Image.new("RGB", (cols * (WIDTH + PAD) + PAD, (len(cells) + cols - 1) // cols * (h + PAD) + PAD), (120, 120, 120))
    for i, c in enumerate(cells):
        canvas.paste(c, (PAD + i % cols * (WIDTH + PAD), PAD + i // cols * (h + PAD)))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    canvas.save(a.out)
    print(f"Storyboard: {a.out} ({len(cells)} shots)")
    if silent:
        print(f"Warning: text missing (columns Action/Sound in {a.text}): {', '.join(silent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
