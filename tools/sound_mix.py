#!/usr/bin/env python3
"""Rough mix from the sound list (P8): one sound track per scene to listen to in the review tool, plus the whole film.

    cd ~/repos/MY_FILM
    ./film sound-mix                 # all scenes → renders/sound/SXX.wav and SXX.csv
    ./film sound-mix S01 S02         # only these scenes
    ./film sound-mix film            # the whole film along the timeline of ./film cut → renders/sound/<film>_preview.wav

The source is the sound list (columns see SOUND.md): offset, duration, repeat and fades are always in frames **within the shot**;
where a shot starts in the scene (or in the film) comes from the timing lock (or the timeline). The file of each sound is in the
catalog (`file`). If it is missing, the line is skipped and reported.

Next to every WAV lies a CSV with the schedule (line, sound, start/end in seconds). The review tool plays the WAV in sync with the
video if it has the same name (`S01.mp4` ↔ `S01.wav`), and `./film comments` names the sound lines inside the time span of a comment.

This is a **rough mix**: levels as in the sound list, no loudness matching, peaks above 0 dBFS are softly limited.
Fine mix and master come later. Needs ffmpeg (decoding) and numpy.
"""
import argparse
import csv
import os
import subprocess
import sys
import wave

try:
    import numpy as np
except ImportError:
    sys.exit("numpy is missing (the rough mix needs it): python3 -m pip install numpy")

SR = 48000


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def number(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


_cache = {}


def load_audio(path):
    """Sound file as float32 stereo (n, 2) at 48 kHz."""
    if path not in _cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                             capture_output=True, check=True).stdout
        _cache[path] = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    return _cache[path]


def events(lines, start_frame, fps):
    """Lines of the sound list → events (line, sound, layer, shot, start, duration or None, repeat, db, fade in/out, pan), all in frames."""
    out = []
    for z in lines:
        shot = z["shot"]
        if shot not in start_frame:
            continue
        f0, n = start_frame[shot]
        duration = int(number(z.get("duration"), 0)) or (n if z.get("layer") == "ambience" else 0)
        out.append(dict(line=z["line"], sound=z["sound"], layer=z.get("layer", ""), shot=shot,
                        start=f0 + int(number(z.get("offset"))), duration=duration or None, repeat=int(number(z.get("repeat"), 0)),
                        db=number(z.get("db")), fade_in=int(number(z.get("fade_in"))), fade_out=int(number(z.get("fade_out"))),
                        pan=number(z.get("pan"))))
    # same sound back to back (ambience across a cut): continue seamlessly, without a fade at the seam
    ends = {(e["sound"], e["start"] + e["duration"]) for e in out if e["duration"] and not e["repeat"]}
    starts = {(e["sound"], e["start"]) for e in out if e["duration"] and not e["repeat"]}
    for e in out:
        if e["duration"] and not e["repeat"]:
            e["continues"] = True
            if (e["sound"], e["start"]) in ends:
                e["fade_in"] = 0
            if (e["sound"], e["start"] + e["duration"]) in starts:
                e["fade_out"] = 0
    return out


def mix_down(evs, length_frames, fps, files, warn):
    total = int(round(length_frames / fps * SR))
    mix = np.zeros((total, 2), dtype=np.float32)
    plan = []
    for e in evs:
        file = files.get(e["sound"])
        if not file or not os.path.isfile(file):
            warn.append(f"{e['line']} {e['shot']}: sound {e['sound']} has no file, skipped")
            continue
        clip = load_audio(file)
        if not len(clip):
            continue
        s0 = int(round(e["start"] / fps * SR))
        if e["repeat"] and e["duration"]:
            # volleys: the whole sound per repeat as long as the duration lasts; it may ring out past the end
            track_len = int(round(e["duration"] / fps * SR)) + len(clip)
            track = np.zeros((track_len, 2), dtype=np.float32)
            for k in range(0, e["duration"], e["repeat"]):
                a = int(round(k / fps * SR))
                track[a:a + len(clip)] += clip[:track_len - a]
            envelope_len = int(round(e["duration"] / fps * SR))     # the fade out acts at the end of the duration
        elif e["duration"]:
            n = int(round(e["duration"] / fps * SR))
            skip = s0 % len(clip) if e.get("continues") else 0      # ambience runs on in the file instead of restarting at the cut
            track = np.resize(np.roll(clip, -skip, axis=0), (n, 2))   # too short: repeat
            envelope_len = n
        else:
            track = clip.copy()
            envelope_len = len(track)
        g = 10 ** (e["db"] / 20)
        track *= np.array([g * min(1.0, 1 - e["pan"]), g * min(1.0, 1 + e["pan"])], dtype=np.float32)
        if e["fade_in"]:
            m = min(len(track), int(round(e["fade_in"] / fps * SR)))
            track[:m] *= np.linspace(0, 1, m, dtype=np.float32)[:, None]
        if e["fade_out"]:
            end = min(len(track), envelope_len)
            m = min(end, int(round(e["fade_out"] / fps * SR)))
            track[end - m:end] *= np.linspace(1, 0, m, dtype=np.float32)[:, None]
            track[end:] = 0
        a, b = max(0, s0), min(total, s0 + len(track))
        if b > a:
            mix[a:b] += track[a - s0:b - s0]
        plan.append({"line": e["line"], "sound": e["sound"], "layer": e["layer"], "shot": e["shot"],
                     "start_s": f"{max(0, s0) / SR:.3f}", "end_s": f"{min(total, s0 + len(track)) / SR:.3f}", "db": f"{e['db']:g}"})
    return mix, plan


def write_mix(mix, plan, target):
    peak = float(np.abs(mix).max()) if len(mix) else 0.0
    if peak > 0.89:          # above −1 dBFS: limit softly instead of clipping
        mix = np.tanh(mix / 0.89) * 0.89
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
    os.replace(tmp, target)          # the review tool never sees half a file
    with open(os.path.splitext(target)[0] + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["line", "sound", "layer", "shot", "start_s", "end_s", "db"])
        w.writeheader()
        w.writerows(sorted(plan, key=lambda p: float(p["start_s"])))
    return 20 * np.log10(max(peak, 1e-9))


def main():
    ap = argparse.ArgumentParser(description="Rough mix from the sound list")
    ap.add_argument("scenes", nargs="*", help="S01 … or film; empty = all scenes")
    ap.add_argument("--sound-list", required=True)
    ap.add_argument("--catalog", required=True, help="catalog with the columns sound, file")
    ap.add_argument("--lock", required=True, help="timing lock: id, scene, f0, f1, frames")
    ap.add_argument("--timeline", default="", help="timeline from ./film cut (for film)")
    ap.add_argument("--film-name", default="Film_preview", help="file name of the film sound track (like the video)")
    ap.add_argument("--fps", type=float, default=24)
    ap.add_argument("--out", default="renders/sound")
    a = ap.parse_args()

    lines = read(a.sound_list)
    files = {k["sound"]: k["file"] for k in read(a.catalog) if k.get("file")}
    lock = read(a.lock)
    known = list(dict.fromkeys(r["scene"] for r in lock))
    rc = 0
    for s in a.scenes or known:
        warn = []
        if s == "film":
            if not os.path.isfile(a.timeline):
                sys.exit(f"Timeline missing: {a.timeline} (run ./film cut first)")
            tl = read(a.timeline)
            start = {r["id"]: (int(r["film_f0"]) - 1, int(r["frames"])) for r in tl}
            length, name = max(int(r["film_f1"]) for r in tl) - 1, a.film_name
        elif s in known:
            rows = [r for r in lock if r["scene"] == s]
            f0 = min(int(r["f0"]) for r in rows)
            start = {r["id"]: (int(r["f0"]) - f0, int(r["frames"])) for r in rows}
            length, name = sum(int(r["frames"]) for r in rows), s
        else:
            print(f"{s}: unknown scene (timing lock)", file=sys.stderr)
            rc = 1
            continue
        mix, plan = mix_down(events(lines, start, a.fps), length, a.fps, files, warn)
        target = os.path.join(a.out, name + ".wav")
        db = write_mix(mix, plan, target)
        note = f", peak {db:+.1f} dBFS" + (" → softly limited" if db > -1 else "")
        print(f"{name}: {len(plan)} sounds, {length / a.fps:.1f} s{note} → {target}")
        for w in warn:
            print("   " + w)
    sys.exit(rc)


if __name__ == "__main__":
    main()
