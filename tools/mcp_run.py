"""Helper for the Blender MCP (`docs/BLENDER_MCP.md`): runs INSIDE the running Blender window, called through
`execute_blender_code`. Builds with the existing build scripts, shortens the output, measures compactly, sets the view.

Call in the MCP (three lines; <FILM> = absolute path of the film repo, e.g. /Users/me/repos/my_first_film):

    import sys; sys.path.insert(0, "<FILM>/co-director/tools")
    import importlib, mcp_run; importlib.reload(mcp_run)
    result = mcp_run.run("scripts/scenes/final/build.py", "--scene", "S01")   # builds with --no-save, returns the last lines

Further calls (always `result = …`, so that the MCP returns the result):

    mcp_run.measure(prefix="farm_")        # bounding boxes as a compact dict (m, rounded to 0.01)
    mcp_run.dist("dog", "table")           # distance of the origins and smallest distance of the bounding boxes
    mcp_run.bones("dog_rig", ["head", "paw_L"])                  # head/tail of selected bones in world coordinates
    mcp_run.view("camera")                 # camera view, overlays off, shading MATERIAL, zoom 29 (before a screenshot)
    mcp_run.view("top", center=(17, -22), size=12)               # top view of a place, orthographic

Important: Blender keeps modules once imported. `run()` therefore throws all modules of the film repo out of `sys.modules`
before every build, otherwise a changed `.py` file would have no effect.
"""

from __future__ import annotations

import contextlib
import io
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # <FILM>/co-director/tools → <FILM>


def _purge():
    """Forget the modules of the film repo, so that changed files are reloaded at the next import."""
    dropped = 0
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None) or ""
        if f and os.path.abspath(f).startswith(ROOT + os.sep) and name not in ("mcp_run", __name__):
            del sys.modules[name]
            dropped += 1
    return dropped


def run(script, *args, tail=2000, save=False):
    """Builds with an existing script (path relative to the film repo), like `blender --python script -- args --no-save`.
    Returns {"ok", "out", "error"}; "out" is the last `tail` characters of the output."""
    path = script if os.path.isabs(script) else os.path.join(ROOT, script)
    argv = list(args) + ([] if save or "--no-save" in args else ["--no-save"])
    dropped = _purge()
    scripts = os.path.join(ROOT, "scripts")
    for p in (scripts, ROOT):
        if p not in sys.path:
            sys.path.insert(0, p)
    old, sys.argv = sys.argv, ["blender", "--"] + argv
    buf = io.StringIO()
    err = None
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            exec(compile(open(path, encoding="utf-8").read(), path, "exec"), {"__name__": "__main__", "__file__": path})
    except SystemExit as e:                                   # argparse or sys.exit in the script
        if e.code not in (0, None):
            err = f"SystemExit {e.code}"
    except Exception as e:                                    # noqa: BLE001 – return errors compactly instead of disturbing Blender
        import traceback
        err = "".join(traceback.format_exception_only(type(e), e)).strip()
        tb = traceback.extract_tb(e.__traceback__)
        own = [f"{os.path.relpath(fr.filename, ROOT)}:{fr.lineno} {fr.name}" for fr in tb if fr.filename.startswith(ROOT)]
        err += " | " + " ← ".join(reversed(own[-4:]))
    finally:
        sys.argv = old
    return {"ok": err is None, "error": err, "purged": dropped, "out": buf.getvalue()[-tail:]}


def _objs(names=None, prefix=None, kind=None, limit=40):
    import bpy
    obs = [o for o in bpy.data.objects
           if (names is None or o.name in names) and (prefix is None or o.name.startswith(prefix))
           and (kind is None or o.type == kind)]
    return sorted(obs, key=lambda o: o.name)[:limit]


def _bbox(o):
    from mathutils import Vector
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return lo, hi


def _r(v, n=2):
    return [round(x, n) for x in v]


def measure(names=None, prefix=None, kind=None, limit=40):
    """Bounding boxes in world coordinates: {name: {"min", "max", "size"}}; at most `limit` objects (number under "_count")."""
    out = {}
    obs = _objs(names, prefix, kind, limit=10_000)
    for o in obs[:limit]:
        lo, hi = _bbox(o)
        out[o.name] = {"min": _r(lo), "max": _r(hi), "size": _r([hi[i] - lo[i] for i in range(3)])}
    out["_count"] = len(obs)
    return out


def dist(a, b):
    """Distance of two objects: origins and smallest distance of the bounding boxes (0 = touching or overlapping)."""
    import bpy
    oa, ob = bpy.data.objects[a], bpy.data.objects[b]
    la, ha = _bbox(oa)
    lb, hb = _bbox(ob)
    gap = math.sqrt(sum(max(0.0, lb[i] - ha[i], la[i] - hb[i]) ** 2 for i in range(3)))
    return {"origin": round((oa.matrix_world.translation - ob.matrix_world.translation).length, 3), "bbox_gap": round(gap, 3)}


def bones(armature, names=None, frame=None):
    """Head and tail of selected bones (pose) in world coordinates, optionally at a given frame."""
    import bpy
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    arm = bpy.data.objects[armature]
    mw = arm.matrix_world
    out = {}
    for pb in arm.pose.bones:
        if names is None or pb.name in names:
            out[pb.name] = {"head": _r(mw @ pb.head), "tail": _r(mw @ pb.tail),
                            "parent": pb.parent.name if pb.parent else None}
    return out


def view(mode="camera", center=None, size=10.0, shading="MATERIAL", zoom=29, overlays=False):
    """Sets up the first 3D view for a screenshot. mode: "camera" | "top" | "front" | "keep"."""
    import bpy
    from mathutils import Euler, Vector
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            sp = area.spaces.active
            sp.shading.type = shading
            sp.overlay.show_overlays = overlays
            sp.show_region_ui = False                     # sidebar (N) off
            sp.show_region_toolbar = False
            sp.show_gizmo = overlays
            r3d = sp.region_3d
            if mode == "camera":
                scene = bpy.context.scene
                if scene.camera is None:
                    cams = [o for o in scene.objects if o.type == "CAMERA"]
                    if not cams:
                        return {"error": "no camera in the scene"}
                    scene.camera = cams[0]
                region = next(r for r in area.regions if r.type == "WINDOW")
                with bpy.context.temp_override(window=win, area=area, region=region):
                    bpy.ops.view3d.view_camera()
                    if r3d.view_perspective != "CAMERA":       # view_camera toggles if already in the camera
                        bpy.ops.view3d.view_camera()
                r3d.view_camera_zoom = zoom
                r3d.view_camera_offset = (0.0, 0.0)
            elif mode in ("top", "front"):
                r3d.view_perspective = "ORTHO"
                rot = (0, 0, 0) if mode == "top" else (math.radians(90), 0, 0)
                r3d.view_rotation = Euler(rot).to_quaternion()
                if center is not None:
                    c = list(center) + [0.0] * (3 - len(center))
                    r3d.view_location = Vector(c)
                r3d.view_distance = size
            area.tag_redraw()
            return {"area": "VIEW_3D", "mode": mode, "perspective": r3d.view_perspective, "shading": shading,
                    "overlays": overlays, "camera": bpy.context.scene.camera.name if bpy.context.scene.camera else None}
    return {"error": "no VIEW_3D found"}


def _group(name):
    """Object name → group for frame_probe: character parts to the character (name up to the part), else name without number suffix."""
    for key in ("_head", "_body", "_arm", "_leg", "_wing", "_eyes", "_mouth", "_ear", "_beak", "_cheeks", "_foot",
                "_tail", "_feet"):
        i = name.find(key)
        if i > 0:
            return name[:i]
    return name.split(".")[0]


def frame_probe(camera=None, frame=None, loc=None, target=None, lens=None, grid=32, near=None, top=8):
    """Camera check before rendering: a grid of rays through the camera image, for each ray the first object hit.
    Returns the image share of the object groups in % (largest first) with mean distance, plus "near": share of the rays
    that hit closer than `near` m (foreground). loc/target/lens move the camera temporarily (candidates without rebuilding).
    Example: mcp_run.frame_probe("Cam_S13-04", 330, near=1.5)"""
    import bpy
    from mathutils import Vector
    scene = bpy.context.scene
    cam = bpy.data.objects[camera] if camera else scene.camera
    if frame is not None:
        scene.frame_set(frame)
    keep = (cam.matrix_world.copy(), cam.data.lens)
    try:
        if loc is not None:
            d = Vector(target) - Vector(loc)
            cam.location = Vector(loc)
            cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        if lens is not None:
            cam.data.lens = lens
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        frame_pts = cam.data.view_frame(scene=scene)            # four corners in camera space
        mw = cam.matrix_world
        origin = mw.translation
        xs = [p.x for p in frame_pts]; ys = [p.y for p in frame_pts]; z = frame_pts[0].z
        hits, dists, close, n = {}, {}, 0, 0
        rows = max(2, int(grid * (max(ys) - min(ys)) / (max(xs) - min(xs))))
        for i in range(grid):
            for j in range(rows):
                p = Vector((min(xs) + (i + 0.5) / grid * (max(xs) - min(xs)), min(ys) + (j + 0.5) / rows * (max(ys) - min(ys)), z))
                d = (mw @ p - origin).normalized()
                ok, loc_hit, _, _, obj, _ = scene.ray_cast(dg, origin, d)
                n += 1
                g = _group(obj.name) if ok else "(sky)"
                hits[g] = hits.get(g, 0) + 1
                if ok:
                    dd = (loc_hit - origin).length
                    dists.setdefault(g, []).append(dd)
                    if near is not None and dd < near:
                        close += 1
        out = {g: [round(100 * c / n, 1), round(sum(dists[g]) / len(dists[g]), 1) if g in dists else None]
               for g, c in sorted(hits.items(), key=lambda kv: -kv[1])[:top]}
        if near is not None:
            out["near"] = round(100 * close / n, 1)
        return out
    finally:
        if loc is not None or lens is not None:
            cam.matrix_world, cam.data.lens = keep
