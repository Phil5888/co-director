#!/usr/bin/env python3
"""Sound collection (P8): search Freesound for candidates, download and level previews, audition page, choice with license list.

    cd ~/repos/MY_FILM
    ./film sounds search "church bell" [--ambience] [--max 20]   # Freesound search, CC0 and CC BY only (no NC); needs an API key
    ./film sounds fetch                                          # all rows of CANDIDATES.csv: get data, download preview, trim, level
    ./film sounds page [--embed]                                 # renders/auditions/index.html (--embed: one file with the audio inside, to share)
    ./film sounds choose SOUND VARIANT                           # take the choice: assets/audio/SOUND.mp3, SOUNDS.csv, LICENSES.csv
    ./film sounds check                                          # only allowed licenses, every file in assets/audio has a license line

The candidates come from `docs/sound/CANDIDATES.csv` (columns see COLS; `start`/`length` in seconds trim the preview,
empty = leading silence removed, ambience 30 s, otherwise at most 8 s). Downloaded are the Freesound previews (MP3 ≈ 128 kbit/s, no login);
the originals (WAV) would need a login per download. All previews are brought to the same loudness (−20 LUFS), so that the louder sound
is not mistaken for the better one.

API key: environment variable FREESOUND_KEY (free, from freesound.org/apiv2/apply).
"""
import argparse
import base64
import csv
import datetime
import html
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.environ.get("FILM_ROOT") or os.getcwd()
DOCS = os.path.join(ROOT, "docs", "sound")
CATALOG = os.path.join(DOCS, "SOUNDS.csv")
CANDIDATES = os.path.join(DOCS, "CANDIDATES.csv")
PREVIEWS = os.path.join(ROOT, "renders", "auditions")
AUDIO = os.path.join(ROOT, "assets", "audio")
LICENSES = os.path.join(AUDIO, "LICENSES.csv")
COLS = ["sound", "variant", "source", "id", "name", "author", "license", "link", "duration", "start", "length", "chosen", "note"]
LICENSE_COLS = ["file", "sound", "source", "id", "name", "author", "license", "link", "date"]
CATALOG_COLS = ["sound", "layer", "description", "file", "source", "license"]
ALLOWED = ("CC0", "CC BY 3.0", "CC BY 4.0")
API = "https://freesound.org/apiv2/"
LUFS = -20


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows, cols):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def api(path, **params):
    # without a key Freesound answers 401 (a proxy may add the key on the way)
    key = os.environ.get("FREESOUND_KEY", "x")
    req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params), headers={"Authorization": "Token " + key})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            sys.exit(f"Freesound refused the request (HTTP {e.code}): set your API key in the environment variable FREESOUND_KEY")
        raise


def short_license(url):
    if "publicdomain/zero" in url:
        return "CC0"
    for v in ("4.0", "3.0"):
        if "/licenses/by/" + v in url:
            return "CC BY " + v
    return "NOT ALLOWED (" + url + ")"


def cmd_search(a):
    duration = "[20 TO 600]" if a.ambience else "[0.1 TO 20]"
    res = api("search/text/", query=a.query, page_size=a.max, filter=f'license:("Creative Commons 0" OR "Attribution") duration:{duration}',
              fields="id,name,license,duration,username,avg_rating,num_ratings,num_downloads")["results"]
    for x in res:
        print(f"{x['id']:>7}  {short_license(x['license']):9} {x['duration']:6.1f}s  ★{x['avg_rating']:.1f} ({x['num_ratings']})"
              f"  ↓{x['num_downloads']:<6} {x['username'][:16]:16} {x['name'][:60]}")


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def loudness(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "apad=whole_dur=5,ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    values = [z.split()[1] for z in out.splitlines() if z.strip().startswith("I:")]
    return float(values[-1])


def duration_s(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    if out in ("", "N/A"):
        sys.exit(f"{os.path.relpath(path, ROOT)}: empty after trimming (silence?), set start/length in CANDIDATES.csv")
    return float(out)


def preview_path(r):
    return os.path.join(PREVIEWS, f"{r['sound']}_{r['variant']}.mp3")


def cmd_fetch(a):
    rows = read(CANDIDATES)
    catalog = {k["sound"]: k for k in read(CATALOG)}
    os.makedirs(os.path.join(PREVIEWS, "raw"), exist_ok=True)
    for r in rows:
        if r["source"] != "freesound":
            continue
        raw = os.path.join(PREVIEWS, "raw", r["id"] + ".mp3")
        if not r["name"] or not os.path.exists(raw):
            time.sleep(1.2)  # Freesound allows 60 requests per minute
            x = api(f"sounds/{r['id']}/", fields="id,name,license,duration,username,url,previews")
            r.update(name=x["name"], author=x["username"], license=short_license(x["license"]), link=x["url"], duration=f"{x['duration']:.1f}")
            if not os.path.exists(raw):
                urllib.request.urlretrieve(x["previews"]["preview-hq-mp3"], raw)
        ambience = catalog.get(r["sound"], {}).get("layer") == "ambience"
        length = float(r["length"] or (30 if ambience else 8))
        target = preview_path(r)
        if os.path.exists(target) and not a.redo:
            continue
        filt = []
        if not r["start"] and not ambience:
            filt.append("silenceremove=start_periods=1:start_threshold=-50dB")
        filt += [f"atrim=0:{length}", "asetpts=N/SR/TB"]
        pre = ["-ss", r["start"]] if r["start"] else []
        temp = target[:-4] + ".wav"
        ffmpeg(*pre, "-i", raw, "-af", ",".join(filt), "-ar", "48000", "-ac", "2", temp)
        # measure loudness (padded with silence so that 0.2 s sounds can be measured; silence does not count), then level linearly
        lufs = loudness(temp)
        real = min(length, duration_s(temp))
        fade = min(1.5 if ambience else 0.3, real / 4)
        ffmpeg("-i", temp, "-af", f"volume={LUFS - lufs:.2f}dB,alimiter=limit=0.89:level=false,afade=t=in:d=0.005,"
               f"afade=t=out:st={max(0.0, real - fade):.3f}:d={fade:.3f}", "-b:a", "160k", target)
        os.remove(temp)
        print("ok", os.path.relpath(target, ROOT), r["license"], r["name"][:50])
    write(CANDIDATES, rows, COLS)


def cmd_page(a):
    rows = read(CANDIDATES)
    catalog = {k["sound"]: k for k in read(CATALOG)}
    parts = []
    for sound in dict.fromkeys(r["sound"] for r in rows):
        k = catalog.get(sound, {})
        cards = []
        for r in (x for x in rows if x["sound"] == sound):
            p = preview_path(r)
            if not os.path.exists(p):
                continue
            src = ("data:audio/mpeg;base64," + base64.b64encode(open(p, "rb").read()).decode()) if a.embed else os.path.basename(p)
            chosen = " chosen" if r["chosen"] == "yes" else ""
            cards.append(f'<div class="card{chosen}" data-sound="{html.escape(sound)}" data-var="{html.escape(r["variant"])}"><b>{html.escape(r["variant"])}</b>'
                         f'<audio controls preload="none" src="{html.escape(src)}"></audio>'
                         f'<small>{html.escape(r["name"][:60])} · {html.escape(r["author"])} · {html.escape(r["license"])}</small>'
                         f'<button type="button">choose {html.escape(r["variant"])}</button></div>')
        parts.append(f'<section><h2>{html.escape(k.get("description") or sound)}</h2><p class="key">{html.escape(sound)}</p>{"".join(cards)}</section>')
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Auditions</title>
<style>
body{{font:15px/1.4 system-ui,sans-serif;margin:0 auto;max-width:980px;padding:16px;background:#16181c;color:#e8e8e8}}
h1{{font-size:22px}} h2{{font-size:17px;margin:0}} .key{{color:#8a8f98;margin:2px 0 8px;font-size:12px}}
section{{background:#1f2228;border-radius:10px;padding:12px 14px;margin:12px 0}}
.card{{display:grid;grid-template-columns:28px 1fr auto;gap:4px 10px;align-items:center;padding:6px;border-radius:8px}}
.card small{{grid-column:2;color:#9aa0a8}} .card button{{grid-row:1/3;grid-column:3}} audio{{width:100%;height:34px}}
.chosen{{background:#24452f}} button{{background:#2d3a52;color:#fff;border:0;border-radius:6px;padding:8px 12px;cursor:pointer}}
#choice{{position:sticky;bottom:0;background:#0f1114;padding:10px;border-radius:8px;margin-top:16px}}
#choice textarea{{width:100%;height:60px;background:#1f2228;color:#e8e8e8;border:1px solid #333;border-radius:6px}}
</style></head><body><h1>Auditions: key sounds</h1>
<p>Three suggestions per sound, all at the same loudness. Headphones help. Choose one per sound; the text to copy into the chat then
appears below. If you like none of them, just write "none" and what is missing.</p>
{"".join(parts)}
<div id="choice"><b>Your choice</b> <button type="button" id="copy">Copy</button><textarea id="text" readonly></textarea></div>
<script>
const choice = {{}};
function show() {{ document.getElementById('text').value = 'Auditions: ' + Object.entries(choice).map(([k, v]) => k + ' ' + v).join(', '); }}
document.querySelectorAll('.card button').forEach(b => b.addEventListener('click', () => {{
  const card = b.closest('.card'); const k = card.dataset.sound;
  document.querySelectorAll('.card').forEach(x => {{ if (x.dataset.sound === k) x.classList.remove('chosen'); }});
  card.classList.add('chosen'); choice[k] = card.dataset.var; show();
}}));
document.querySelectorAll('audio').forEach(a => a.addEventListener('play', () =>
  document.querySelectorAll('audio').forEach(o => {{ if (o !== a) o.pause(); }})));
document.getElementById('copy').addEventListener('click', () => {{ const t = document.getElementById('text'); navigator.clipboard.writeText(t.value).catch(() => {{ t.select(); }}); }});
</script></body></html>"""
    target = os.path.join(PREVIEWS, "auditions_share.html" if a.embed else "index.html")
    os.makedirs(PREVIEWS, exist_ok=True)
    open(target, "w", encoding="utf-8").write(page)
    print(os.path.relpath(target, ROOT), f"{os.path.getsize(target) / 1e6:.1f} MB")


def cmd_choose(a):
    rows = read(CANDIDATES)
    hits = [r for r in rows if r["sound"] == a.sound and r["variant"] == a.variant]
    if not hits:
        sys.exit(f"{a.sound} {a.variant} is not in CANDIDATES.csv")
    r = hits[0]
    if r["license"] not in ALLOWED:
        sys.exit(f"License {r['license']} is not allowed (only CC0/CC BY)")
    for x in rows:
        if x["sound"] == a.sound:
            x["chosen"] = "yes" if x is r else ""
    write(CANDIDATES, rows, COLS)
    os.makedirs(AUDIO, exist_ok=True)
    file = f"{a.sound}.mp3"
    with open(preview_path(r), "rb") as src, open(os.path.join(AUDIO, file), "wb") as dst:
        dst.write(src.read())
    lic = [x for x in read(LICENSES) if x["file"] != file]
    lic.append(dict(file=file, sound=a.sound, source=r["source"], id=r["id"], name=r["name"], author=r["author"],
                    license=r["license"], link=r["link"], date=datetime.date.today().isoformat()))
    write(LICENSES, sorted(lic, key=lambda x: x["file"]), LICENSE_COLS)
    catalog = read(CATALOG)
    if not any(k["sound"] == a.sound for k in catalog):
        catalog.append({"sound": a.sound})
    for k in catalog:
        if k["sound"] == a.sound:
            k.update(file="assets/audio/" + file, source=f"{r['source']}:{r['id']} {r['author']}", license=r["license"])
    write(CATALOG, catalog, list(dict.fromkeys(CATALOG_COLS + [c for k in catalog for c in k])))
    print("chosen:", a.sound, a.variant, r["license"], r["name"])


def cmd_check(a):
    errors = 0
    lic = {x["file"]: x for x in read(LICENSES)}
    for x in lic.values():
        if x["license"] not in ALLOWED:
            print("ERROR license:", x["file"], x["license"]); errors += 1
        if x["license"] != "CC0" and not x["author"]:
            print("ERROR attribution missing:", x["file"]); errors += 1
    if os.path.isdir(AUDIO):
        for n in sorted(os.listdir(AUDIO)):
            if n.endswith((".mp3", ".wav", ".ogg", ".flac")) and n not in lic:
                print("ERROR no license line:", n); errors += 1
    for r in read(CANDIDATES):
        if r["license"] and r["license"] not in ALLOWED:
            print("ERROR candidate with a license that is not allowed:", r["sound"], r["variant"], r["license"]); errors += 1
    print(f"{len(lic)} files with a license, {errors} errors")
    return 1 if errors else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--ambience", action="store_true"); s.add_argument("--max", type=int, default=15)
    s = sub.add_parser("fetch"); s.add_argument("--redo", action="store_true", help="trim the previews again")
    s = sub.add_parser("page"); s.add_argument("--embed", action="store_true")
    s = sub.add_parser("choose"); s.add_argument("sound"); s.add_argument("variant")
    sub.add_parser("check")
    a = p.parse_args()
    sys.exit({"search": cmd_search, "fetch": cmd_fetch, "page": cmd_page, "choose": cmd_choose, "check": cmd_check}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
