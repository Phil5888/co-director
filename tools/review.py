"""Review tool: watch the whole film in the browser and put comments straight onto the picture.

The director picks a scene or file in the tree of the film's renders folder (every file is shown), plays the videos back to back, steps
through single frames with the arrow keys, comments at any spot of the picture (stored as JSON) and then says "scene 1 done" in the chat.
The tab "Jobs" shows everything that is running, waiting or just finished (render queue, direct Blender runs, sessions fixing a scene).

  python3 -I review.py serve FOLDER [--sheets DIR] [--renders DIR] [--sound-dir DIR] [--catalog CSV] [--fps 24] [--port 8765] [--no-open]   (./film review)
  python3 -I review.py list FOLDER [S03 …] [--all] [--json]                    (./film comments)
  python3 -I review.py implemented FOLDER S03-K01 [--answer "…"]               (./film comments --implemented …)
  python3 -I review.py done FOLDER S03-K01 [--answer "…"]                      (./film comments --done …)
  python3 -I review.py blocked FOLDER S03-K01 --answer "question"             (./film comments --waiting …)
  python3 -I review.py reopen FOLDER S03-K01 [--answer "State: …"]             (./film comments --open …)
  python3 -I review.py correction-start FOLDER S03 "what is happening"        (./film correction-start …, again = renew the message)
  python3 -I review.py correction-end FOLDER S03                              (./film correction-end …)
  python3 -I review.py corrections FOLDER                                     (./film corrections: all markers with their age)
  python3 -I review.py serve-all FOLDER…                                      (./film review-all: every film below the folders on one page)
  python3 -I review.py list-all FOLDER… [--film NAME] [--implemented ID …]    (./film comments-all: comments of all these films)

All films: a film is a folder with final/ (finished videos) and/or renders/, also one level lower in project/ or project-<variant>/. The same film
in several folders (git worktrees) is one entry. Comments stay beside the video they belong to: <final or renders/…>/_review/<video>.json.

Recognised are every subfolder with a video and/or an image sequence (images directly in it or in frames/), every video directly in the
folder and every single image directly in the folder (a numbered sequence counts as one scene). --sheets names the folder of the contact
sheets; the same applies there.
Comments are in <FOLDER>/_review/<scene>.json, the commented frame as a copy in <FOLDER>/_review/frames/: the scene folder itself is
replaced by every render (scene_frames.py), so comments and the before picture survive.
"Being fixed" markers (a session is working on the scene) are in <FOLDER>/_review/correction/<scene>.json, with a time stamp; without renewal
a marker counts as stale after STALE_H hours.
Sound: if --sound-dir holds a sound track with the name of the video (S01.mp4 ↔ S01.wav, from sound_mix.py), the page plays it in sync.
Comments can carry a time span (`span`); `list` names the sound lines inside it (from <sound-dir>/<scene>.csv). The page /sounds shows every
sound of the catalog (--catalog, column `file`) to listen to and comment on; those comments are in <sound-dir>/_review/<sound>.json.
Standard library only; the server can only be reached from this computer (127.0.0.1).
"""
import argparse, contextlib, datetime, functools, json, mimetypes, os, re, shutil, subprocess, sys, tempfile, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
try:
    import fcntl
    msvcrt = None
except ImportError:      # Windows
    import msvcrt

VIDEO = (".mp4", ".mov", ".m4v", ".webm")
IMAGE = (".jpg", ".jpeg", ".png", ".webp")
AUDIO = (".wav", ".m4a", ".mp3", ".ogg")
STORE = "_review"
FRAME_RE = re.compile(r"^(?P<shot>.+?)_\+(?P<sec>\d+(?:\.\d+)?)s_f(?P<n>\d+)$")   # names from scene_frames.py
NAME_RE = re.compile(r"^[^/\\\x00.][^/\\\x00]*$")
CORR = "correction"           # subfolder of _review/ for "being fixed" markers
STALE_H = 3                   # a marker counts as active this long without renewal, then as stale
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "review.html")
SOUNDS_PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "review_sounds.html")


class Problem(Exception):
    """Error with plain text for the page or the terminal."""


def natural(s):
    return [(0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in re.split(r"(\d+)", s) if p]


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


# ---------- Reading folders ----------

def files_in(path, exts):
    try:
        names = [n for n in os.listdir(path) if not n.startswith(".") and n.lower().endswith(exts)]
    except (FileNotFoundError, NotADirectoryError, PermissionError):
        return []
    return sorted(names, key=natural)


def mtime(path):
    try:
        return os.stat(path).st_mtime
    except OSError:
        return 0.0


def frame_list(root, rel):
    """Image sequence of a subfolder; rel "" = the folder itself."""
    out = []
    for i, name in enumerate(files_in(os.path.join(root, rel), IMAGE), start=1):
        m = FRAME_RE.match(os.path.splitext(name)[0])
        out.append({"file": f"{rel}/{name}" if rel else name, "n": int(m["n"]) if m else i, "shot": m["shot"] if m else None,
                    "sec": float(m["sec"]) if m else None})
    out.sort(key=lambda f: f["n"])
    return out


def is_sequence(names):
    stems = [os.path.splitext(n)[0] for n in names]
    return len(stems) > 1 and all(s.isdigit() or FRAME_RE.match(s) for s in stems)


def walk(renders):
    for path, dirs, _ in os.walk(renders):
        dirs[:] = sorted((d for d in dirs if not d.startswith(".") and d != STORE), key=natural)
        yield path


# ---------- File tree ----------

def tree_tops(renders, *extra):
    """Folders at the top of the tree: the renders folder, plus the given folders if they lie outside of it."""
    tops = []
    for p in (renders, *extra):
        if p and os.path.isdir(p) and not any(p == t or p.startswith(t + os.sep) for t in tops):
            tops.append(p)
    return tops


def in_tops(tops, path):
    real = os.path.realpath(path)
    return any(os.path.commonpath([os.path.realpath(t), real]) == os.path.realpath(t) for t in tops)


def is_scene_dir(path):
    """A folder that holds exactly one scene: one video, or a frames/ folder, or a numbered image sequence."""
    return len(files_in(path, VIDEO)) == 1 or bool(files_in(os.path.join(path, "frames"), IMAGE)) or is_sequence(files_in(path, IMAGE))


def scene_of_dir(tops, path):
    """The scene folder this folder belongs to (the folder itself or its frames/), else None. Tops never are scenes."""
    if path in tops:
        return None
    up = os.path.dirname(path)
    if os.path.basename(path) == "frames" and up not in tops and is_scene_dir(up):
        return up
    return path if is_scene_dir(path) else None


def scene_time(path):
    """When a scene folder was rendered: its newest video (else the folder itself)."""
    return max([mtime(os.path.join(path, v)) for v in files_in(path, VIDEO)] or [mtime(path)])


def list_dir(tops, path):
    """One level of the tree. `open` says what the page shows on a click: scan folder `root`, scene `name`, file `file` below root."""
    if not os.path.isdir(path) or not in_tops(tops, path):
        raise Problem(f"Folder not found: {path}")
    try:
        names = os.listdir(path)
    except PermissionError:
        raise Problem(f"No access to {path}")
    here = scene_of_dir(tops, path)
    dirs, files = [], []
    for n in sorted((n for n in names if not n.startswith(".") and n != STORE), key=natural):
        p = os.path.join(path, n)
        if os.path.isdir(p):
            sd = scene_of_dir(tops, p)
            dirs.append({"name": n, "path": p, "kind": "dir", "mtime": scene_time(p) if sd else mtime(p), "open": {"root": os.path.dirname(sd), "name": os.path.basename(sd), "file": os.path.basename(sd)} if sd else None})
            continue
        low = n.lower()
        kind = "video" if low.endswith(VIDEO) else "image" if low.endswith(IMAGE) else "audio" if low.endswith(AUDIO) else "file"
        target = None
        if kind in ("video", "image"):
            target = {"root": os.path.dirname(here), "name": os.path.basename(here), "file": os.path.relpath(p, os.path.dirname(here))} if here \
                else {"root": path, "name": None, "file": n}
        files.append({"name": n, "path": p, "kind": kind, "open": target, "mtime": mtime(p)})
    return {"path": path, "entries": dirs + files}


def comment_state(c, version):
    """open / waiting (implemented, no new render yet) / ready (render is newer than the fix) / blocked / done."""
    if c["status"] != "implemented":
        return c["status"]
    return "ready" if version > c.get("implemented_at", float("inf")) else "waiting"


def node_path(root, scene):
    """Path of the tree node of a scene: its folder, or the loose file."""
    rel = scene["video"] or scene["frames"][0]["file"]
    return os.path.join(root, rel.split("/")[0])


def review_summary(tops):
    """Comment counts for the tree badges: per scene node, and per folder with comments how many scenes are reviewed."""
    nodes, dirs = {}, {}
    for top in tops:
        for path, subs, _ in os.walk(top):
            subs[:] = sorted((d for d in subs if not d.startswith(".") and d not in (STORE, "frames")), key=natural)
            if not os.path.isdir(os.path.join(path, STORE)):
                continue
            try:
                scenes = scan(path)
            except Problem:
                continue
            dirs[path] = {"total": len(scenes), "reviewed": sum(1 for s in scenes if s["reviewed"])}
            for s in scenes:
                n = {k: 0 for k in ("open", "blocked", "ready", "waiting")}
                for c in s["comments"]:
                    st = comment_state(c, s["version"])
                    if st in n:
                        n[st] += 1
                nodes[node_path(path, s)] = {**n, "reviewed": s["reviewed"], "fresh": s["fresh"]}
    return {"nodes": nodes, "dirs": dirs}


def all_videos(renders):
    """Every version of every scene, to compare."""
    return [{"root": renders, "file": os.path.relpath(os.path.join(path, v), renders), "name": os.path.splitext(v)[0],
             "version": mtime(os.path.join(path, v))} for path in walk(renders) for v in files_in(path, VIDEO)]


def review_roots(renders, first):
    """All folders with comments, the known ones first."""
    rest = [p for p in walk(renders) if os.path.isdir(os.path.join(p, STORE))] if renders else []
    return list(dict.fromkeys([p for p in first if p] + rest))


def sheet_cells(root, stem):
    """Tiles of a contact sheet (contact_sheet.py); older sheets have none."""
    try:
        with open(os.path.join(root, stem + ".json"), encoding="utf-8") as f:
            return json.load(f)["cells"]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def scan(root):
    """All scenes of a folder, in natural order (S2 before S10)."""
    if not os.path.isdir(root):
        raise Problem(f"Folder not found: {root}")
    scenes = []
    for name in sorted(os.listdir(root), key=natural):
        path = os.path.join(root, name)
        if name.startswith(".") or name == STORE:
            continue
        if os.path.isdir(path):
            videos = files_in(path, VIDEO)
            sub = f"{name}/frames" if os.path.isdir(os.path.join(path, "frames")) else name
            frames = frame_list(root, sub)
            if not videos and not frames:
                continue
            video = max(videos, key=lambda v: mtime(os.path.join(path, v))) if videos else None
            scenes.append({"name": name, "video": f"{name}/{video}" if video else None, "frames": frames})
        elif name.lower().endswith(VIDEO):
            scenes.append({"name": os.path.splitext(name)[0], "video": name, "frames": []})
    loose = files_in(root, IMAGE)
    stems = [os.path.splitext(n)[0] for n in loose]
    if is_sequence(loose):
        scenes.append({"name": os.path.basename(root), "video": None, "frames": frame_list(root, "")})
    else:
        scenes += [{"name": s, "video": None, "frames": [{"file": n, "n": 1, "shot": None, "sec": None}], "cells": sheet_cells(root, s)}
                   for s, n in zip(stems, loose)]
    seen, result, marks = set(), [], corrections(root)
    for s in scenes:
        if s["name"] in seen:          # S03/ and S03.mp4 side by side: the folder counts, the loose video gets its full name
            s["name"] = os.path.basename(s["video"] or s["frames"][0]["file"])
        seen.add(s["name"])
        ref = s["video"] or s["frames"][0]["file"]
        s["root"] = root
        s["version"] = mtime(os.path.join(root, ref))
        data = load(root, s["name"])
        s["comments"], s["reviewed"] = data["comments"], is_reviewed(data, s["version"])
        s["fresh"] = bool(data.get("reviewed")) and not s["reviewed"]          # rendered again since the last viewing
        s["correction"] = marks.get(s["name"]) or marks.get(s["name"].split("_")[0])   # variants (S03_fog) inherit the marker
        result.append(s)
    return result


# ---------- All films ----------

PROJECT_RE = re.compile(r"^project([-_].+)?$")      # <film>/project/, <film>/project-portrait/
FILM_SKIP = {"final", "renders", "frames", "co-director", "node_modules", "__pycache__", STORE}
FILM_DEPTH = 4                                     # so many folders below the given one may lie above final/ or renders/


def find_films(folders):
    """All films below the folders, newest video first: [{name, parts: [{path, label}]}], plus every renders folder as (film name, path)."""
    found, renders = {}, []
    for base in folders:
        if not os.path.isdir(base):
            raise Problem(f"Folder not found: {base}")
        for path, dirs, _ in os.walk(base):
            film = os.path.dirname(path) if PROJECT_RE.match(os.path.basename(path)) else path
            for d in ("final", "renders"):
                if d not in dirs:
                    continue
                part = os.path.join(path, d)
                if any(part == r for _, r in renders) or any(part == p["path"] for p in found.get(os.path.basename(film), [])):
                    continue                       # the same folder given twice
                if d == "renders":
                    renders.append((os.path.basename(film), part))
                videos, newest, reviewed = set(), 0.0, False
                for sub, subs, files in os.walk(part):
                    reviewed = reviewed or STORE in subs
                    subs[:] = [x for x in subs if not x.startswith(".") and x not in ("frames", STORE)]
                    for f in files:
                        if f.lower().endswith(VIDEO) and not f.startswith("."):
                            with contextlib.suppress(OSError):
                                st = os.stat(os.path.join(sub, f))
                                videos.add((os.path.relpath(os.path.join(sub, f), part), st.st_size))
                                newest = max(newest, st.st_mtime)
                if videos:
                    found.setdefault(os.path.basename(film), []).append({"path": part, "final": d == "final", "videos": videos, "newest": newest,
                        "reviewed": reviewed, "label": os.path.relpath(part, film), "base": os.path.basename(base)})
            depth = 0 if path == base else os.path.relpath(path, base).count(os.sep) + 1
            dirs[:] = [] if depth >= FILM_DEPTH else sorted((d for d in dirs if not d.startswith(".") and d not in FILM_SKIP), key=natural)
    films = []
    for name, parts in found.items():
        parts.sort(key=lambda p: (not p["final"], -p["newest"]))      # the newest finished version is what the entry of the film shows
        keep, seen = [], set()
        for p in parts:
            if p["final"] and p["videos"] <= seen and not p["reviewed"]:       # copy of the same videos in another worktree
                continue
            if p["final"]:
                seen |= p["videos"]
            keep.append({"path": p["path"], "label": f"{p['label']} ({p['base']})"})
        films.append({"name": name, "parts": keep, "newest": max(p["newest"] for p in parts)})
    films.sort(key=lambda f: (-f["newest"], f["name"]))
    return films, renders


@functools.lru_cache(maxsize=512)
def sound_track(path, version):
    """Does the video file itself carry sound? Looks for a sound handler in the moov box (mp4, mov); other formats: assumed."""
    if not path.lower().endswith((".mp4", ".mov", ".m4v")):
        return True
    try:
        with open(path, "rb") as f:
            size, pos = os.fstat(f.fileno()).st_size, 0
            while pos + 8 <= size:
                f.seek(pos)
                head = f.read(16)
                n, skip = int.from_bytes(head[:4], "big"), 8
                if n == 1:
                    n, skip = int.from_bytes(head[8:16], "big"), 16
                n = n or size - pos
                if n < skip:
                    return False
                if head[4:8] == b"moov":
                    f.seek(pos + skip)
                    return bool(re.search(rb"hdlr.{8}soun", f.read(min(n - skip, 1 << 26)), re.S))
                pos += n
    except OSError:
        pass
    return False


# ---------- Comments ----------

def store_path(root, scene):
    if not NAME_RE.match(scene or ""):
        raise Problem(f"Invalid scene name: {scene!r}")
    return os.path.join(root, STORE, f"{scene}.json")


def load(root, scene):
    path = store_path(root, scene)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {"scene": scene, "next": 1, "comments": []}
    except ValueError as e:
        raise Problem(f"Comment file is not valid JSON: {path} ({e})")
    return data


def lock_file(f):
    """Waits until nobody else has the file; closing it gives it free."""
    if not msvcrt:
        fcntl.flock(f, fcntl.LOCK_EX)
        return
    while True:
        with contextlib.suppress(OSError):           # LK_LOCK gives up after 10 s
            f.seek(0)
            return msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)


@contextlib.contextmanager
def edit(root, scene):
    """Read, change, write under a lock: browser and ./film comments may work at the same time."""
    path = store_path(root, scene)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(os.path.join(root, STORE, ".lock"), "w") as lock:
        lock_file(lock)
        data = load(root, scene)
        yield data
        fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=os.path.dirname(path))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.write("\n")
            os.replace(tmp, path)
        except BaseException:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)
            raise


def is_reviewed(data, version):
    """Reviewed only counts for the version that was seen; after a new render the scene is open again."""
    return bool(data.get("reviewed")) and data["reviewed"]["version"] == version


def set_reviewed(root, scene, version):
    with edit(root, scene) as data:
        data["reviewed"] = {"version": version, "at": now()} if version else None
    return {"reviewed": bool(version)}


def find(data, cid):
    for c in data["comments"]:
        if c["id"] == cid:
            return c
    raise Problem(f"Comment not found: {cid}")


def grab(video, sec, target):
    """Save the commented frame of a video without single frames (needs ffmpeg; without it the comment just has no picture)."""
    tool = shutil.which("ffmpeg")
    if not tool:
        return False
    with contextlib.suppress(OSError, subprocess.SubprocessError):
        subprocess.run([tool, "-v", "error", "-y", "-ss", f"{max(0.0, sec - 0.02):.3f}", "-i", video, "-frames:v", "1", "-q:v", "3", target],
                       timeout=20, check=True, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.isfile(target)


def add(root, scene, body, others=()):
    text = str(body.get("text", "")).strip()
    if not text:
        raise Problem("The comment is empty.")
    try:
        x, y, frame, sec = (float(body[k]) for k in ("x", "y", "frame", "time_s"))
    except (KeyError, TypeError, ValueError):
        raise Problem("Position or frame missing.")
    if not (0 <= x <= 100 and 0 <= y <= 100 and frame >= 1):
        raise Problem("Position outside the picture.")
    image, shot, shot_sec = body.get("image"), None, None
    if image:
        src = inside(root, image, IMAGE)
        m = FRAME_RE.match(os.path.splitext(os.path.basename(src))[0])
        if m:
            shot, shot_sec = m["shot"], float(m["sec"])
    clip = inside(root, body["video"], VIDEO) if body.get("video") and not image else None
    version = body.get("version")
    span = None
    if body.get("span"):                       # time span (sound): from/to as frame and second within the scene
        try:
            f0, f1, s0, s1 = (float(body["span"][k]) for k in ("from_frame", "to_frame", "from_s", "to_s"))
        except (KeyError, TypeError, ValueError):
            raise Problem("Time span incomplete.")
        if not (1 <= f0 <= f1 and 0 <= s0 <= s1):
            raise Problem("Time span invalid.")
        span = {"from_frame": int(f0), "to_frame": int(f1), "from_s": round(s0, 3), "to_s": round(s1, 3)}
    taken = max([load(o, scene)["next"] for o in others], default=1)      # same scene in several folders: IDs stay unique
    with edit(root, scene) as data:
        data["next"] = max(data["next"], taken)
        cid = f"{scene}-K{data['next']:02d}"
        data["next"] += 1
        c = {"id": cid, "status": "open", "text": text, "shot": shot, "shot_time_s": shot_sec, "frame": int(frame), "time_s": round(sec, 3),
             "x": round(x, 1), "y": round(y, 1), "image": image, "snapshot": None, "version": version, "created": now(), "answer": ""}
        if span:
            c["span"] = span
        if image:
            rel = f"frames/{cid}{os.path.splitext(src)[1].lower()}"
            os.makedirs(os.path.join(root, STORE, "frames"), exist_ok=True)
            shutil.copyfile(src, os.path.join(root, STORE, rel))
            c["snapshot"] = f"{STORE}/{rel}"
        elif clip:
            rel = f"frames/{cid}.jpg"
            os.makedirs(os.path.join(root, STORE, "frames"), exist_ok=True)
            if grab(clip, sec, os.path.join(root, STORE, rel)):
                c["snapshot"] = f"{STORE}/{rel}"
        data["comments"].append(c)
    return c


def update(root, scene, cid, **fields):
    with edit(root, scene) as data:
        c = find(data, cid)
        if "text" in fields:
            fields["text"] = str(fields["text"]).strip()
            if not fields["text"]:
                raise Problem("The comment is empty.")
        status = fields.get("status")
        if status not in (None, "open", "implemented", "blocked", "done"):
            raise Problem("Status must be open, implemented, blocked or done.")
        if status == "implemented":                # only a render after this moment shows the fix
            fields["implemented_at"] = time.time()
        if status == "open" and c["status"] in ("implemented", "done") and c.get("implemented_at"):   # not after blocked: there was no attempt
            fields["misses"] = c.get("misses", 0) + 1
        c.update(fields, changed=now())
    return c


def delete(root, scene, cid):
    with edit(root, scene) as data:
        c = find(data, cid)
        data["comments"].remove(c)
        if c.get("snapshot"):
            with contextlib.suppress(OSError, Problem):
                os.unlink(inside(root, c["snapshot"], IMAGE))


def inside(root, rel, exts):
    """Path below the folder, media only; symlinks and .. must not lead outside."""
    base = os.path.realpath(root)
    path = os.path.realpath(os.path.join(base, str(rel)))
    if os.path.commonpath([base, path]) != base or not path.lower().endswith(exts) or not os.path.isfile(path):
        raise Problem(f"File not found: {rel}")
    return path


# ---------- "Being fixed" markers ----------

def correction_path(root, scene):
    return os.path.join(os.path.dirname(store_path(root, scene)), CORR, f"{scene}.json")


def corrections(root):
    """All markers of a folder: scene → marker with age (age_s), since the last renewal (idle_s) and stale (stale)."""
    out, t = {}, time.time()
    folder = os.path.join(root, STORE, CORR)
    for file in files_in(folder, (".json",)):
        try:
            with open(os.path.join(folder, file), encoding="utf-8") as f:
                m = json.load(f)
            since, updated = float(m["since_ts"]), float(m.get("updated_ts", m["since_ts"]))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        out[file[:-5]] = {**m, "age_s": round(t - since), "idle_s": round(t - updated), "stale": t - updated > STALE_H * 3600}
    return out


def correction_start(root, scene, text):
    """Set a marker or renew the message; "since" stays from the first time."""
    text = str(text).strip()
    if not text:
        raise Problem("Please give a message saying what is happening.")
    path = correction_path(root, scene)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = corrections(root).get(scene)
    t, stamp = time.time(), now()
    m = {"scene": scene, "text": text, "since": old["since"] if old and not old["stale"] else stamp,
         "since_ts": old["since_ts"] if old and not old["stale"] else t, "updated": stamp, "updated_ts": t}
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=os.path.dirname(path))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)
    return m, old


def correction_end(root, scene):
    try:
        os.unlink(correction_path(root, scene))
        return True
    except FileNotFoundError:
        return False


def ago(s):
    return f"{s // 3600} h {s % 3600 // 60} min" if s >= 3600 else f"{s // 60} min"


# ---------- Render queue (status bar) ----------

APPEND_RE = re.compile(r"Video append frame (\d+)")
JOB_RE = re.compile(r"^\d+_\d+_(.+)$")


def read_text(path, tail=0):
    try:
        with open(path, "rb") as f:
            if tail:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - tail))
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def scene_frames(shots, scene, fps):
    """Total number of frames of a scene from the shot list (sum of dur_s times fps); 0 = unknown."""
    import csv
    try:
        with open(shots, newline="", encoding="utf-8") as f:
            total = sum(float(r["dur_s"]) for r in csv.DictReader(f) if r.get("scene") == scene)
    except (OSError, KeyError, ValueError):
        return 0
    return round(total * fps)


def job_label(name):
    m = JOB_RE.match(name)
    return (m.group(1) if m else name).replace("_", " ")


def direct_runs(renders, skip):
    """Blender runs that were not started by the queue: renders/.running/<pid> holds "<name> <start> <last progress>"."""
    out, t = [], time.time()
    folder = os.path.join(renders, ".running") if renders else ""
    for pid in os.listdir(folder) if folder and os.path.isdir(folder) else []:
        parts = read_text(os.path.join(folder, pid)).split()
        try:
            if msvcrt:      # on Windows os.kill(pid, 0) would send Ctrl+C; run_blender.py renews the file every 10 s
                alive = pid.isdigit() and t - mtime(os.path.join(folder, pid)) <= 60
            else:
                alive = pid.isdigit() and os.kill(int(pid), 0) is None
        except PermissionError:
            alive = True
        except (OSError, ValueError):
            alive = False
        if len(parts) < 3 or not alive or parts[0] in skip:      # skip: the Blender run of a job of the queue, listed there
            continue
        with contextlib.suppress(ValueError):
            out.append({"name": parts[0].replace("_", " "), "elapsed_s": round(t - float(parts[1])), "quiet_s": round(t - float(parts[2]))})
    return out


def job_log(jobs, name, lines=40):
    """Last lines of the log of a queue job (running jobs write their log into done/ from the start)."""
    if not re.match(r"^[\w.\-]+$", name or ""):
        raise Problem("Invalid job name.")
    text = read_text(os.path.join(jobs, "done", name + ".log"), 16384)
    return "\n".join(text.replace("\r", "\n").splitlines()[-lines:])


def queue_status(jobs, shots, fps, renders="", detail=False):
    """State of the queue from jobs/ (read only): running job with percent, waiting ones, last finished ones; with `detail` also the log."""
    t = time.time()
    done_dir, run_dir, pend_dir = (os.path.join(jobs, d) for d in ("done", "running", "pending"))
    alive_ts, alive_job, alive_start = 0.0, "-", 0.0
    parts = read_text(os.path.join(jobs, ".alive")).split()
    if len(parts) >= 3:
        with contextlib.suppress(ValueError):
            alive_ts, alive_job, alive_start = float(parts[0]), parts[1], float(parts[2])
    running = files_in(run_dir, (".sh",))
    pending = []
    for f in sorted(files_in(pend_dir, (".sh",))):
        pending.append({"name": job_label(f[:-3]), "waiting_s": round(max(0, t - mtime(os.path.join(pend_dir, f))))})
    out = {"alive": bool(running) or (alive_ts > 0 and t - alive_ts < 30), "idle_s": round(t - alive_ts) if alive_ts else None,
           "running": None, "pending": pending, "done": [], "direct": []}
    finished = []
    for f in files_in(done_dir, (".status",)):
        parts = read_text(os.path.join(done_dir, f)).split()
        if len(parts) >= 2:
            with contextlib.suppress(OSError, ValueError):
                finished.append((os.path.getmtime(os.path.join(done_dir, f)), f[:-7], int(parts[0]), float(parts[1])))
    finished.sort(reverse=True)
    out["done"] = [{"id": n, "name": job_label(n), "code": c, "secs": round(s), "ago_s": round(t - m)} for m, n, c, s in finished[:15 if detail else 6]]
    skip = set()
    if running:
        name = sorted(running)[0][:-3]
        skip.add(JOB_RE.match(name).group(1) if JOB_RE.match(name) else name)
        start = alive_start if alive_job == name and alive_start else os.path.getmtime(os.path.join(run_dir, name + ".sh"))
        elapsed = max(0, t - start)
        label = job_label(name)
        log = read_text(os.path.join(done_dir, name + ".log"), 8192)
        frames = [int(x) for x in APPEND_RE.findall(log)]
        scene = re.match(r"preview_(S\d+)", JOB_RE.match(name).group(1) if JOB_RE.match(name) else name)
        total = scene_frames(shots, scene.group(1), fps) if scene and shots else 0
        pct, eta, note = None, None, ""
        if frames and total:
            pct = min(99.0, 100.0 * frames[-1] / total)
            if frames[-1] >= total:
                note = "Blender finished, frames are being cut"
            elif frames[-1] >= 3:
                eta = elapsed * (total - frames[-1]) / frames[-1]
        elif frames:
            note = f"frame {frames[-1]}"
        else:
            same = [s for _, n, c, s in finished if c == 0 and job_label(n) == label]
            if same:
                typical = sorted(same)[len(same) // 2]
                pct, eta = min(95.0, 100.0 * elapsed / typical), max(0.0, typical - elapsed)
                note = "estimate from earlier runs"
            else:
                note = "progress unknown"
        out["running"] = {"id": name, "name": label, "elapsed_s": round(elapsed), "percent": None if pct is None else round(pct, 1),
                          "frame": frames[-1] if frames else None, "total": total or None,
                          "eta_s": None if eta is None else round(eta), "note": note}
        if detail:
            out["running"]["log"] = job_log(jobs, name, 12)
    out["direct"] = direct_runs(renders, skip)
    return out


def all_queues(renders, fps, detail=False):
    """Jobs of all films in one list, each named after its film; `renders` as from find_films."""
    out = {"alive": False, "idle_s": None, "running": None, "pending": [], "done": [], "direct": [], "films": True}
    for film, folder in renders:
        project = os.path.dirname(folder)
        q = queue_status(os.path.join(project, "jobs"), os.path.join(project, "docs", "story", "shots.csv"), fps, folder, detail)
        for row in [q["running"]] * bool(q["running"]) + q["pending"] + q["done"] + q["direct"]:
            row["name"] = f"{film}: {row['name']}"
        out["alive"] = out["alive"] or q["alive"]
        if q["running"] and out["running"]:
            out["direct"].append({"name": q["running"]["name"], "elapsed_s": q["running"]["elapsed_s"], "quiet_s": 0})
        out["running"] = out["running"] or q["running"]
        for k in ("pending", "done", "direct"):
            out[k] += q[k]
    out["done"] = sorted(out["done"], key=lambda d: d["ago_s"])[:15 if detail else 6]
    return out


# ---------- Sound ----------

def sound_for(sound_dir, video):
    """Sound track for the video: same name in the sound folder (S01.mp4 ↔ S01.wav)."""
    if not sound_dir or not video:
        return None
    stem = os.path.splitext(os.path.basename(video))[0]
    for ext in AUDIO:
        path = os.path.join(sound_dir, stem + ext)
        if os.path.isfile(path):
            return {"root": sound_dir, "file": stem + ext, "version": mtime(path)}
    return None


def read_csv(path):
    import csv
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(line for line in f if not line.startswith("#")))
    except OSError:
        return []


def sound_rows(sound_dir, scene, span):
    """Lines of the rough mix that fall into the time span (some leeway: one usually pauses shortly after the sound)."""
    out = []
    for r in read_csv(os.path.join(sound_dir, scene + ".csv")) if sound_dir else []:
        with contextlib.suppress(KeyError, ValueError):
            if float(r["start_s"]) <= span["to_s"] + 0.1 and float(r["end_s"]) >= span["from_s"] - 0.5:
                out.append(r)
    return out


def sounds(catalog, sound_list, sound_dir, project):
    """Sounds of the catalog that have a file, plus where they occur and their comments."""
    uses = {}
    for r in read_csv(sound_list) if sound_list else []:
        uses.setdefault(r.get("sound", ""), []).append(r.get("shot", ""))
    out = []
    for r in read_csv(catalog):
        path = os.path.join(project, r.get("file") or "")
        if not r.get("file") or not os.path.isfile(path):
            continue
        name = r["sound"]
        out.append({"name": name, "layer": r.get("layer", ""), "text": r.get("description", ""), "source": r.get("source", ""),
                    "license": r.get("license", ""), "file": r["file"], "version": mtime(path),
                    "uses": list(dict.fromkeys(uses.get(name, []))), "comments": load(sound_dir, name)["comments"] if sound_dir else []})
    return out


# ---------- Server ----------

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    default_root, sheet_root, renders, fps = "", "", "", 24.0
    jobs, shots = "", ""
    sound_dir, catalog, sound_list, project = "", "", "", ""
    film_folders, found = (), (0.0, None)         # ./film review-all: the given folders; last result of find_films with its time

    def log_message(self, *args):
        pass

    def allowed(self):
        """Only the own page may access, not a foreign web page in the same browser."""
        host = self.headers.get("Host", "")
        port = self.server.server_address[1]
        if host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            return False
        return self.headers.get("Origin", f"http://{host}") == f"http://{host}"

    def send(self, body, ctype="application/json; charset=utf-8", code=200):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def guarded(self, action):
        if not self.allowed():
            self.close_connection = True
            return self.send({"error": "Access only through the review page itself."}, code=403)
        try:
            action()
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except Problem as e:
            self.send({"error": str(e)}, code=400)
        except OSError as e:
            self.send({"error": f"File error: {e}"}, code=500)

    def do_GET(self):
        self.guarded(self.get)

    def do_POST(self):
        self.guarded(self.post)

    def films(self):
        """(films, renders folders) in the mode for all films; looked up again at most every 10 s."""
        if time.time() - Handler.found[0] > 10:
            Handler.found = (time.time(), find_films(self.film_folders))
        return Handler.found[1]

    def tree_dirs(self):
        if self.film_folders:
            return [p["path"] for f in self.films()[0] for p in f["parts"]]
        return tree_tops(self.renders, self.default_root, self.sheet_root)

    def tops(self):
        """Tops of the tree for the page; the renders folder carries the name of the film."""
        if self.film_folders:
            return [{"path": f["parts"][0]["path"], "label": f["name"], "more": [p["path"] for p in f["parts"][1:]]} for f in self.films()[0]]
        film = os.path.basename(self.project).replace("_", " ").replace("-", " ")
        return [{"path": t, "label": film if t == self.renders else os.path.basename(t)} for t in self.tree_dirs()]

    def root(self, value):
        return os.path.abspath(os.path.expanduser(value or self.default_root))

    def get(self):
        url = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            with open(PAGE, "rb") as f:
                return self.send(f.read(), "text/html; charset=utf-8")
        if url.path == "/sounds":
            with open(SOUNDS_PAGE, "rb") as f:
                return self.send(f.read(), "text/html; charset=utf-8")
        if url.path == "/api/sounds":
            if not self.catalog:
                raise Problem("No sound catalog given (--catalog).")
            return self.send({"sound_dir": self.sound_dir, "project": self.project, "sounds": sounds(self.catalog, self.sound_list, self.sound_dir, self.project)})
        if url.path == "/api/scan":
            root = self.root(q.get("root"))
            sheets = scan(self.sheet_root) if root == self.default_root and os.path.isdir(self.sheet_root) else []
            sheets.sort(key=lambda s: -s["version"])       # newest sheets first
            scenes = scan(root)
            for s in scenes:
                s["audio"] = sound_for(self.sound_dir, s["video"])
                s["sound"] = bool(s["video"]) and sound_track(os.path.join(root, s["video"]), s["version"])
            return self.send({"root": root, "default": self.default_root, "fps": self.fps, "scenes": scenes, "sheets": sheets,
                              "has_sounds": bool(self.catalog), "film": os.path.basename(self.project), "tops": self.tops(),
                              "films": bool(self.film_folders),
                              "videos": all_videos(root) if self.film_folders else all_videos(self.renders) if self.renders else []})
        if url.path == "/api/queue" and self.film_folders:
            return self.send({**all_queues(self.films()[1], self.fps, bool(q.get("detail"))), "corrections": {}})
        if url.path == "/api/joblog" and self.film_folders:
            logs = (job_log(os.path.join(os.path.dirname(r), "jobs"), q.get("name", "")) for _, r in self.films()[1])
            return self.send({"log": next((text for text in logs if text), "")})
        if url.path == "/api/queue":
            q = queue_status(self.jobs, self.shots, self.fps, self.renders, bool(q.get("detail"))) if self.jobs else {"alive": False, "disabled": True}
            return self.send({**q, "corrections": corrections(self.default_root)})   # markers live, without "Reload"
        if url.path == "/api/joblog":
            return self.send({"log": job_log(self.jobs, q.get("name", "")) if self.jobs else ""})
        if url.path == "/api/ls":
            out = list_dir(self.tree_dirs(), os.path.abspath(os.path.expanduser(q.get("path", ""))))
            for f in self.films()[0] if self.film_folders else []:       # the other folders of the film hang below its entry
                if f["parts"][0]["path"] == out["path"]:
                    out["entries"] += [{"name": p["label"], "path": p["path"], "kind": "dir", "mtime": mtime(p["path"]), "open": None} for p in f["parts"][1:]]
            return self.send(out)
        if url.path == "/api/summary":
            return self.send(review_summary(self.tree_dirs()))
        if url.path == "/media":
            return self.media(inside(self.root(q.get("root")), q.get("file", ""), VIDEO + IMAGE + AUDIO))
        self.send({"error": "Unknown address"}, code=404)

    def media(self, path):
        with open(path, "rb") as f:            # kept open: a render that replaces the folder does not disturb the transfer
            size = os.fstat(f.fileno()).st_size
            start, end, code = 0, size - 1, 200
            m = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
            if m and (m[1] or m[2]):
                if m[1]:
                    start, end = int(m[1]), min(int(m[2] or end), end)
                else:
                    start = max(0, size - int(m[2]))
                code = 206
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    return self.end_headers()
            self.send_response(code)
            self.send_header("Content-Type", mimetypes.guess_type(path)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "private, max-age=3600")     # the address contains the time stamp of the render
            if code == 206:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 18, left))
                if not chunk:
                    self.close_connection = True
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def post(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            root, scene = self.root(body["root"]), body["scene"]
        except (ValueError, KeyError, TypeError):
            raise Problem("Invalid request.")
        if not os.path.isdir(root):
            raise Problem(f"Folder not found: {root}")
        path = urlsplit(self.path).path
        if path == "/api/add":
            others = film_roots(self.films()[0]) if self.film_folders else review_roots(self.renders, [self.default_root, self.sheet_root])
            return self.send(add(root, scene, body, others))
        if path == "/api/update":
            return self.send(update(root, scene, body.get("id"), **{k: body[k] for k in ("text", "status") if k in body}))
        if path == "/api/reviewed":
            return self.send(set_reviewed(root, scene, body.get("version")))
        if path == "/api/delete":
            delete(root, scene, body.get("id"))
            return self.send({"ok": True})
        if path == "/api/correction-end":         # remove a stale marker from the page
            return self.send({"removed": correction_end(root, scene)})
        self.send({"error": "Unknown address"}, code=404)


def serve(a):
    if a.cmd == "serve-all":
        Handler.film_folders = tuple(dict.fromkeys(os.path.abspath(os.path.expanduser(f)) for f in a.folders))
        films = find_films(Handler.film_folders)[0]
        if not films:
            raise Problem("No film with a video found below: " + ", ".join(Handler.film_folders))
        Handler.default_root, Handler.fps = films[0]["parts"][0]["path"], a.fps
        return listen(a, f"Films: {len(films)}")
    Handler.default_root, Handler.fps = os.path.abspath(os.path.expanduser(a.folder)), a.fps
    Handler.sheet_root = os.path.abspath(os.path.expanduser(a.sheets)) if a.sheets else ""
    Handler.renders = os.path.abspath(os.path.expanduser(a.renders)) if a.renders else ""
    Handler.jobs = os.path.abspath(os.path.expanduser(a.jobs)) if a.jobs else ""
    Handler.shots = os.path.abspath(os.path.expanduser(a.shots)) if a.shots else ""
    Handler.sound_dir = os.path.abspath(os.path.expanduser(a.sound_dir)) if a.sound_dir else ""
    Handler.catalog = os.path.abspath(os.path.expanduser(a.catalog)) if a.catalog else ""
    Handler.sound_list = os.path.abspath(os.path.expanduser(a.sound_list)) if a.sound_list else ""
    Handler.project = os.getcwd()            # files in the catalog are relative to the film folder
    if Handler.sound_dir:
        os.makedirs(Handler.sound_dir, exist_ok=True)
    listen(a, f"Folder: {Handler.default_root}")


def listen(a, what):
    server = None
    for port in range(a.port, a.port + 20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if not server:
        sys.exit(f"No free port from {a.port}")
    server.daemon_threads = True
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Review: {url}\n{what}\nStop with Ctrl+C", flush=True)
    if not a.no_open:
        threading.Timer(0.3, webbrowser.open, [url + "?start"]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nReview stopped.")


# ---------- Terminal (for the assistant) ----------

def film_roots(films):
    """Every folder with comments of these films."""
    return [r for f in films for p in f["parts"] for r in review_roots(p["path"], [])]


def folders(a):
    if a.cmd == "list-all":
        films = find_films([os.path.abspath(os.path.expanduser(f)) for f in a.folders])[0]
        if a.film and a.film not in [f["name"] for f in films]:
            raise Problem(f"Film not found: {a.film} (there are: {', '.join(f['name'] for f in films)})")
        return film_roots([f for f in films if a.film in ("", f["name"])])
    full = [os.path.abspath(os.path.expanduser(f)) if f else "" for f in (a.renders, a.folder, a.sheets, a.sound_dir)]
    return review_roots(full[0], full[1:])


LABEL = {"open": "open", "implemented": "implemented", "blocked": "waiting for your decision", "done": "done"}


def show(a):
    """Without a scene: everything. With scene S03 also variants (S03_fog) and sheets of this scene (sheet_S03)."""
    wanted = [re.compile(rf"(^|_){re.escape(s)}(_|$)") for s in a.scenes]
    out, hidden, waiting, elsewhere = [], 0, 0, 0
    sound_dir = os.path.abspath(os.path.expanduser(a.sound_dir)) if a.sound_dir else ""
    for root in folders(a):
        for file in files_in(os.path.join(root, STORE), (".json",)):
            match = not wanted or any(w.search(file[:-5]) for w in wanted)
            for c in load(root, file[:-5])["comments"]:
                is_open = c["status"] == "open"
                if not match:
                    elsewhere += is_open
                elif is_open or c["status"] == "blocked" or a.all:
                    out.append({**c, "root": root, "snapshot": c.get("snapshot") and os.path.relpath(os.path.join(root, c["snapshot"])),
                                "is_sound": bool(sound_dir) and root == sound_dir})
                elif c["status"] == "implemented":
                    waiting += 1
                else:
                    hidden += 1
    if a.json:
        return print(json.dumps(out, ensure_ascii=False, indent=2))
    for name, m in ({} if a.cmd == "list-all" else corrections(os.path.abspath(os.path.expanduser(a.folder)))).items():   # is a session already working on it?
        if not wanted or any(w.search(name) for w in wanted):
            state = f"STALE? not renewed for {ago(m['idle_s'])}" if m["stale"] else f"for {ago(m['age_s'])}"
            print(f"{name} is being fixed ({state}): {m['text']}")
    last = None
    for c in sorted(out, key=lambda c: (c["root"] if a.cmd == "list-all" else "", natural(c["id"].rsplit("-K", 1)[0]), c["frame"])):
        if a.cmd == "list-all" and c["root"] != last:
            last = c["root"]
            print(f"\n== {last}")
        where = f"{c['shot']} +{c['shot_time_s']:.2f}s" if c["shot"] else f"{c['time_s']:.2f}s"
        scene = c["id"].rsplit("-K", 1)[0]
        if c.get("is_sound"):
            print(f"{c['id']}  [{LABEL[c['status']]}]  sound {scene} (sounds page)")
        else:
            print(f"{c['id']}  [{LABEL[c['status']]}]  {where}  frame {c['frame']}  x {c['x']:g} % y {c['y']:g} %")
        print("    " + c["text"].replace("\n", "\n    "))
        if c.get("span"):
            sp = c["span"]
            rows = sound_rows(sound_dir, scene, sp)
            print(f"    time span {sp['from_s']:.2f}–{sp['to_s']:.2f} s (frame {sp['from_frame']}–{sp['to_frame']})"
                  + (": " + ", ".join(f"{r['line']} {r['sound']} ({r['shot']}, {float(r['start_s']):.2f}–{float(r['end_s']):.2f} s)" for r in rows) if rows else ""))
        if c.get("answer"):
            print(f"    → {c['answer']}")
        if c["status"] == "open" and c.get("misses"):
            print(f"    CAUTION: implemented {c['misses']}× and reopened" + (" → STOP, report a different model (REVIEW.md)" if c["misses"] > 1 else ""))
        if c["snapshot"]:
            print(f"    Image: {c['snapshot']}")
    blocked = sum(c["status"] == "blocked" for c in out)
    print(f"{len(out)} comment{'' if len(out) == 1 else 's'}" + (f", {blocked} of them waiting for the director's decision (do not work on them)" if blocked else "") + (f", {waiting} implemented hidden (--all)" if waiting else "") + (f", {hidden} done hidden (--all)" if hidden else "")
          + (f", {elsewhere} open in other scenes or sheets" if elsewhere else ""))


def mark(a):
    scene = a.id.rsplit("-K", 1)[0]
    roots = [r for r in folders(a) if any(c["id"] == a.id for c in load(r, scene)["comments"])]
    if not roots:
        raise Problem(f"Comment not found: {a.id}")
    if a.cmd == "list-all" and len(roots) > 1:
        raise Problem(f"{a.id} exists in several folders, name the film with --film:\n  " + "\n  ".join(roots))
    root, cmd = roots[0], a.mark if a.cmd == "list-all" else a.cmd
    status = "open" if cmd == "reopen" else cmd
    if status == "blocked" and not a.answer.strip():
        raise Problem("--waiting needs --answer with the question and a recommendation.")
    update(root, scene, a.id, status=status, **({"answer": a.answer} if getattr(a, "answer", "") else {}))
    print(f"{a.id}: {LABEL[status]}")


def list_all(a):
    a.scenes, a.sound_dir = [], ""
    a.mark, a.id = next(((k, getattr(a, k)) for k in ("implemented", "blocked", "done", "reopen") if getattr(a, k)), ("", ""))
    (mark if a.id else show)(a)


def correction_cmd(a):
    root = os.path.abspath(os.path.expanduser(a.folder))       # markers only live in the scene folder
    if a.cmd == "corrections":
        marks = corrections(root)
        for name, m in marks.items():
            state = f"STALE? not renewed for {ago(m['idle_s'])}" if m["stale"] else f"for {ago(m['age_s'])}, renewed {ago(m['idle_s'])} ago"
            print(f"{name}  being fixed ({state}): {m['text']}")
        return print(f"Being fixed: {len(marks)}" if marks else "No scene is being fixed.")
    if not re.match(r"^[A-Za-z]+\d+[A-Za-z0-9]*$", a.scene):
        raise Problem(f"Give a scene like S13, not {a.scene!r}")
    if a.cmd == "correction-start":
        m, old = correction_start(root, a.scene, " ".join(a.text))
        if old and old["stale"]:
            print(f"Note: the old marker was stale ({ago(old['idle_s'])}) and has been replaced.")
        print(f"{a.scene}: being fixed{' (message renewed)' if old and not old['stale'] else ''} – {m['text']}")
    else:
        print(f"{a.scene}: marker removed" if correction_end(root, a.scene) else f"{a.scene}: no marker set")


def main():
    ap = argparse.ArgumentParser(description="Review tool")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("serve")
    p.add_argument("folder")
    p.add_argument("--fps", type=float, default=24.0)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-open", action="store_true")
    p.add_argument("--jobs", default="", help="jobs/ folder of the render queue (status bar)")
    p.add_argument("--shots", default="", help="shots.csv for the frame count per scene (percent display)")
    p.add_argument("--catalog", default="", help="sound catalog (CSV with sound, file) for the page /sounds")
    p.add_argument("--sound-list", default="", help="sound list (CSV with sound, shot): where a sound occurs")
    p = sub.add_parser("list")
    p.add_argument("folder")
    p.add_argument("scenes", nargs="*")
    p.add_argument("--all", action="store_true")
    p.add_argument("--json", action="store_true")
    for name in ("implemented", "blocked", "done", "reopen"):
        p = sub.add_parser(name)
        p.add_argument("folder")
        p.add_argument("id")
        p.add_argument("--answer", default="")
    p = sub.add_parser("correction-start")
    p.add_argument("folder")
    p.add_argument("scene")
    p.add_argument("text", nargs="+")
    p = sub.add_parser("correction-end")
    p.add_argument("folder")
    p.add_argument("scene")
    p = sub.add_parser("corrections")
    p.add_argument("folder")
    for p in sub.choices.values():
        p.add_argument("--sheets", default="", help="folder of the contact sheets")
        p.add_argument("--renders", default="", help="parent folder of all renders")
        p.add_argument("--sound-dir", default="", help="folder of the sound tracks (sound_mix.py); comments on sounds live there")
    p = sub.add_parser("serve-all")
    p.add_argument("folders", nargs="+")
    p.add_argument("--fps", type=float, default=24.0)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-open", action="store_true")
    p = sub.add_parser("list-all")
    p.add_argument("folders", nargs="+")
    p.add_argument("--film", default="", help="only this film (name of its folder)")
    p.add_argument("--all", action="store_true")
    p.add_argument("--json", action="store_true")
    for name, option in (("implemented", "--implemented"), ("blocked", "--waiting"), ("done", "--done"), ("reopen", "--open")):
        p.add_argument(option, dest=name, default="", metavar="ID")
    p.add_argument("--answer", default="")
    a, rest = ap.parse_known_args()
    if a.cmd == "list":                          # scenes may also come after the options
        a.scenes += [r for r in rest if not r.startswith("-")]
        rest = [r for r in rest if r.startswith("-")]
    if rest:
        ap.error("unknown: " + " ".join(rest))
    try:
        {"serve": serve, "serve-all": serve, "list-all": list_all, "list": show, "implemented": mark, "blocked": mark, "done": mark, "reopen": mark,
         "correction-start": correction_cmd, "correction-end": correction_cmd, "corrections": correction_cmd}[a.cmd](a)
    except Problem as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
