"""General build script (runs in Blender, called through ./film).

Call (./film does it for you):
  Blender --background --python scripts/scenes/final/build.py -- --scene S01 [--stills | --preview | --final | --bench]
                                                               [--shots S01-01,S01-02] [--tag T] [--res 50] [--engine eevee|cycles]
                                                               [--no-save] [--overwrite]

A scene is one file scripts/scenes/final/<scene in lower case>.py (e.g. s01.py) with two things:
  SHOTS = [ {"id": "S01-01", "dur": 3.0, "cam": (x, y, z), "target": (x, y, z), "lens": 35}, ... ]   # shots one after another
  def build(): ...      # builds everything in the scene (bpy, scripts/voxelkit); light and world included
Optional keys of a shot:
  "cam_to": (x, y, z)   the camera glides there during the shot at even speed; it keeps looking the same way
  "fstop": 2.0          blurs what is out of focus (smaller number = more blur), sharp at "focus": (x, y, z), default "target"
Coordinates in metres: x right, y towards the back, z up (Blender). Example: scripts/scenes/final/s00.py.

Outputs (folders from film.conf):
  --stills   PREVIEW_DIR/stills/<ID>.png      one still per shot (middle of the shot)
                                             with "stills": 2 in the SHOTS entry also <ID>_a.png and <ID>_b.png (start, end)
  --preview  PREVIEW_DIR/<SCENE>[_<TAG>].mp4  preview, half resolution, EEVEE
  --final    FINAL_DIR/<SCENE>/0001.png ...   final render, then ./film assemble <SCENE>
  --bench    time per frame (one frame per shot)
"""
import argparse
import importlib
import os
import re
import sys
import time

import bpy

ROOT = os.getcwd()
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts", "scenes", "final"))

from scripts import renderkit as rk          # noqa: E402
from scripts import scene_helpers            # noqa: E402


def conf(name, default):
    """Reads a value from film.conf (lines of the form NAME="value")."""
    try:
        for line in open(os.path.join(ROOT, "film.conf"), encoding="utf-8"):
            m = re.match(r'\s*%s="([^"]*)"' % re.escape(name), line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return default


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--scene", required=True)
    p.add_argument("--stills", action="store_true")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--final", action="store_true")
    p.add_argument("--bench", action="store_true")
    p.add_argument("--shots", default="", help="shot IDs, comma separated (default: all)")
    p.add_argument("--tag", default="")
    p.add_argument("--res", type=int, default=0, help="resolution in percent (default: preview 50, otherwise 100)")
    p.add_argument("--engine", default=conf("ENGINE", "eevee"), choices=["eevee", "cycles"])
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--no-save", action="store_true")
    p.add_argument("--overwrite", action="store_true")
    a, _unknown = p.parse_known_args(argv)        # unknown options (e.g. --variants) are ignored
    return a


def main():
    a = parse()
    sid = a.scene.upper()
    fps = int(conf("FPS", "24"))
    mod = importlib.import_module(sid.lower())
    shots = mod.SHOTS

    rk.reset_scene()
    rk.setup_render(a.engine, a.samples, fps=fps)
    scene = bpy.context.scene
    mod.build()

    # one camera per shot, timeline markers switch between them
    t = 0.0
    cams = {}
    for s in shots:
        s["start"] = t
        s["f0"] = 1 + round(t * fps)
        s["f1"] = s["f0"] + round(s["dur"] * fps) - 1
        cam = rk.add_camera(s["cam"], s["target"], s.get("lens", 35), name=f"Cam_{s['id']}")
        cams[s["id"]] = cam
        if s.get("cam_to"):                                  # camera travel
            cam.keyframe_insert("location", frame=s["f0"])
            cam.location = s["cam_to"]
            cam.keyframe_insert("location", frame=s["f1"])
            for fc in scene_helpers.iter_fcurves(cam):       # even speed, so that a walking figure keeps its place
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        if s.get("fstop"):                                   # background blur
            focus = bpy.data.objects.new(f"Focus_{s['id']}", None)     # an object, so the focus holds while the camera travels
            focus.location = s.get("focus", s["target"])
            scene.collection.objects.link(focus)
            cam.data.dof.use_dof = True
            cam.data.dof.aperture_fstop = s["fstop"]
            cam.data.dof.focus_object = focus
        mk = scene.timeline_markers.new(s["id"], frame=s["f0"])
        mk.camera = cam
        t += s["dur"]
    scene.frame_start, scene.frame_end = 1, shots[-1]["f1"]

    want = [x.strip() for x in a.shots.split(",") if x.strip()]
    sel = [s for s in shots if not want or s["id"] in want]
    if not sel:
        sys.exit(f"No shot found for --shots {a.shots}; available: {[s['id'] for s in shots]}")

    if not a.no_save:
        blend = os.path.join(ROOT, "assets", "blend", f"{sid}.blend")
        os.makedirs(os.path.dirname(blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend)

    tag = f"_{a.tag}" if a.tag else ""
    prev = os.path.join(ROOT, conf("PREVIEW_DIR", "renders/final_preview"))
    fin = os.path.join(ROOT, conf("FINAL_DIR", "renders/final"))

    if a.stills or a.bench:
        out_dir = os.path.join(prev, "stills")
        os.makedirs(out_dir, exist_ok=True)
        scene.render.resolution_percentage = a.res or (50 if a.stills else 100)
        for s in sel:
            frames = [("", (s["f0"] + s["f1"]) // 2)]
            if a.stills:
                if s.get("stills") == 2:                     # storyboard: large movement, start and end
                    frames += [("_a", s["f0"]), ("_b", s["f1"])]
                else:                                        # remove old pairs, otherwise the storyboard keeps showing them
                    for x in "ab":
                        old = os.path.join(out_dir, f"{s['id']}_{x}{tag}.png")
                        if os.path.exists(old):
                            os.remove(old)
            for suffix, frame in frames:
                scene.frame_set(frame)
                scene.camera = cams[s["id"]]
                rk.set_still_output(os.path.join(out_dir, f"{s['id']}{suffix}{tag}.png" if a.stills else "bench.png"))
                t0 = time.time()
                bpy.ops.render.render(write_still=True)
                print(f"{'Still' if a.stills else 'Bench'} {s['id']}{suffix}: {time.time() - t0:.1f} s")
    if a.preview:
        os.makedirs(prev, exist_ok=True)
        rk.configure_eevee()
        scene.render.resolution_percentage = a.res or 50
        rk.set_video_output(os.path.join(prev, f"{sid}{tag}"))
        scene.frame_start, scene.frame_end = sel[0]["f0"], sel[-1]["f1"] if want else shots[-1]["f1"]
        bpy.ops.render.render(animation=True)
        print("Preview:", scene.render.filepath)
    if a.final:
        out_dir = os.path.join(fin, sid)
        os.makedirs(out_dir, exist_ok=True)
        scene.render.resolution_percentage = a.res or 100
        rk.set_still_output(os.path.join(out_dir, "####"))
        scene.render.use_overwrite = a.overwrite or not os.listdir(out_dir)
        for s in sel:
            scene.frame_start, scene.frame_end = s["f0"], s["f1"]
            bpy.ops.render.render(animation=True)
        print("Final render:", out_dir)


main()
