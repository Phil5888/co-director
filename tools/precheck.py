#!/usr/bin/env python3
"""Pre-check without Blender: face towards camera, line of sight, hidden prop, character size.

Call:  python3 -I co-director/tools/precheck.py data/scenes/S01.json [--max-face-angle 50] [--max-height 0.45]
Returns: 0 = no errors (warnings possible), 1 = at least one ERROR.

Coordinates: metres, x = east, y = north, z = up. Yaw 0 = looking towards +x (east), counter-clockwise positive.
Head turn positive = towards the character's left.

Input (JSON):
{
  "obstacles": {"shelf": [xmin, ymin, zmin, xmax, ymax, zmax]},
  "figures": {"grandpa": {"pos": [x, y, z], "yaw": 0, "height": 1.4, "width": 0.5, "head_z": 1.2}},
  "cameras": {"c1": {"pos": [x, y, z], "target": [x, y, z], "lens": 35}},
  "shots": {
    "S01-01": {"camera": "c1",
               "figures": {"grandpa": {"head_turn": 0, "face_visible": true}},
               "props": {"pot": {"pos": [x, y, z], "anchor": "grandpa"}},
               "ignore_obstacles": []}
  }
}
"""
import argparse, json, math, sys

SENSOR_H_MM = 36.0 * 9.0 / 16.0  # Blender: sensor width 36 mm, 16:9


def sub(a, b): return [a[i] - b[i] for i in range(3)]
def dot(a, b): return sum(a[i] * b[i] for i in range(3))
def norm(a): return math.sqrt(dot(a, a))
def unit(a):
    n = norm(a)
    return [c / n for c in a] if n else [0.0, 0.0, 0.0]


def segment_hits_box(p0, p1, box):
    """Slab test: does the segment p0->p1 cut the box [xmin,ymin,zmin,xmax,ymax,zmax]?"""
    t0, t1 = 0.0, 1.0
    d = sub(p1, p0)
    for i in range(3):
        lo, hi = box[i], box[i + 3]
        if abs(d[i]) < 1e-12:
            if p0[i] < lo or p0[i] > hi:
                return False
        else:
            ta, tb = (lo - p0[i]) / d[i], (hi - p0[i]) / d[i]
            if ta > tb:
                ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 > t1:
                return False
    return True


def segment_hits_cylinder(p0, p1, base, radius, height, stop=0.97, n=240):
    """Samples along the segment (up to `stop` of the way): is a point inside the column around the character?"""
    for k in range(n + 1):
        t = stop * k / n
        p = [p0[i] + (p1[i] - p0[i]) * t for i in range(3)]
        if base[2] <= p[2] <= base[2] + height and math.hypot(p[0] - base[0], p[1] - base[1]) <= radius:
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene_json")
    ap.add_argument("--max-face-angle", type=float, default=50.0)
    ap.add_argument("--max-height", type=float, default=0.45, help="largest character, share of the frame height, if several are in frame")
    a = ap.parse_args()
    with open(a.scene_json, encoding="utf-8") as f:
        data = json.load(f)

    obstacles = data.get("obstacles", {})
    figures = data.get("figures", {})
    cams = data.get("cameras", {})
    errors, warns = 0, 0

    def report(level, shot, msg):
        nonlocal errors, warns
        if level == "ERROR":
            errors += 1
        elif level == "WARNING":
            warns += 1
        print(f"{level:8s} {shot}: {msg}")

    for shot, s in data.get("shots", {}).items():
        cam = cams.get(s.get("camera"))
        if cam is None:
            report("ERROR", shot, f"camera '{s.get('camera')}' is missing")
            continue
        cpos = cam["pos"]
        view = unit(sub(cam["target"], cpos))
        ign = set(s.get("ignore_obstacles", []))
        shot_figs = s.get("figures", {})
        heights = []
        for name, sf in shot_figs.items():
            fg = figures.get(name)
            if fg is None:
                report("ERROR", shot, f"character '{name}' is missing")
                continue
            head = [fg["pos"][0], fg["pos"][1], fg["pos"][2] + fg.get("head_z", fg.get("height", 1.0) * 0.85)]
            # face towards the camera
            facing = math.radians(fg.get("yaw", 0.0) + sf.get("head_turn", 0.0))
            fx, fy = math.cos(facing), math.sin(facing)
            cx, cy = cpos[0] - head[0], cpos[1] - head[1]
            dist = math.hypot(cx, cy) or 1e-9
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (fx * cx + fy * cy) / dist))))
            if sf.get("face_visible", False):
                if ang > a.max_face_angle:
                    report("ERROR", shot, f"{name}: face turned {ang:.0f}° away from the camera (allowed {a.max_face_angle:.0f}°)")
                else:
                    report("OK", shot, f"{name}: face {ang:.0f}° to the camera")
            # line of sight to the head
            for oname, box in obstacles.items():
                if oname in ign:
                    continue
                if segment_hits_box(cpos, head, box):
                    report("ERROR", shot, f"{name}: line of sight camera→head through '{oname}'")
            # size in frame
            fc = [fg["pos"][0], fg["pos"][1], fg["pos"][2] + fg.get("height", 1.0) / 2]
            depth = dot(sub(fc, cpos), view)
            if depth > 0.05:
                heights.append((name, fg.get("height", 1.0) / depth * cam.get("lens", 35.0) / SENSOR_H_MM))
            else:
                report("WARNING", shot, f"{name}: behind the camera or too close (depth {depth:.2f} m)")
        if len(heights) > 1:
            for name, h in heights:
                if h > a.max_height:
                    report("WARNING", shot, f"{name}: {h*100:.0f} % of the frame height (several characters, guideline {a.max_height*100:.0f} %)")
        # prop against character
        for pname, pr in s.get("props", {}).items():
            for name in shot_figs:
                fg = figures.get(name)
                if fg is None:
                    continue
                if segment_hits_cylinder(cpos, pr["pos"], fg["pos"], fg.get("width", 0.5) / 2, fg.get("height", 1.0)):
                    where = "its" if name == pr.get("anchor") else "the"
                    report("ERROR" if name == pr.get("anchor") else "WARNING", shot,
                           f"prop '{pname}' hidden by {name} (from the camera it lies behind {where} character)")
            for oname, box in obstacles.items():
                if oname not in ign and segment_hits_box(cpos, pr["pos"], box):
                    report("WARNING", shot, f"prop '{pname}': line of sight through '{oname}'")

    print(f"--- {errors} errors, {warns} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
