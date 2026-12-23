#!/usr/bin/env python3
"""Edit: check the timing lock, join the whole film from the scene videos, write the timeline, time ↔ shot (P8).

    python3 -I cut.py lock   --lock docs/sound/TIMING_LOCK.csv [--shots renders/shots.csv] [--videos renders/scenes --pattern '{s}/{s}.mp4']
    python3 -I cut.py film   --lock … --videos renders/scenes --pattern '{s}/{s}.mp4' [--title TITLE.mp4] -o renders/cut/Film_preview.mp4
    python3 -I cut.py where  MM:SS | SECONDS | SHOT-ID  [--timeline renders/cut/timeline.csv]

The lock is a CSV `id,scene,f0,f1,frames` (f1 = first frame of the next shot, frames counted from 1 per scene). It is the single source
for the timing from picture lock on: sound is placed in frames within a shot, so no length may change any more.
`lock` compares it with the current shot plan (`shots.csv`: id,scene,start_s,dur_s) and with the frame count of every scene video;
returns 1 for any deviation. `film` checks the same, joins title and scenes with hard cuts (same size as the first scene,
H.264, no audio) and writes `timeline.csv` next to it (first frame and second of every shot in the whole film).
"""
import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

FPS = 24


def read_lock(path):
    with open(path, encoding="utf-8") as f:
        rows = [dict(r, f0=int(r["f0"]), f1=int(r["f1"]), frames=int(r["frames"])) for r in csv.DictReader(f)]
    with open(path, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()[:12]
    return rows, digest


def scenes_of(rows):
    out = []
    for r in rows:
        if r["scene"] not in out:
            out.append(r["scene"])
    return out


def frames_of(video):
    """Frame count (counted packets) and size of a video via ffprobe."""
    res = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=width,height,r_frame_rate,nb_read_packets", "-of", "csv=p=0", video],
                         capture_output=True, text=True, check=True)
    w, h, rate, n = res.stdout.strip().split(",")[:4]
    num, den = rate.split("/")
    return int(n), int(w), int(h), float(num) / float(den)


def check(rows, shots=None, videos=None, pattern=None):
    """List of deviations (empty = the lock holds)."""
    errs = []
    for r in rows:
        if r["f1"] - r["f0"] != r["frames"]:
            errs.append(f"{r['id']}: f1 − f0 = {r['f1'] - r['f0']}, the lock says {r['frames']}")
    if shots:
        with open(shots, encoding="utf-8") as f:
            plan = {r["id"]: (r["scene"], int(round(float(r["start_s"]) * FPS)) + 1, int(round(float(r["dur_s"]) * FPS)))
                    for r in csv.DictReader(f)}
        lock = {r["id"]: r for r in rows}
        for sid in sorted(set(plan) - set(lock)):
            errs.append(f"{sid}: new in the shot plan, missing in the lock")
        for sid in sorted(set(lock) - set(plan)):
            errs.append(f"{sid}: in the lock, missing in the shot plan")
        for sid in sorted(set(plan) & set(lock)):
            scene, f0, n = plan[sid]
            r = lock[sid]
            if (scene, f0, n) != (r["scene"], r["f0"], r["frames"]):
                errs.append(f"{sid}: shot plan {scene} from frame {f0}, {n} frames; lock {r['scene']} from frame {r['f0']}, {r['frames']} frames")
    if videos:
        for s in scenes_of(rows):
            want = max(r["f1"] for r in rows if r["scene"] == s) - 1
            path = os.path.join(videos, pattern.format(s=s))
            if not os.path.exists(path):
                errs.append(f"{s}: video missing ({path})")
                continue
            n, _, _, fps = frames_of(path)
            if n != want or abs(fps - FPS) > 0.01:
                errs.append(f"{s}: video has {n} frames at {fps:g} fps, the lock demands {want} at {FPS} ({path})")
    return errs


def mmss(sec):
    return f"{int(sec // 60)}:{sec % 60:05.2f}"


def timeline(rows, title_frames):
    """Rows of the timeline: title, then every shot with frame and second in the whole film."""
    out, base = [], 0
    if title_frames:
        out.append(dict(id="TITLE", scene="-", film_f0=1, film_f1=title_frames + 1, frames=title_frames))
        base = title_frames
    for s in scenes_of(rows):
        sel = [r for r in rows if r["scene"] == s]
        for r in sel:
            out.append(dict(id=r["id"], scene=s, film_f0=base + r["f0"], film_f1=base + r["f1"], frames=r["frames"]))
        base += max(r["f1"] for r in sel) - 1
    for r in out:
        r["start_s"] = (r["film_f0"] - 1) / FPS
        r["end_s"] = (r["film_f1"] - 1) / FPS
        r["start"] = mmss(r["start_s"])
    return out


def write_timeline(path, rows, digest):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# timeline, lock {digest}, {FPS} fps; film_f1 = first frame of the next shot\n")
        f.write("id,scene,film_f0,film_f1,frames,start_s,end_s,start\n")
        for r in rows:
            f.write(f"{r['id']},{r['scene']},{r['film_f0']},{r['film_f1']},{r['frames']},{r['start_s']:.3f},{r['end_s']:.3f},{r['start']}\n")


def cmd_lock(a):
    rows, digest = read_lock(a.lock)
    errs = check(rows, a.shots, a.videos, a.pattern)
    total = sum(r["frames"] for r in rows)
    if errs:
        print(f"Timing lock {digest} violated ({len(errs)}):")
        for e in errs:
            print("  " + e)
        print("→ Length changed? Only by change request (CHANGE_LOG.md); then write the lock again and check the sound offsets.")
        return 1
    against = [name for name, given in (("the shot plan", a.shots), ("the scene videos", a.videos)) if given]
    what = f" (checked against {' and '.join(against)})" if against else ""
    print(f"Timing lock {digest} holds{what}: {len(rows)} shots, {len(scenes_of(rows))} scenes, {total} frames ({mmss(total / FPS)}).")
    return 0


def cmd_film(a):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is missing (e.g. brew install ffmpeg)")
    rows, digest = read_lock(a.lock)
    errs = check(rows, a.shots, a.videos, a.pattern)
    if errs:
        print(f"Timing lock {digest} violated, no cut:")
        for e in errs:
            print("  " + e)
        return 1
    scenes = scenes_of(rows)
    first = os.path.join(a.videos, a.pattern.format(s=scenes[0]))
    _, w, h, _ = frames_of(first)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="cut_")
    try:
        parts, title_frames = [], 0
        if a.title:
            if not os.path.exists(a.title):
                sys.exit(f"Title missing: {a.title}")
            t = os.path.join(tmp, "title.mp4")   # bring to the size and format of the scenes, otherwise joining them breaks
            subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", a.title, "-vf", f"scale={w}:{h},fps={FPS},format=yuv420p",
                                   "-an", "-c:v", "libx264", "-crf", "16", t])
            title_frames = frames_of(t)[0]
            parts.append(t)
        parts += [os.path.abspath(os.path.join(a.videos, a.pattern.format(s=s))) for s in scenes]
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w", encoding="utf-8") as f:
            for p in parts:
                f.write("file '" + p.replace("'", "'\\''") + "'\n")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                               "-vf", f"scale={w}:{h},fps={FPS},format=yuv420p", "-an", "-c:v", "libx264", "-crf", str(a.crf),
                               "-preset", "medium", "-movflags", "+faststart", a.out])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    want = title_frames + sum(r["frames"] for r in rows)
    got = frames_of(a.out)[0]
    tl = timeline(rows, title_frames)
    tl_path = a.timeline or os.path.join(os.path.dirname(os.path.abspath(a.out)), "timeline.csv")
    write_timeline(tl_path, tl, digest)
    ok = got == want
    print(f"{'OK' if ok else 'ERROR'}: {a.out}: {got} frames ({mmss(got / FPS)}), expected {want} "
          f"(title {title_frames} + {len(scenes)} scenes), {w}×{h}, lock {digest}")
    print(f"Timeline: {tl_path} ({len(tl)} rows)")
    return 0 if ok else 1


def cmd_where(a):
    if not os.path.exists(a.timeline):
        sys.exit(f"Timeline missing: {a.timeline} (run ./film cut first)")
    with open(a.timeline, encoding="utf-8") as f:
        tl = list(csv.DictReader(line for line in f if not line.startswith("#")))
    q = a.what.strip()
    hit = [r for r in tl if r["id"].upper() == q.upper()]
    if hit:
        r = hit[0]
        print(f"{r['id']}: from {r['start']} ({float(r['start_s']):.2f} s, frame {r['film_f0']} of the film), {int(r['frames']) / FPS:.2f} s long")
        return 0
    try:
        sec = float(q.split(":")[0]) * 60 + float(q.split(":")[1]) if ":" in q else float(q)
    except ValueError:
        sys.exit(f"Neither a time (MM:SS) nor a shot: {q}")
    for r in tl:
        if float(r["start_s"]) <= sec < float(r["end_s"]):
            inner = sec - float(r["start_s"])
            print(f"{mmss(sec)} = {r['id']} +{inner:.2f} s (frame {int(round(inner * FPS)) + 1} of the shot, frame {int(r['film_f0']) + int(round(inner * FPS))} of the film)")
            return 0
    sys.exit(f"{mmss(sec)} is past the end of the film ({tl[-1]['end_s']} s)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("lock", "film"):
        q = sub.add_parser(name)
        q.add_argument("--lock", required=True, help="timing lock (CSV id,scene,f0,f1,frames)")
        q.add_argument("--shots", default="", help="current shot plan as CSV (id,scene,start_s,dur_s)")
        q.add_argument("--videos", default="", help="folder of the scene videos")
        q.add_argument("--pattern", default="{s}/{s}.mp4", help="path per scene within the folder, {s} = scene")
    sub.choices["film"].add_argument("--title", default="", help="title video before the first scene")
    sub.choices["film"].add_argument("-o", "--out", required=True)
    sub.choices["film"].add_argument("--timeline", default="")
    sub.choices["film"].add_argument("--crf", type=int, default=18)
    w = sub.add_parser("where")
    w.add_argument("what")
    w.add_argument("--timeline", default="renders/cut/timeline.csv")
    a = p.parse_args()
    if a.cmd == "film" and not a.videos:
        p.error("film needs --videos")
    return {"lock": cmd_lock, "film": cmd_film, "where": cmd_where}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
