#!/usr/bin/env python3
"""Sheets for developing a new style (Pillow), called through ./film style; process: co-director/docs/NEW_STYLE.md.

  fetch URL...      download pictures (picture addresses, or pages whose pictures are taken) into references/candidates/
                    and build a numbered sheet to choose from; --new drops the earlier candidates
  pick NUMBER...    copy the chosen candidates to references/style/ (--to characters) and note the source in references/SOURCES.md
  compare [LIST]    comparison sheet from references/COMPARE.csv: reference beside our picture, same pose or feeling, enlarged
  seen              remember what is on the comparison sheet as "seen last" (run after the director has seen it)

COMPARE.csv columns: label,reference,reference_crop,own,own_crop. A crop is "x0 y0 x1 y1" in pixels, or all four between 0 and 1
as fractions of the picture, or empty for the whole picture. Paths are relative to the film folder.
"""
import argparse, csv, hashlib, io, json, os, re, shutil, sys, unicodedata, urllib.parse, urllib.request
from html.parser import HTMLParser
from PIL import Image, ImageDraw, ImageFont

AGENT = "co-director-style-refs"
MAX_BYTES = 15 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 40_000_000
BG, INK, DIM = (236, 236, 236), (20, 20, 20), (120, 120, 120)


# system fonts with accented letters (labels come in the film language); Pillow's own font lacks them
FONTS = ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc", "C:/Windows/Fonts/arial.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
PLAIN = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss", "é": "e", "è": "e"})


def text(draw, xy, s, size, fill):
    for path in FONTS:
        if os.path.exists(path):
            draw.text(xy, s, font=ImageFont.truetype(path, size), fill=fill)
            return
    try:
        f = ImageFont.load_default(size=size)
    except TypeError:            # Pillow before 10.1 has only the tiny bitmap font
        f = ImageFont.load_default()
    draw.text(xy, s.translate(PLAIN), font=f, fill=fill)


def flat(im):
    """RGB on white, so that transparent line art stays readable."""
    im = im.convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")


def fit(im, w, h):
    """Scale into w x h, enlarging small crops as well."""
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def paste_centred(canvas, im, x, y, w, h):
    canvas.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))


# ---------------------------------------------------------------- fetch and pick

class Pictures(HTMLParser):
    """Picture addresses of a page, the page's own preview picture first."""

    def __init__(self):
        super().__init__()
        self.first, self.rest = [], []

    def handle_starttag(self, tag, attrs):
        a = {k: v for k, v in attrs if v}
        if tag == "meta" and (a.get("property") or a.get("name")) in ("og:image", "twitter:image") and a.get("content"):
            self.first.append(a["content"])
        elif tag in ("img", "source"):
            sets = a.get("srcset") or a.get("data-srcset")
            if sets:          # the widest entry is listed with the largest number
                entries = [(float(m[2] or 1), m[1]) for m in re.finditer(r"\s*(\S+?)(?:\s+([\d.]+)[wx])?\s*(?:,|$)", sets)]
                if entries:
                    self.rest.append(max(entries)[1])
            src = a.get("data-src") or a.get("src")
            if src:
                self.rest.append(src)
        elif tag == "a" and re.search(r"\.(jpe?g|png|webp|gif)(\?|$)", a.get("href", ""), re.I):
            self.rest.append(a["href"])


def web(url):
    return urllib.parse.urlsplit(url).scheme in ("http", "https")


def download(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("larger than 15 MB")
        return data, r.headers.get_content_type(), r.geturl()


def load_candidates(folder):
    path = os.path.join(folder, "candidates.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_candidates(folder, items):
    with open(os.path.join(folder, "candidates.json"), "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)


def fetch(a):
    os.makedirs(a.dir, exist_ok=True)
    items = load_candidates(a.dir)
    if a.new:
        for it in items:
            p = os.path.join(a.dir, os.path.basename(it["file"]))
            if os.path.exists(p):
                os.remove(p)
        items = []
        save_candidates(a.dir, items)
    seen = {it["sha1"] for it in items} | {it["url"] for it in items}
    added = 0

    def keep(data, url, page):
        nonlocal added
        digest = hashlib.sha1(data).hexdigest()
        if digest in seen:
            return False
        im = Image.open(io.BytesIO(data))
        if min(im.size) < a.min:
            return False
        im = flat(im)            # decoded and written anew: nothing but the pixels is kept
        im.thumbnail((2400, 2400), Image.LANCZOS)
        n = max([it["n"] for it in items], default=0) + 1
        name = f"{n:03d}.png"
        im.save(os.path.join(a.dir, name))
        items.append({"n": n, "file": name, "url": url, "page": page, "sha1": digest, "size": list(im.size)})
        seen.update((digest, url))
        added += 1
        return True

    for url in a.urls:
        if added >= a.max:
            break
        if not web(url):
            print(f"Skipped (only http and https): {url}")
            continue
        try:
            data, kind, final = download(url)
            if kind.startswith("image/"):
                if not keep(data, final, ""):
                    print(f"Skipped (already there or shorter side under {a.min} px): {url}")
                continue
            page = Pictures()
            page.feed(data.decode("utf-8", "replace"))
        except Exception as e:                      # one dead address must not stop the others
            print(f"Not loaded: {url} ({e})")
            continue
        links = [u for u in dict.fromkeys(urllib.parse.urljoin(final, s.strip()) for s in page.first + page.rest) if web(u)]
        got = 0
        for link in links[:60]:
            if got >= a.per_page or added >= a.max:
                break
            if link in seen:
                continue
            try:
                data, kind, real = download(link)
                got += bool(kind.startswith("image/") and keep(data, real, final))
            except Exception:
                continue
        if not got:
            print(f"No new picture of at least {a.min} px on {url} (the site may load them by script or block downloads)")
    save_candidates(a.dir, items)
    if not items:
        print("No candidates. Ask the director for screenshots, or try other pages.", file=sys.stderr)
        return 1
    choice_sheet(items, a.dir, a.output)
    print(f"Added {added}, {len(items)} candidates in all")
    return 0


def choice_sheet(items, folder, out):
    cols, w, h, head = 4, 380, 300, 30
    rows = (len(items) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * (w + 10), rows * (h + head + 10)), BG)
    d = ImageDraw.Draw(canvas)
    for i, it in enumerate(items):
        x, y = (i % cols) * (w + 10), (i // cols) * (h + head + 10)
        host = urllib.parse.urlsplit(it["page"] or it["url"]).netloc.removeprefix("www.")
        text(d, (x + 6, y + 6), f"{it['n']}   {host[:30]}", 18, INK)
        with Image.open(os.path.join(folder, os.path.basename(it["file"]))) as im:
            paste_centred(canvas, fit(im.convert("RGB"), w, h), x, y + head, w, h)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    canvas.save(out)
    print(f"Choice sheet: {out}")


def pick(a):
    items = {it["n"]: it for it in load_candidates(a.dir)}
    missing = [n for n in a.numbers if n not in items]
    if missing:
        print(f"No candidate with number {', '.join(map(str, missing))}", file=sys.stderr)
        return 2
    refs = os.path.dirname(os.path.abspath(a.dir))
    target = os.path.join(refs, a.to)
    os.makedirs(target, exist_ok=True)
    sources = os.path.join(refs, "SOURCES.md")
    lines = []
    for n in a.numbers:
        it, k = items[n], 1
        while os.path.exists(os.path.join(target, f"ref-{k:02d}.png")):
            k += 1
        shutil.copyfile(os.path.join(a.dir, os.path.basename(it["file"])), os.path.join(target, f"ref-{k:02d}.png"))
        source = it["url"] + (f" (page {it['page']})" if it["page"] else "")
        lines.append(f"- {a.to}/ref-{k:02d}.png, from {source}" + (f", liked: {a.note}" if a.note else ""))
        print(f"{n} → {os.path.relpath(os.path.join(target, f'ref-{k:02d}.png'))}")
    new = not os.path.exists(sources)
    with open(sources, "a", encoding="utf-8") as f:
        f.write(("# Sources\n\n" if new else "") + "\n".join(lines) + "\n")
    return 0


# ---------------------------------------------------------------- compare

def crop(path, box):
    im = flat(Image.open(path))
    box = box.replace(",", " ").split()
    if not box:
        return im
    v = [float(x) for x in box]
    if len(v) != 4:
        raise ValueError(f"crop needs four numbers, got '{' '.join(box)}'")
    if all(0 <= x <= 1 for x in v):
        v = [v[0] * im.width, v[1] * im.height, v[2] * im.width, v[3] * im.height]
    v = [max(0, round(v[0])), max(0, round(v[1])), min(im.width, round(v[2])), min(im.height, round(v[3]))]
    if v[2] <= v[0] or v[3] <= v[1]:
        raise ValueError(f"crop '{' '.join(box)}' is empty for {path} ({im.width}x{im.height})")
    return im.crop(v)


def slug(label):
    s = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40] + "-" + hashlib.sha1(label.encode()).hexdigest()[:6]


def compare(a):
    if not os.path.exists(a.list):
        print(f"List missing: {a.list} (columns label,reference,reference_crop,own,own_crop)", file=sys.stderr)
        return 2
    with open(a.list, encoding="utf-8-sig", newline="") as f:
        rows = [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
    rows = [r for r in rows if r.get("label")]
    if not rows:
        print(f"No rows in {a.list}", file=sys.stderr)
        return 2
    if len({r["label"] for r in rows}) != len(rows):
        print("Each label must occur once", file=sys.stderr)
        return 2
    os.makedirs(a.state, exist_ok=True)
    cells = []
    for r in rows:
        try:
            ref = crop(r["reference"], r.get("reference_crop", ""))
            own = crop(r["own"], r.get("own_crop", "")) if os.path.exists(r.get("own", "")) else None
        except (OSError, KeyError, ValueError) as e:
            print(f"Row '{r['label']}': {e}", file=sys.stderr)
            return 2
        key = slug(r["label"])
        now, old = os.path.join(a.state, key + ".png"), os.path.join(a.state, key + ".seen.png")
        if own:
            own.save(now)
        else:
            print(f"Row '{r['label']}': our picture is missing ({r.get('own') or 'no path'})")
            if os.path.exists(now):
                os.remove(now)
        cells.append((r["label"], ref, flat(Image.open(old)) if os.path.exists(old) else None, own))

    seen_col = any(c[2] for c in cells)
    heads = ["reference"] + (["seen last"] if seen_col else []) + ["now"]
    size, stamp, head, gap = 520, 120, 40, 12
    width = len(heads) * (size + gap) + stamp + gap
    stem, ext = os.path.splitext(a.output)
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    pages = [cells[i:i + a.rows] for i in range(0, len(cells), a.rows)]
    number = 0
    for p, page in enumerate(pages):
        canvas = Image.new("RGB", (width, len(page) * (size + head + gap)), BG)
        d = ImageDraw.Draw(canvas)
        for i, (label, ref, old, own) in enumerate(page):
            number += 1
            y = i * (size + head + gap)
            text(d, (6, y + 8), f"{number}   {label}", 24, INK)
            for c, (name, im) in enumerate(zip(heads, [ref] + ([old] if seen_col else []) + [own])):
                x = c * (size + gap)
                text(d, (x + size - 110, y + 12), name, 18, DIM)
                if im:
                    paste_centred(canvas, fit(im, size, size), x, y + head, size, size)
                else:
                    d.rectangle([x, y + head, x + size, y + head + size], outline=DIM)
                    text(d, (x + 20, y + head + 20), "no picture yet", 20, DIM)
            x = len(heads) * (size + gap)          # stamp size: does it still read when small? reference above, ours below
            text(d, (x, y + 14), "small", 16, DIM)
            for j, im in enumerate((ref, own)):
                if im:
                    paste_centred(canvas, fit(im, stamp, stamp), x, y + head + j * (stamp + gap), stamp, stamp)
        out = a.output if p == 0 else f"{stem}_{p + 1}{ext}"
        canvas.save(out)
        print(f"Comparison sheet: {out} ({len(page)} rows)")
    p = len(pages) + 1                              # sheets left over from a longer list
    while os.path.exists(f"{stem}_{p}{ext}"):
        os.remove(f"{stem}_{p}{ext}")
        p += 1
    return 0


def seen(a):
    names = [n for n in os.listdir(a.state) if n.endswith(".png") and not n.endswith(".seen.png")] if os.path.isdir(a.state) else []
    for n in names:
        shutil.copyfile(os.path.join(a.state, n), os.path.join(a.state, n[:-4] + ".seen.png"))
    print(f"Remembered as seen: {len(names)} pictures")
    return 0 if names else 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("urls", nargs="+")
    f.add_argument("--new", action="store_true")
    f.add_argument("--max", type=int, default=24, help="pictures added per call")
    f.add_argument("--per-page", type=int, default=6)
    f.add_argument("--min", type=int, default=300, help="shortest side in pixels")
    f.add_argument("--dir", default="references/candidates")
    f.add_argument("-o", "--output", default="renders/sheets/reference_choice.png")
    k = sub.add_parser("pick")
    k.add_argument("numbers", nargs="+", type=int)
    k.add_argument("--to", choices=("style", "characters"), default="style")
    k.add_argument("--note", default="")
    k.add_argument("--dir", default="references/candidates")
    c = sub.add_parser("compare")
    c.add_argument("list", nargs="?", default="references/COMPARE.csv")
    c.add_argument("--rows", type=int, default=4, help="rows per sheet")
    c.add_argument("--state", default="renders/style_compare")
    c.add_argument("-o", "--output", default="renders/sheets/style_compare.png")
    s = sub.add_parser("seen")
    s.add_argument("--state", default="renders/style_compare")
    a = p.parse_args()
    if a.cmd == "compare" and a.rows < 1:
        p.error("--rows must be at least 1")
    sys.exit({"fetch": fetch, "pick": pick, "compare": compare, "seen": seen}[a.cmd](a))


if __name__ == "__main__":
    main()
