#!/usr/bin/env python3
"""Contact sheet (Pillow, ffmpeg).

Mode 1, one image per shot from a scene MP4 (middle of each shot):
  python3 -I co-director/tools/contact_sheet.py video renders/final_preview/S01.mp4 --shots docs/story/shots.csv --scene S01 -o renders/sheets/sheet_S01.png
  `shots.csv`: id,scene,start_s,dur_s (start_s relative to the start of the scene, the video starts at 0).

Mode 2, variants side by side with labels:
  python3 -I co-director/tools/contact_sheet.py images a.png b.png c.png --labels a,b,c -o renders/sheets/sheet_variants.png

Mode 3, whole film: one image per shot from its middle, taken from the scene MP4s of a folder, labelled with IDs only
(input for critique round 3 and the image critic):
  python3 -I co-director/tools/contact_sheet.py film --shots renders/shots.csv --dir renders/final -o renders/sheets/sheet_film.png

Mode 4, block (P6): several images per shot (action a→e instead of just the middle) from the preview MP4s of several scenes,
one row per shot (lesson: a sheet needs 3-5 images per shot):
  python3 -I contact_sheet.py block S01 S02 --dir renders/layout_v2 --tag p6a --frames 4 --shots renders/shots.csv -o renders/sheets/sheet_blockA.png

Mode 5, before/after for the blind image critic: images with the same name from two folders, per row A left and B right.
Run 1 has A = old, run 2 has A = new; the assignment is written to <OUT>_key.txt. At most 10 rows per image:
  python3 -I contact_sheet.py compare renders/before renders/after -o renders/sheets/compare

Next to each sheet lies <sheet>.json with the position of every tile (percent) plus shot, time within it and source video;
./film review uses it to jump from a tile to the single frame.

Options: --cols 3  --width 480
"""
import argparse, csv, glob, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw


def frame_at(video, t, out):
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", out]
    subprocess.run(cmd, check=True)


def cell(row, rel, video):
    return {"scene": row["scene"], "shot": row["id"], "shot_time_s": round(rel, 3), "version": os.stat(video).st_mtime}


def cell_from_name(path):
    """Single frame or still: shot (and time) are in the file name, e.g. S01-02.png or S01-02_+01.21s_f0102.jpg."""
    m = re.match(r"(([A-Za-z]+\d+)-\d+[a-z]?)(?:_\+(\d+\.\d+)s)?", os.path.basename(path))
    return {"scene": m[2], "shot": m[1], "shot_time_s": float(m[3]) if m[3] else None, "version": None} if m else None


def sheet(items, cols, width, out):
    """items: list of (image path, label, tile data or None)."""
    thumbs = []
    for path, label, _ in items:
        im = Image.open(path).convert("RGB")
        h = int(im.height * width / im.width)
        im = im.resize((width, h))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 8 + 7 * len(label), 16], fill=(0, 0, 0))
        d.text((4, 2), label, fill=(255, 255, 255))
        thumbs.append(im)
    rows = (len(thumbs) + cols - 1) // cols
    th = max(t.height for t in thumbs)
    canvas = Image.new("RGB", (cols * width, rows * th), (20, 20, 20))
    for i, t in enumerate(thumbs):
        canvas.paste(t, ((i % cols) * width, (i // cols) * th))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    canvas.save(out)
    cells = [{"x": 100 * (i % cols) / cols, "y": 100 * (i // cols) / rows, "w": 100 / cols, "h": 100 * thumbs[i].height / canvas.height, **info}
             for i, (_, _, info) in enumerate(items) if info]
    with open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump({"cells": cells}, f, ensure_ascii=False)
    print(f"Contact sheet: {out} ({len(thumbs)} images, {canvas.width}x{canvas.height})")


def compare(old_dir, new_dir, width, out):
    def images(d):
        return {os.path.splitext(f)[0]: os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith((".png", ".jpg", ".jpeg"))}

    for d in (old_dir, new_dir):
        if not os.path.isdir(d):
            print(f"Folder missing: {d}", file=sys.stderr)
            return 2
    old, new = images(old_dir), images(new_dir)
    names = sorted(old.keys() & new.keys())
    if not names:
        print("No images with the same name in both folders", file=sys.stderr)
        return 2
    for name in sorted(old.keys() ^ new.keys()):
        print(f"Only in {'OLD' if name in old else 'NEW'}, skipped: {name}", file=sys.stderr)
    for stale in glob.glob(glob.escape(out) + "_run*"):
        os.remove(stale)
    for run_no, (a, b) in enumerate(((old, new), (new, old)), 1):
        for page, i in enumerate(range(0, len(names), 10), 1):
            items = [(src[n], f"{n} {side}", None) for n in names[i:i + 10] for side, src in (("A", a), ("B", b))]
            sheet(items, 2, width, f"{out}_run{run_no}_{page}.png")
    with open(out + "_key.txt", "w", encoding="utf-8") as f:
        f.write("Run 1: A = old, B = new\nRun 2: A = new, B = old\n")
    print(f"Key (do not give it to the critic): {out}_key.txt")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    v = sub.add_parser("video")
    v.add_argument("video")
    v.add_argument("--shots", required=True)
    v.add_argument("--scene", required=True)
    v.add_argument("--frames", type=int, default=1, help="images per shot")
    fm = sub.add_parser("film")
    fm.add_argument("--shots", required=True)
    fm.add_argument("--dir", required=True, help="folder with <scene>.mp4")
    b = sub.add_parser("block")
    b.add_argument("scenes", nargs="+")
    b.add_argument("--shots", required=True)
    b.add_argument("--dir", required=True)
    b.add_argument("--tag", default="")
    b.add_argument("--frames", type=int, default=4)
    i = sub.add_parser("images")
    i.add_argument("files", nargs="+")
    i.add_argument("--labels", default="")
    c = sub.add_parser("compare")
    c.add_argument("old_dir")
    c.add_argument("new_dir")
    for p in (v, i, fm, b, c):
        p.add_argument("-o", "--out", required=True)
        p.add_argument("--cols", type=int, default=3)
        p.add_argument("--width", type=int, default=480)
    a = ap.parse_args()

    if a.mode == "compare":
        return compare(a.old_dir, a.new_dir, a.width, a.out)

    if a.mode == "images":
        labels = a.labels.split(",") if a.labels else [os.path.splitext(os.path.basename(f))[0] for f in a.files]
        if len(labels) != len(a.files):
            print("Number of --labels does not match the images", file=sys.stderr)
            return 2
        sheet([(f, label, cell_from_name(f)) for f, label in zip(a.files, labels)], a.cols, a.width, a.out)
        return 0

    if a.mode == "block":
        with open(a.shots, encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["scene"] in a.scenes]
        n = max(1, a.frames)
        with tempfile.TemporaryDirectory() as tmp:
            items = []
            for r in rows:
                video = os.path.join(a.dir, r["scene"] + (f"_{a.tag}" if a.tag else "") + ".mp4")
                if not os.path.exists(video):
                    print(f"Video missing: {video}", file=sys.stderr)
                    return 2
                for j in range(n):
                    rel = (j + 0.5) / n * float(r["dur_s"])
                    t = float(r["start_s"]) + rel
                    p = os.path.join(tmp, f"{r['id']}_{j}.png")
                    frame_at(video, t, p)
                    items.append((p, f"{r['id']} {'abcdefgh'[j]} {rel:.1f}s", cell(r, rel, video)))
            sheet(items, n, a.width, a.out)
        return 0

    if a.mode == "film":
        with open(a.shots, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rows = [r for r in rows if r["scene"] != "S00"] or rows   # S00 is the example scene, not part of the film
        missing = sorted({r["scene"] for r in rows if not os.path.exists(os.path.join(a.dir, r["scene"] + ".mp4"))})
        if missing:
            print(f"Scene MP4s missing in {a.dir}: {', '.join(missing)} (run ./film assemble SCENE first)", file=sys.stderr)
            return 2
        with tempfile.TemporaryDirectory() as tmp:
            items = []
            for r in rows:
                t = float(r["start_s"]) + float(r["dur_s"]) / 2
                p = os.path.join(tmp, r["id"] + ".png")
                video = os.path.join(a.dir, r["scene"] + ".mp4")
                frame_at(video, t, p)
                items.append((p, r["id"], cell(r, float(r["dur_s"]) / 2, video)))
            sheet(items, a.cols, a.width, a.out)
        return 0

    if not os.path.exists(a.video):
        print(f"Video missing: {a.video} (run ./film preview {a.scene} first and wait until the queue is done)", file=sys.stderr)
        return 2
    with open(a.shots, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["scene"] == a.scene]
    if not rows:
        print(f"No shots for {a.scene} in {a.shots}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        items = []
        n = max(1, a.frames)
        for r in rows:
            for j in range(n):
                rel = (j + 0.5) / n * float(r["dur_s"])
                t = float(r["start_s"]) + rel
                p = os.path.join(tmp, f"{r['id']}_{j}.png")
                frame_at(a.video, t, p)
                label = f"{r['id']} @{t:.1f}s" if n == 1 else f"{r['id']} {'abcdefgh'[j]} {rel:.1f}s"
                items.append((p, label, cell(r, rel, a.video)))
        sheet(items, n if n > 1 else a.cols, a.width, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
