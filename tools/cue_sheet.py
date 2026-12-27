"""Cue sheet: the sound checklist of a film, made from the shot list (time, what happens on screen, sound needed).

Reads renders/shots.csv (id,scene,start_s,dur_s) and the table of the shot list (`docs/story/SHOTS.md`, columns ID, Action, Sound)
and writes `docs/sound/CUE_SHEET.md`: one line per sound, with a box to tick and a column for the file or a note.
Ticks and notes survive writing it again (matched by shot and sound text), so the sheet can be refreshed whenever the shot list changes.
Film time: from the cut timeline when it exists (the same times as `./film where`; preview first, then final), otherwise the shots in order,
after the title video if there already is one.
The example scene S00 is skipped as soon as the film has another scene.

Call (./film does it):  python3 -I co-director/tools/cue_sheet.py [write|check] --shots renders/shots.csv --text docs/story/SHOTS.md
                          [--out docs/sound/CUE_SHEET.md] [--timeline renders/cut/timeline.csv]… [--title TITLE.mp4] [--lang en|de]
`check` writes nothing; exit 1 when a shot has no sound note, a shot is missing from either file, or a time does not fit.
A sound note of "-" or "none" ("silence"), or a short one that ends in "silent" ("owl silent"), counts as an intended silence, an empty one as
missing.
"""
import argparse
import csv
import os
import re
import subprocess
import sys

LABELS = {
    "en": dict(title="Cue sheet", intro="Every sound the film needs, in film time. Tick a box when the sound is found and placed; write the file or a note in the last column.",
               basis_tl="Times from the cut timeline (like `./film where`).", basis_sum="Times from the shot list in order.", no_title="Without a title (a cut adds the title).",
               plus_title="The title ({s} s) is counted in front.",
               basis_text="Times from the durations in the shot list (the scenes are not built yet); written again later, they come from the scenes.",
               cols=("Done", "Time", "Shot", "On screen", "Sound needed", "File / note"), silence="silence", missing="MISSING: add a sound note to the shot list",
               total="Sounds: {n}, done: {d}, intended silences: {s}, shots without a sound note: {m}."),
    "de": dict(title="Tonliste", intro="Alle Klänge, die der Film braucht, in Filmzeit. Haken setzen, wenn der Klang gefunden und platziert ist; Datei oder Notiz in die letzte Spalte.",
               basis_tl="Zeiten aus dem Schnitt-Zeitplan (wie `./film where`).", basis_sum="Zeiten aus der Shotliste der Reihe nach.", no_title="Ohne Titel (der Schnitt fügt den Titel hinzu).",
               plus_title="Der Titel ({s} s) ist davor mitgezählt.",
               basis_text="Zeiten aus den Dauern der Shotliste (die Szenen sind noch nicht gebaut); beim nächsten Schreiben kommen sie aus den Szenen.",
               cols=("Fertig", "Zeit", "Einstellung", "Im Bild", "Ton gebraucht", "Datei / Notiz"), silence="Stille", missing="FEHLT: Tonvermerk in der Shotliste ergänzen",
               total="Klänge: {n}, fertig: {d}, gewollte Stille: {s}, Einstellungen ohne Tonvermerk: {m}."),
}
SHOT_ID = re.compile(r"S\d+-\d+")
NONE = re.compile(r"^(?:[-–—]+|none|silence|silent|nothing|no\b|stille|kein\w*|nichts|lautlos|stumm)", re.I)  # a cue that says "no sound"
SILENT_END = {"silent", "stumm", "lautlos"}            # "owl silent", "Flügel lautlos"
CHANGE_WORDS = {"fall", "falls", "go", "goes", "turn", "turns", "become", "becomes", "almost", "nearly",  # "crickets fall silent" is work to do
                "wird", "werden", "fast", "nahezu", "beinahe"}


def table_rows(path):
    """{ID: row dict} from all Markdown tables with an ID column (same reading as storyboard.py)."""
    out, head = {}, None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.lstrip().startswith("|"):
                head = None
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if head is None:
                head = cells
            elif "ID" in head and len(cells) == len(head) and not set("".join(cells)) <= set("-: "):
                out[cells[head.index("ID")]] = dict(zip(head, cells))
    return out


def split_sounds(text):
    """Single sounds of one note: split at ';' and ',' outside brackets."""
    text = re.sub(r"`([^`]*)`", r"\1", text).replace("**", "").strip()
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in ";," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [re.sub(r"\s+", " ", p).strip() for p in parts if p.strip()]


def is_silence(cue):
    """True when the note asks for no sound: it starts with a silence word, or is a short "<something> silent"."""
    if NONE.match(cue):
        return True
    words = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", cue).strip(" .!*").lower().split()
    return 2 <= len(words) <= 4 and words[-1] in SILENT_END and not CHANGE_WORDS.intersection(words[:-1])


def shots(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f)]
    if any(r["scene"] != "S00" for r in rows):
        rows = [r for r in rows if r["scene"] != "S00"]
    return rows


def shots_from_text(texts):
    """Fallback before the scene modules exist: shots in the order of the shot list, with its duration column ('Duration s', 's', 'Dauer')."""
    rows, start, scene = [], 0.0, None
    for sid, row in texts.items():
        if not SHOT_ID.fullmatch(sid):
            continue
        if sid.split("-")[0] != scene:
            scene, start = sid.split("-")[0], 0.0
        dur = next((v for k, v in row.items() if k.lower() in ("s", "sec") or k.lower().startswith(("duration", "dauer"))), "")
        m = re.search(r"\d+(?:[.,]\d+)?", dur)
        d = float(m.group().replace(",", ".")) if m else 0.0
        rows.append(dict(id=sid, scene=sid.split("-")[0], start_s=str(start), dur_s=str(d)))
        start += d
    return rows


def title_seconds(path):
    """Length of the title video, 0 if there is none (or ffprobe is missing)."""
    if not path or not os.path.exists(path):
        return 0.0
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True, check=True).stdout
        return float(out.strip())
    except (OSError, ValueError, subprocess.CalledProcessError):
        return 0.0


def film_times(rows, timelines=(), title=0.0):
    """{shot id: film time in s}: from the first timeline that has every shot, else the shots in order after the title."""
    for timeline in timelines:
        if os.path.exists(timeline):
            with open(timeline, encoding="utf-8") as f:
                tl = {r["id"]: float(r["start_s"]) for r in csv.DictReader(l for l in f if not l.startswith("#"))}
            if all(r["id"] in tl for r in rows):
                return {r["id"]: tl[r["id"]] for r in rows}, True
    out, base, scene, scene_start = {}, title, None, title
    for r in rows:
        if r["scene"] != scene:
            scene, scene_start = r["scene"], base
        out[r["id"]] = scene_start + float(r["start_s"])
        base = max(base, out[r["id"]] + float(r["dur_s"]))
    return out, False


def mmss(sec):
    return f"{int(sec // 60)}:{sec % 60:04.1f}"


def key(shot, cue):
    return (shot, re.sub(r"\W+", " ", cue.lower()).strip())


def old_state(path):
    """{(shot, cue): (ticked, note)} from an earlier sheet, so that ticks and notes are kept."""
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\|\s*\[( |x|X)\]\s*\|(.*)\|\s*$", line)
            if not m:
                continue
            cells = [c.strip() for c in m.group(2).split("|")]
            if len(cells) >= 5:
                out[key(cells[1], cells[3])] = (m.group(1).lower() == "x", cells[4])
    return out


def build(rows, texts, times, lang_labels, old, basis):
    L = lang_labels
    lines, n, done, silences, missing = [], 0, 0, 0, []
    for r in rows:
        sid = r["id"]
        action, sound = texts.get(sid, {}).get("Action", ""), texts.get(sid, {}).get("Sound", "")
        t = mmss(times[sid])
        cues = split_sounds(sound)
        if not cues:
            missing.append(sid)
            cues = [None]
        for i, cue in enumerate(cues):
            shown_s, what = sid, action if i == 0 else ""
            if cue is None:
                lines.append(f"| [ ] | {t} | {shown_s} | {what} | {L['missing']} | |")
            elif is_silence(cue):
                silences += 1
                bare = re.fullmatch(r"[-–—]+|none|silence|silent|stille|nothing|nichts", cue, re.I)
                lines.append(f"| · | {t} | {shown_s} | {what} | {L['silence']}{'' if bare else ': ' + cue.lstrip('-–— ')} | |")
            else:
                ticked, note = old.get(key(sid, cue), (False, ""))
                n += 1
                done += ticked
                lines.append(f"| [{'x' if ticked else ' '}] | {t} | {shown_s} | {what} | {cue} | {note} |")
    total = L["total"].format(n=n, d=done, s=silences, m=len(missing))
    head = [f"# {L['title']}", "",
            "<!-- made by `./film cue-sheet` from the shot list; ticks and notes are kept when it is written again -->", "",
            f"{L['intro']} {basis}", "",
            total, "",
            "| " + " | ".join(L["cols"]) + " |", "|---|---|---|---|---|---|"]
    return "\n".join(head + lines) + "\n", missing, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="write", choices=("write", "check"))
    ap.add_argument("--shots", default="renders/shots.csv")
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", default="docs/sound/CUE_SHEET.md")
    ap.add_argument("--timeline", action="append", default=[])
    ap.add_argument("--title", default="")
    ap.add_argument("--lang", default="en")
    a = ap.parse_args()
    if not os.path.exists(a.text):
        sys.exit(f"{a.text} is missing: the shot list comes first (docs/story/SHOTS.md).")
    texts = table_rows(a.text)
    text_ids = [i for i in texts if SHOT_ID.fullmatch(i)]
    rows = shots(a.shots) if os.path.exists(a.shots) else []
    if rows and text_ids and not set(text_ids) <= {r["id"] for r in rows}:
        rows = []  # the scenes do not cover the shot list yet: plan from its durations
    title = title_seconds(a.title)
    if rows:
        times, from_timeline = film_times(rows, a.timeline, title)
        basis = "basis_tl" if from_timeline else "basis_sum"
    else:
        rows = shots_from_text(texts)
        if not rows:
            sys.exit(f"No shots found: write the shot list table in {a.text} (columns ID, Duration s, Action, Sound) or build a scene first.")
        times, from_timeline = film_times(rows, title=title)
        basis = "basis_text"
    L = LABELS.get(a.lang.lower().split("-")[0], LABELS["en"])
    note = L[basis]
    if not from_timeline:
        note += " " + (L["plus_title"].format(s=f"{title:g}") if title else L["no_title"])
    md, missing, total = build(rows, texts, times, L, old_state(a.out), note)
    errs = [f"{sid}: no sound note in {a.text} (write what is heard, or '-' for intended silence)" for sid in missing if sid in texts]
    errs += [f"{r['id']}: shot is not in {a.text}" for r in rows if r["id"] not in texts]
    ids = {r["id"] for r in rows}
    errs += [f"{sid}: in {a.text}, but no such shot in {a.shots}" for sid in text_ids if sid not in ids]
    if a.mode == "write":
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Cue sheet written: {a.out} ({len(rows)} shots)")
        print(total)
    if errs:
        print(f"{len(errs)} problem(s):")
        for e in errs:
            print("  " + e)
        return 1
    if a.mode == "check":
        print(f"Cue sheet check: all {len(rows)} shots have a sound note.")
    return 0


sys.exit(main())
