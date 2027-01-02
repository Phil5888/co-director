#!/usr/bin/env python3
"""Frees disk space after the director has approved a film, and keeps working copies in one place (docs/RENDERS.md "Tidying up").

Call (./film does it):
  cleanup.py film ROOT [--previews] [--blends] [--delete CODE]       ./film clean-up: what can go in this film
  cleanup.py all FOLDER…                                             ./film disk-all: sizes of all films below the folders, read only
  cleanup.py copies ROOT [--add NAME | --remove NAME [--delete CODE]]   ./film working-copies
  cleanup.py reminder ROOT                                           one line in ./film status, at most once a week

Nothing is deleted without --delete CODE. The code stands for exactly the list that was shown; if a file has changed since, the list
has to be shown again. Never offered: files in git, finished videos, sound, references, human_input/, comments (_review/), anything unknown.
Deleted files do not go to the recycle bin.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time

DEFAULTS = {"FINAL_DIR": "renders/final", "PREVIEW_DIR": "renders/final_preview", "SCENE_FRAMES_DIR": "renders/scenes", "SHEET_DIR": "renders/sheets"}
PICTURES, VIDEOS = (".png", ".jpg", ".jpeg", ".webp", ".exr"), (".mp4", ".mov", ".mkv", ".webm")
NEVER = {".git", "_review", "human_input", "references"}       # never looked into when collecting what may go
NO_FILM = {"template", "co-director", "node_modules", ".venv"}
REBUILT = {"__pycache__", "node_modules", ".venv", "cache", "jobs", ".running"}
FRAME = re.compile(r"\d{3,}\.png")
WEEK, MARK = 7 * 86400, "renders/.disk_checked"


def size(paths):
    return sum(os.path.getsize(p) for p in paths)


def text(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


def git(folder, *args, check=True):
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}
    r = subprocess.run(["git", "-c", "core.quotepath=off", "-C", folder, *args], capture_output=True, env=env, check=False)
    if check and r.returncode:
        sys.exit(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "surrogateescape") if not r.returncode else ""


def files(top, skip=frozenset()):
    """All real files below top; links are neither followed nor listed."""
    for folder, dirs, names in os.walk(top):
        dirs[:] = [d for d in dirs if d not in skip and not os.path.islink(os.path.join(folder, d))]
        for n in names:
            p = os.path.join(folder, n)
            if not os.path.islink(p) and os.path.isfile(p):
                yield p


def config(film):
    """Folders from film.conf; only real subfolders of renders/ count, so a wrong line can never point elsewhere."""
    conf = dict(DEFAULTS)
    with open(os.path.join(film, "film.conf"), encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r'\s*(\w+)="([^"]*)"', line)
            if m and m[1] in conf:
                conf[m[1]] = m[2]
    return {k: os.path.normpath(v) for k, v in conf.items() if os.path.normpath(v).startswith("renders" + os.sep)}


def busy(film):
    """Is something rendering here, or could the queue start any moment?"""
    now = time.time()
    for name, limit in (("renders/.running", 900), ("jobs/.alive", 300)):
        p = os.path.join(film, *name.split("/"))
        for f in files(p) if os.path.isdir(p) else [p] if os.path.isfile(p) else []:
            if now - os.path.getmtime(f) < limit:
                return True
    return any(n.endswith(".sh") for d in ("running", "pending") if os.path.isdir(os.path.join(film, "jobs", d))
               for n in os.listdir(os.path.join(film, "jobs", d)))


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) == 24 else None


def video_info(path):
    """((width, height), number of pictures) counted in the file itself; None if it cannot be read completely."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=width,height,nb_read_packets",
                            "-of", "csv=p=0", path], capture_output=True, text=True, check=False)
    except OSError:
        return None
    m = re.match(r"(\d+),(\d+),(\d+)", r.stdout.strip())
    return ((int(m[1]), int(m[2])), int(m[3])) if m and r.returncode == 0 and not r.stderr.strip() else None


def finished(film, conf):
    """Videos that may be the finished film: below renders/ (not previews, scenes, sheets) and in final/ beside a project folder."""
    small = tuple(os.path.join(film, conf[k]) + os.sep for k in ("PREVIEW_DIR", "SCENE_FRAMES_DIR", "SHEET_DIR") if k in conf)
    tops = [os.path.join(film, "renders")]
    if os.path.basename(film).startswith("project"):
        tops.append(os.path.join(os.path.dirname(film), "final"))
    return [p for t in tops for p in files(t, {"_review", ".running"}) if p.lower().endswith(VIDEOS) and not p.startswith(small)]


def frames(film, conf, notes):
    """Single frames of the final render that are safely contained in a finished video, folder by folder."""
    top = os.path.join(film, conf["FINAL_DIR"]) if "FINAL_DIR" in conf else ""
    folders = {}
    for p in files(top, NEVER) if top else ():
        if FRAME.fullmatch(os.path.basename(p)):
            folders.setdefault(os.path.dirname(p), []).append(p)
    if not folders:
        return []
    shape = {d: png_size(ps[0]) for d, ps in folders.items()}
    newest = {d: max(os.path.getmtime(p) for p in ps) for d, ps in folders.items()}
    videos = {v: info for v in finished(film, conf) if (info := video_info(v))}
    good = []
    for d, ps in sorted(folders.items()):
        same = [x for x in folders if shape[x] == shape[d]]
        whole, last = sum(len(folders[x]) for x in same), max(newest[x] for x in same)
        hit = [v for v, (shp, n) in videos.items() if shp == shape[d] and
               # S01.mp4 beside S01/ covers that folder; any other video has to cover all folders of the same picture size
               (os.path.splitext(v)[0] == d and n >= len(ps) and os.path.getmtime(v) >= newest[d] or n >= whole and os.path.getmtime(v) >= last)]
        rel = os.path.relpath(d, film)
        if shape[d] and hit:
            good += ps
            notes.append(f"{rel}: all {len(ps)} frames are in {os.path.relpath(max(hit, key=os.path.getsize), film)}")
        else:
            notes.append(f"{rel}: {len(ps)} frames ({text(size(ps))}) STAY, no complete, newer video in the same size found")
    return good


def open_comments(film):
    """Number of review comments that are not done, in renders/ and in final/ beside the project."""
    n = 0
    for top in (os.path.join(film, "renders"), os.path.join(os.path.dirname(film), "final") if os.path.basename(film).startswith("project") else ""):
        for p in files(top) if top else ():
            if os.path.basename(os.path.dirname(p)) == "_review" and p.endswith(".json"):
                try:
                    with open(p, encoding="utf-8") as f:
                        n += sum(c.get("status") != "done" for c in json.load(f).get("comments", []))
                except (OSError, ValueError, AttributeError):
                    n += 1
    return n


def plan(film, previews=False, blends=False):
    """({group: [paths]}, [notes]) of what may go in a film."""
    conf, notes = config(film), []
    inside = git(film, "rev-parse", "--show-toplevel", check=False).strip()
    tracked = {os.path.normpath(os.path.join(film, p)) for p in git(film, "ls-files", "-z").split("\0") if p} if inside else set()
    groups = {"frames": frames(film, conf, notes), "leftovers": []}
    for p in files(film, NEVER | {"co-director"}):
        rel = os.path.relpath(p, film).split(os.sep)
        if re.search(r"\.blend\d+$", p) or "__pycache__" in rel or rel[0] == "cache":
            groups["leftovers"].append(p)
        elif blends and p.endswith(".blend") and rel[0] == "assets":
            groups.setdefault("blend files", []).append(p)
    if previews:
        taken = set(groups["frames"])
        tops = {os.path.join(film, conf[k]) for k in ("PREVIEW_DIR", "SCENE_FRAMES_DIR", "SHEET_DIR") if k in conf and conf[k] != conf.get("FINAL_DIR")}
        groups["previews"] = sorted({p for t in tops for p in files(t, NEVER) if p.lower().endswith(PICTURES + VIDEOS)} - taken)
    return {g: [p for p in ps if os.path.normpath(p) not in tracked] for g, ps in groups.items()}, notes


def code(paths, *extra):
    """Short code for exactly these files in exactly this state."""
    h = hashlib.sha256("\0".join(extra).encode("utf-8", "surrogateescape"))
    for p in sorted(paths):
        st = os.stat(p)
        h.update(f"{p}\0{st.st_size}\0{st.st_mtime_ns}\n".encode("utf-8", "surrogateescape"))
    return h.hexdigest()[:8]


def confirm(given, now):
    if given != now:
        sys.exit("NOTHING deleted: the code does not belong to this list (something changed, or other options). Show the director the new list and ask again.")


def film_command(a):
    film = os.path.realpath(a.root)
    if busy(film):
        sys.exit("A render is running or waiting, or the render queue is open. Wait or close it (5 minutes), then ask again.")
    groups, notes = plan(film, a.previews, a.blends)
    todo = [p for ps in groups.values() for p in ps]
    for g, ps in groups.items():
        if ps:
            print(f"  {g:12} {text(size(ps)):>8}  {len(ps)} files")
    for n in notes:
        print(f"  ({n})")
    if (n := open_comments(film)):
        print(f"  NOTE: {n} review comment(s) not done. Without the frames every correction needs a new render.")
    mark(film)
    if not todo:
        print("Nothing to clean up.")
        return
    now = code(todo)
    if not a.delete:
        opts = "".join(f" --{o}" for o in ("previews", "blends") if getattr(a, o))
        print(f"Together {text(size(todo))}. Nothing deleted. Show this to the director and ask; only after a clear yes: ./film clean-up{opts} --delete {now}")
        return
    confirm(a.delete, now)
    freed = size(todo)
    for p in todo:
        os.remove(p)
    for d in sorted({os.path.dirname(p) for p in todo}, key=len, reverse=True):
        if not os.listdir(d):
            os.rmdir(d)
    print(f"Deleted: {text(freed)}")


def find_films(tops):
    found = []
    for top in tops:
        top = os.path.realpath(os.path.expanduser(top))
        if not os.path.isdir(top):
            sys.exit(f"Folder not found: {top}")
        for folder, dirs, names in os.walk(top):
            if "film.conf" in names:
                found.append(folder)
                dirs[:] = []
            dirs[:] = sorted(d for d in dirs if d not in NO_FILM | NEVER | {"renders"})
    return list(dict.fromkeys(found))


def all_command(a):
    rows = []
    for film in find_films(a.folders):
        if busy(film):
            rows.append((size(files(film)), 0, film, "rendering"))
            continue
        groups, notes = plan(film)
        stay = sum(" STAY" in n for n in notes)
        rows.append((size(files(film)), sum(size(ps) for ps in groups.values()), film, "frames without a finished video" if stay else ""))
    if not rows:
        print("No film found (a film folder contains film.conf).")
        return
    print("    size   can go  film")
    for total, free, film, note in sorted(rows, reverse=True):
        if total >= 50e6 or free:
            print(f"{text(total):>8} {text(free) if free else '-':>8}  {film}{'  (' + note + ')' if note else ''}")
    print(f"Together {text(sum(r[0] for r in rows))} in {len(rows)} film folders, {text(sum(r[1] for r in rows))} can go once the director has approved the film:"
          " ./film clean-up in the film folder. Nothing was deleted.")


def mark(film):
    p = os.path.join(film, *MARK.split("/"))
    if os.path.isdir(os.path.dirname(p)):
        with open(p, "w", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d\n"))


def reminder(a):
    film = os.path.realpath(a.root)
    p = os.path.join(film, *MARK.split("/"))
    if not os.path.isdir(os.path.dirname(p)) or (os.path.isfile(p) and time.time() - os.path.getmtime(p) < WEEK):
        return
    renders = size(files(os.path.dirname(p)))
    mark(film)
    if renders >= 500e6:
        print(f"--- Weekly look at the disk: renders/ holds {text(renders)}, {text(shutil.disk_usage(film).free)} free on the disk."
              " Tell the director in one sentence; what can go: ./film clean-up")


# ---------- Working copies ----------

def main_folder(root):
    """Main folder of the repository, also when called inside a working copy."""
    for line in git(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            return os.path.realpath(line[9:])
    sys.exit("This film is not in a git repository.")


def worktrees(main):
    """[(folder, branch)] of all working copies except the main folder."""
    out, folder = [], ""
    for line in git(main, "worktree", "list", "--porcelain").splitlines() + [""]:
        if line.startswith("worktree "):
            folder, branch = os.path.realpath(line[9:]), ""
        elif line.startswith("branch "):
            branch = line[7:].replace("refs/heads/", "", 1)
        elif not line and folder:
            if folder != main:
                out.append((folder, branch))
            folder = ""
    return out


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.digest()


def rescue(copy, main):
    """(rebuildable files, files to keep, problems) among everything in the working copy that git does not hold."""
    ignored = [p for p in git(copy, "ls-files", "--others", "--ignored", "--exclude-standard", "-z").split("\0") if p]
    gone, keep, problems = [], [], []
    films = {}
    for film in find_films([copy]):
        if busy(film):
            problems.append(f"a render is running or waiting in {os.path.relpath(film, copy)}, or its queue is open")
            continue
        groups, notes = plan(film, previews=True, blends=True)
        films[film] = {os.path.normpath(p) for ps in groups.values() for p in ps}
        problems += [f"{os.path.relpath(film, copy)}/{n}" for n in notes if " STAY" in n]
    may_go = set().union(*films.values()) if films else set()
    for rel in ignored:
        p = os.path.normpath(os.path.join(copy, rel))
        if os.path.islink(p) or not os.path.isfile(p):
            continue
        if p in may_go or os.path.basename(p) == ".DS_Store" or REBUILT & set(rel.split("/")[:-1]) or p.endswith(os.path.normpath(MARK)):
            gone.append(p)
            continue
        there = os.path.join(main, *rel.split("/"))
        if os.path.isfile(there) and os.path.getsize(there) == os.path.getsize(p) and digest(there) == digest(p):
            gone.append(p)
        else:
            keep.append((p, rel))
    return gone, keep, problems


def copies_command(a):
    root = os.path.realpath(a.root)
    main = main_folder(root)
    home = main + "-work"
    if a.add or a.remove:
        name = a.add or a.remove
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or name == "_kept":
            sys.exit(f"Name of a working copy: letters, digits, dot, dash, underscore, not '{name}'")
    if a.add:
        target, branch = os.path.join(home, a.add), f"feature/{a.add}"
        if os.path.exists(target):
            sys.exit(f"Already exists: {target}")
        known = bool(git(main, "rev-parse", "--verify", "-q", f"refs/heads/{branch}", check=False))
        git(root, "worktree", "add", "-q", target, *([branch] if known else ["-b", branch]))
        top = os.path.realpath(git(root, "rev-parse", "--show-toplevel").strip())
        film = os.path.normpath(os.path.join(target, os.path.relpath(root, top)))
        print(f"Working copy: {film}\nBranch: {branch}{'' if known else ' (new)'}\nAfter the director's approval and the merge: ./film working-copies --remove {a.add}")
        return
    trees = worktrees(main)
    if not a.remove:
        print(f"Main folder: {main}\nWorking copies belong into {home}{os.sep}")
        for folder, branch in trees:
            if not os.path.isdir(folder):
                print(f"  {'missing':>8}  {folder}  (folder is gone: git worktree prune)")
                continue
            print(f"  {text(size(files(folder))):>8}  {folder}  {branch or 'no branch'}{'' if os.path.dirname(folder) == home else '  (elsewhere)'}")
        if not trees:
            print("  none")
        return
    match = [t for t in trees if os.path.basename(t[0]) == a.remove]
    if len(match) != 1:
        sys.exit(f"No working copy named {a.remove} (./film working-copies)" if not match else f"{len(match)} working copies are named {a.remove}")
    copy, branch = match[0]
    if not os.path.isdir(copy):
        sys.exit(f"The folder is gone already: {copy}")
    if root == copy or root.startswith(copy + os.sep):
        sys.exit(f"You are inside this working copy. Call it from the main folder: {main}")
    gone, keep, problems = rescue(copy, main)
    if git(copy, "status", "--porcelain").strip():
        problems.append("there are changes that are not committed")
    head = git(copy, "rev-parse", "HEAD").strip()
    if not any(r.split()[0] != f"refs/heads/{branch}" for r in git(main, "for-each-ref", "--contains", head, "--format=%(refname)").splitlines()):
        problems.append("its last commits are in no other branch and not on the remote: merge or push first")
    if problems:
        sys.exit(f"{copy} stays:\n" + "\n".join(f"  {p}" for p in problems))
    kept = os.path.join(home, "_kept", a.remove)
    moves = []
    for p, rel in keep:
        there = os.path.join(main, *rel.split("/"))
        moves.append((p, os.path.join(kept, *rel.split("/")) if os.path.lexists(there) else there))
    print(f"{copy}  {text(size(files(copy)))}, branch {branch or 'none'}")
    if moves:
        print(f"First copied and compared, because they exist only here ({text(size(p for p, _ in moves))}):")
        for p, d in moves[:30]:
            print(f"  {d}")
        if len(moves) > 30:
            print(f"  … and {len(moves) - 30} more")
    print(f"Gone afterwards: this folder with {text(size(gone))} of renders and other files that can be made again. The branch stays.")
    now = code([*gone, *(p for p, _ in moves)], head)
    if not a.delete:
        print(f"Nothing done. Show this to the director and ask; only after a clear yes: ./film working-copies --remove {a.remove} --delete {now}")
        return
    confirm(a.delete, now)
    if (need := size(p for p, _ in moves)) > shutil.disk_usage(main).free - 1e9:
        sys.exit(f"NOTHING deleted: not enough space to copy {text(need)} first.")
    for p, d in moves:
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if os.path.lexists(d) and digest(d) != digest(p):
            sys.exit(f"NOTHING deleted: {d} exists already with other content.")
        shutil.copy2(p, d)
        if digest(d) != digest(p):
            sys.exit(f"NOTHING deleted: the copy differs: {d}")
    git(main, "worktree", "remove", copy)
    print(f"Removed: {copy}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("film")
    p.add_argument("root")
    p.add_argument("--previews", action="store_true", help="also previews, stills, scene folders, sheets")
    p.add_argument("--blends", action="store_true", help="also .blend files below assets/ (the build script makes them again)")
    p.add_argument("--delete", metavar="CODE", help="delete the list that was shown with this code")
    p = sub.add_parser("all")
    p.add_argument("folders", nargs="+")
    p = sub.add_parser("copies")
    p.add_argument("root")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--add", metavar="NAME")
    g.add_argument("--remove", metavar="NAME")
    p.add_argument("--delete", metavar="CODE")
    p = sub.add_parser("reminder")
    p.add_argument("root")
    a = ap.parse_args()
    {"film": film_command, "all": all_command, "copies": copies_command, "reminder": reminder}[a.cmd](a)


if __name__ == "__main__":
    main()
