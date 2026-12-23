"""Blender smoke test (background mode): version, engine, small test image, time. Runs via ./film smoke.
Usage:  Blender --background --factory-startup --python co-director/tools/blender_smoketest.py
Writes renders/smoketest.png and prints one JSON line ("SMOKE {...}")."""
import bpy, json, os, sys, time

root = os.getcwd()
out = os.path.join(root, "renders", "smoketest.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 320, 180, 100
sc.render.filepath = out
used, errs = None, []
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"):
    try:
        sc.render.engine = eng
        t = time.time()
        bpy.ops.render.render(write_still=True)
        used = eng
        break
    except Exception as e:  # engine name or render not available
        errs.append(f"{eng}: {str(e)[:80]}")
res = {"blender": bpy.app.version_string, "engine": used, "seconds": round(time.time() - t, 2) if used else None,
       "file": out, "bytes": os.path.getsize(out) if os.path.exists(out) else 0, "errors": errs}
print("SMOKE " + json.dumps(res, ensure_ascii=False))
sys.exit(0 if used and res["bytes"] > 0 else 1)
