"""Scene folder for corrections: the latest render of a scene plus all single frames, named by shot and time.

So that the director can attach screenshots to corrections: one folder per scene with the latest render and all its frames;
if there are several variants to choose from, several folders per scene.

  python3 -I co-director/tools/scene_frames.py VIDEO --scene S12 --tag R2 --shots renders/shots.csv --out renders/scenes [--variant]

Target: <out>/<SCENE>/ (always the latest render, gets replaced), or with --variant <out>/<SCENE>_<TAG>/ (kept next to the latest one).
Cleanup: a normal run without --variant deletes old variant folders <SCENE>_*/ of the scene, because the scene has been redone and
the choice is settled. With --keep-variants they stay.
Contents: <SCENE>_<TAG>.mp4 (hard link, else a copy), frames/<ID>_+<second>s_f<frame>.jpg (every frame, frame = scene frame from 1),
INFO.txt (source, tag, git state, time). The file name of an attached image gives shot, time and frame directly.
"""
import argparse, csv, datetime, glob, os, shutil, subprocess, sys, tempfile


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--scene", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--shots", required=True)
    ap.add_argument("--out", default="renders/scenes")
    ap.add_argument("--fps", type=float, default=24.0)
    ap.add_argument("--variant", action="store_true", help="own folder <SCENE>_<TAG> instead of replacing the latest one")
    ap.add_argument("--keep-variants", action="store_true", help="do not delete old variant folders <SCENE>_*/")
    a = ap.parse_args()
    if not os.path.isfile(a.video):
        sys.exit(f"Video missing: {a.video}")
    with open(a.shots, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["scene"] == a.scene]
    if not rows:
        sys.exit(f"no shots for {a.scene} in {a.shots}")
    name = a.scene + (f"_{a.tag}" if a.variant and a.tag else "")
    dest = os.path.join(a.out, name)
    os.makedirs(a.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".tmp_", dir=a.out)                      # same volume: only a rename at the end
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-q:v", "3", os.path.join(tmp, "%04d.jpg")], check=True)
        frames = sorted(glob.glob(os.path.join(tmp, "*.jpg")))
        os.makedirs(os.path.join(tmp, "frames"))
        for n, src in enumerate(frames, start=1):
            t = (n - 1) / a.fps
            r = next((r for r in rows if float(r["start_s"]) <= t + 1e-6 < float(r["start_s"]) + float(r["dur_s"])), rows[-1])
            rel = t - float(r["start_s"])
            os.rename(src, os.path.join(tmp, "frames", f"{r['id']}_+{rel:05.2f}s_f{n:04d}.jpg"))
        base = os.path.basename(a.video)
        try:
            os.link(a.video, os.path.join(tmp, base))
        except OSError:
            shutil.copy2(a.video, os.path.join(tmp, base))
        rev = subprocess.run(["git", "log", "-1", "--format=%h %s"], capture_output=True, text=True).stdout.strip()
        with open(os.path.join(tmp, "INFO.txt"), "w", encoding="utf-8") as f:
            f.write(f"Scene {a.scene}, tag {a.tag or '-'}\nSource {a.video}\nGit {rev}\nCreated {datetime.datetime.now():%Y-%m-%d %H:%M}\n"
                    f"Frames {len(frames)} ({a.fps:g} fps), name: <shot>_+<second within the shot>s_f<scene frame>.jpg\n")
        if os.path.isdir(dest):
            shutil.rmtree(dest)
        os.rename(tmp, dest)
        tmp = None
        if not a.variant and not a.keep_variants:
            for old in sorted(glob.glob(os.path.join(a.out, a.scene + "_*"))):
                if os.path.isdir(old) and not os.path.basename(old).startswith(".tmp_"):
                    shutil.rmtree(old)
                    print(f"old variant folder deleted: {old}")
    finally:
        if tmp and os.path.isdir(tmp):
            shutil.rmtree(tmp)
    print(f"Scene folder: {dest} ({len(frames)} frames)")


if __name__ == "__main__":
    main()
