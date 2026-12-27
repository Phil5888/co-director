"""Body of a figure: skeleton, muscles, hands, loose cloth and the shadows set by hand on them (runs in Blender).

Modelled about 1.85 m tall at scale 1 in the rest pose (arms 45 degrees out); the figure faces -y, x is its left, z up."""
import math

import bmesh
import numpy as np

from scripts import toonkit as tk
from scripts.toonkit import V, ell, tube

A45 = math.sqrt(0.5)
SHX, SHZ = 0.262, 1.425
BONES = {
    "hips": ("pelvis", "waist", None), "spine": ("waist", "chest", "hips"), "chest": ("chest", "neck", "spine"),
    "neck": ("neck", "head", "chest"), "head": ("head", "crown", "neck"),
}
for _s in "LR":
    BONES.update({
        f"clav{_s}": ("neck", f"sh{_s}", "chest"), f"arm{_s}": (f"sh{_s}", f"el{_s}", f"clav{_s}"),
        f"fore{_s}": (f"el{_s}", f"wr{_s}", f"arm{_s}"), f"hand{_s}": (f"wr{_s}", f"kn{_s}", f"fore{_s}"),
        f"thigh{_s}": (f"hip{_s}", f"knee{_s}", "hips"), f"shin{_s}": (f"knee{_s}", f"an{_s}", f"thigh{_s}"),
        f"foot{_s}": (f"an{_s}", f"toe{_s}", f"shin{_s}"),
    })
UPPER = ["hips", "spine", "chest", "neck"] + [b + s for s in "LR" for b in ("clav", "arm", "fore")]

UPPER_CLOTH = ["hips", "spine", "chest", "neck", "clavL", "clavR", "armL", "armR"]          # the same list for skin and clothes at the collar, so that they move together


def joints():
    j = {"pelvis": (0, 0, 0.95), "waist": (0, 0, 1.07), "chest": (0, 0.01, 1.24), "neck": (0, 0.02, 1.46),
         "head": (0, 0.01, 1.57), "crown": (0, 0, 1.85)}
    for s, x in (("L", 1), ("R", -1)):
        j[f"sh{s}"] = (x * SHX, 0.015, SHZ)
        for n, d in (("el", 0.285), ("wr", 0.54), ("kn", 0.66)):
            j[f"{n}{s}"] = tuple(arm_at(x, d))
        j[f"hip{s}"], j[f"knee{s}"] = (x * 0.105, 0, 0.93), (x * 0.115, -0.01, 0.51)
        j[f"an{s}"], j[f"toe{s}"] = (x * 0.12, 0.015, 0.09), (x * 0.13, -0.17, 0.035)
    return j


def arm_at(x, d, off=0.0, y=0.0):
    """Point on the resting arm: d along it, off = outwards/up, y = front (-) / back (+)."""
    return V((x * (SHX + (d + off) * A45), 0.015 + y, SHZ + (off - d) * A45))


# ---------------------------------------------------------------------------- Body
def arm_muscles(x, b=1.0):
    """One tapering form from shoulder to wrist; the muscles only swell out of it, they never stand beside each other like balls."""
    ax = (x * A45, 0, -A45)
    p = lambda d, off=0, y=0: arm_at(x, d, off, y)
    core = ((0.0, 0.066), (0.08, 0.070), (0.16, 0.065), (0.24, 0.0565), (0.29, 0.052), (0.35, 0.057), (0.42, 0.052), (0.5, 0.042), (0.54, 0.038))
    quiet = [tube([p(d, 0.004) for d, _r in core], [r * b for _d, r in core])]
    mus = [ell(p(0.025, 0.022, -0.034), (0.068 * b, 0.064 * b, 0.108), ax), ell(p(0.03, 0.034, 0.012), (0.069 * b, 0.062 * b, 0.118), ax),
           ell(p(0.025, 0.016, 0.05), (0.06 * b, 0.055 * b, 0.105), ax),
           ell(p(0.175, -0.003, -0.032), (0.058 * b, 0.055 * b, 0.1), ax), ell(p(0.165, 0.005, 0.034), (0.06 * b, 0.058 * b, 0.115), ax),
           ell(p(0.35, 0.021, -0.012), (0.051 * b, 0.052 * b, 0.108), ax), ell(p(0.36, -0.016, 0.007), (0.05 * b, 0.055 * b, 0.11), ax)]
    return quiet, mus


def limb_shapes(rig, ob, x, extra=None, turn=0.0):
    """Shadows on arm and hand set by hand: v = way around the arm (0 front, + outer/upper side, - lower side), u = way along it.
    turn (radians) moves the shadow side around the arm, for a raised arm that shows the camera its lower side."""
    co = tk.coords(ob) / rig.k
    dx, dz = co[:, 0] * x - SHX, co[:, 2] - SHZ
    along, off = (dx - dz) * A45, (dx + dz) * A45
    around = 0.1 * ((np.arctan2(off, -(co[:, 1] - 0.015)) + turn + math.pi) % (2 * math.pi) - math.pi)
    tk.shapes(ob, np.stack([along, around], 1),
              shade=[[(-0.2, -0.12), (0.05, -0.095), (0.11, -0.06), (0.13, -0.1), (0.185, -0.075), (0.235, -0.09), (0.265, -0.06), (0.3, -0.1), (0.365, -0.08), (0.46, -0.105), (0.56, -0.1), (0.75, -0.115), (0.75, -0.29), (-0.2, -0.29)]],
              half=[[(-0.2, -0.075), (0.04, -0.06), (0.105, -0.025), (0.135, -0.065), (0.18, -0.045), (0.23, -0.06), (0.262, -0.025), (0.305, -0.065), (0.36, -0.045), (0.45, -0.075), (0.56, -0.06), (0.75, -0.07), (0.75, -0.32), (-0.2, -0.32)]],
              gleam=[[(-0.01, 0.05), (0.03, 0.068), (0.08, 0.06), (0.105, 0.045), (0.07, 0.044), (0.03, 0.046)]])          # one connected shadow, one highlight: single patches read as dirt
    if extra is not None:                                      # e.g. the shadows between the fingers
        for name, wide in (("shade", 0.0), ("half", 0.004)):
            v = np.empty(len(co), dtype=np.float32)
            ob.data.attributes[name].data.foreach_get("value", v)
            tk.put(ob, name, np.minimum(v, extra - wide))


def add_shapes(ob, uv, shade, half):
    """Adds shadow shapes set by hand to those already drawn on the mesh (folds)."""
    old = {}
    for name in ("shade", "half"):
        old[name] = np.empty(len(uv), dtype=np.float32)
        ob.data.attributes[name].data.foreach_get("value", old[name])
    tk.shapes(ob, uv, shade=shade, half=half)
    for name, before in old.items():
        now = np.empty(len(uv), dtype=np.float32)
        ob.data.attributes[name].data.foreach_get("value", now)
        tk.put(ob, name, np.minimum(before, now))


REACH = 0.74        # how far the shadow side of the clothes comes round to the front (1 = as given in the edges; smaller = more shadow)


def flank(rig, ob, edge, cx=0.0, cy=0.0, back=-140, wide=15, extra=()):
    """Shadow side of clothes set by hand: everything on the figure's left of `edge` = [(degrees, z), ...] from top to bottom
    (0 front, 90 = figure's left), plus a strip at the back. `wide` = width of the half tone in degrees. extra = more polygons (degrees, z)."""
    edge = [(a * REACH if a > 0 else a, z) for a, z in edge]
    co = tk.coords(ob) / rig.k
    deg = lambda q: [(0.0026 * a, z) for a, z in q]
    uv = np.stack([0.0026 * np.degrees(np.arctan2(co[:, 0] - cx, cy - co[:, 1])), co[:, 2]], 1)
    top, low = edge[0][1], edge[-1][1]
    half = [(a - wide * (1.35 if i % 2 else 0.6), z) for i, (a, z) in enumerate(edge)]
    strip = lambda b: [(-190, top), (b, top), (b - 9, (top + low) / 2), (b, low), (-190, low)]
    add_shapes(ob, uv, [deg([*edge, (190, low), (190, top)]), deg(strip(back)), *map(deg, extra)], [deg([*half, (190, low), (190, top)]), deg(strip(back + wide * 0.7))])
    return ob


def under_side(rig, ob, x):
    """Shadow on the lower side of gloves, bands and plates on the arm, set by hand."""
    co = tk.coords(ob) / rig.k
    dx, dz = co[:, 0] * x - SHX, co[:, 2] - SHZ
    along, off = (dx - dz) * A45, (dx + dz) * A45
    line = lambda s: [(-0.3, -0.08 + s), (0.05, -0.1 + s), (0.3, -0.07 + s), (0.4, -0.1 + s), (0.47, -0.07 + s), (0.8, -0.1 + s), (0.8, -0.4), (-0.3, -0.4)]
    add_shapes(ob, np.stack([along, 0.1 * np.arctan2(off, -(co[:, 1] - 0.015))], 1), [line(0)], [line(0.045)])
    return ob


def bare_arms(rig, name, skin, b):
    """Bare arms: separate muscles with thick ink and a hard shadow below every one."""
    for s, x in (("L", 1), ("R", -1)):
        q, m = arm_muscles(x, b)
        # drawn muscle lines: (way along the arm, degrees around it: 0 front, 90 outer side, -90 inner side), snapped onto the skin
        on = lambda *pts: [arm_at(x, d, 0.09 * math.sin(math.radians(a)), -0.09 * math.cos(math.radians(a))) for d, a in pts]
        paths = [(on((0.04, -30), (0.085, 5), (0.12, 38), (0.143, 72)), [0.0026, 0.006, 0.0062, 0.003]),      # shoulder muscle, front edge
                 (on((0.05, 165), (0.1, 130), (0.143, 88)), [0.0026, 0.006, 0.003]),                        # and back edge; they meet in a point
                 (on((0.165, 66), (0.2, 58), (0.245, 60)), [0.0026, 0.0056, 0.0026]),                         # between biceps and triceps
                 (on((0.275, 78), (0.32, 58), (0.38, 44), (0.435, 40)), [0.0026, 0.006, 0.0054, 0.0026])]     # forearm, outer side; short strokes on their own read as scratches
        arm = melted(rig, name + s, q + m, skin, ["clav" + s, "arm" + s, "fore" + s], quiet=range(len(q + m)), voxel=0.003, smooth=5, line=0.0055, ink=0.005, snap=True, paths=paths)
        limb_shapes(rig, arm, x)
        bm = bmesh.new()                                       # the part inside the clothes is taken away
        bm.from_mesh(arm.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if ((abs(v.co.x) / rig.k - SHX) - (v.co.z / rig.k - SHZ)) * A45 < -0.012 or (abs(v.co.x) / rig.k < 0.212 and v.co.z / rig.k < 1.49)], context="VERTS")
        bm.to_mesh(arm.data)
        bm.free()


def armholes(rig, mat, radius, sides="LR", under="#33404f"):
    """Clean edge of the clothes at the shoulder: a stiff band around the arm with flat ends; the lower half of the inner end has the colour of the cloth under it."""
    n = 48
    for s, x in [q for q in (("L", 1), ("R", -1)) if q[0] in sides]:
        vs = [arm_at(x, d, 0.008 + r * math.cos(2 * math.pi * k / n), 0.006 + r * math.sin(2 * math.pi * k / n))
              for d, r in ((-0.05, radius * 0.93), (-0.045, radius * 0.97), (-0.03, radius), (-0.0065, radius), (-0.004, radius * 0.97), (-0.004, radius * 0.94)) for k in range(n)]
        vs = [V((x * max(abs(v[0]), 0.155 + 0.055 * min(1.0, max(0.0, (1.46 - v[2]) / 0.05))), v[1], v[2])) for v in vs]      # the hidden end stops inside the clothes and cannot show in a neckline
        fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(5) for k in range(n)]
        half = [[(k + o) % n for k in range(n // 2 + 1)] for o in (n // 4, 3 * n // 4)]
        low, top = sorted(half, key=lambda h: sum(vs[k][2] for k in h))
        fs += [tuple(reversed(top)), tuple(range(5 * n, 6 * n))]
        rig.skin(tk.make("ArmholeEnd" + s, [([vs[k] for k in low], [tuple(reversed(range(len(low))))])], tk.flat("Under" + under, under)), ["clav" + s, "arm" + s])
        band = tk.draw(tk.make("Armhole" + s, [(vs, fs)], mat, line=0.0055))
        tk.put(band, "ink", [q for q in (0.05, 0.05, 0.0195, -0.0012, -0.003, 0.003) for _ in range(n)])          # a line on the open edge itself, so that it follows every pose
        under_side(rig, rig.skin(band, ["clav" + s, "arm" + s]), x)


def seams(rig, pairs, width=0.0036):
    """Ink where one part disappears into another (skin into a wristband, glove into its cuff): the contour lies inside the other part there and cannot be seen.
    pairs = {"part that gets the line": ("neighbour", ...)}, names as in `melted`; run it before `reshape`.
    Only for parts on the same bone: across a joint give the line to the stiff part (the band, not the arm), otherwise it drifts."""
    parts = {o.name.split(".")[0]: o for o in rig.ob.children if o.type == "MESH"}
    for name, others in pairs.items():
        ob = parts[name]
        co, ink = tk.coords(ob), np.empty(len(ob.data.vertices), dtype=np.float32)
        ob.data.attributes["ink"].data.foreach_get("value", ink)
        trees = [tk.bvh_of(parts[o]) for o in others]
        for i, v in enumerate(ob.data.vertices):
            for t in trees:
                hit = t.find_nearest(v.co, 0.03)
                if hit[0]:                                     # distance along the surface, not through the air: flat crossings would give a broad line
                    slope = max(0.3, math.sqrt(max(0.0, 1 - v.normal.dot(hit[1]) ** 2)))
                    ink[i] = min(ink[i], hit[3] / slope - width * rig.k)
        tk.put(ob, "ink", np.clip(ink, -0.01, 0.05))


def band(name, mat, at, start, end, radius, narrow=0.87):
    """Stiff ring with flat ends and a line on the edge at `start`; the line belongs to the ring, so it follows every pose.
    at(way, across, forward) = point on the limb."""
    n, away = 48, 1 if end > start else -1
    rings = ((start, 0.94, 0.003), (start, 0.97, -0.003), (start + away * 0.004, 1.0, -0.003), (start + away * 0.026, 1.0, 0.0195), (end - away * 0.004, narrow + 0.03, 0.05), (end, narrow, 0.05))      # way, radius, ink
    vs = [at(d, radius * r * math.cos(2 * math.pi * k / n), radius * r * math.sin(2 * math.pi * k / n)) for d, r, _i in rings for k in range(n)]
    fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    ob = tk.draw(tk.make(name, [(vs, fs)], mat, line=0.005))
    tk.put(ob, "ink", [i for _d, _r, i in rings for _ in range(n)])
    return ob


def shell_plate(name, mat, centre, radii, up, rim=0.024, cut=92, drop=0.035, line=0.0055):
    """Hard domed plate (shoulder guard) with a clean edge: radii = (across, front to back, height), up = where it points, rim = width of the trim,
    drop = how far the edge comes down at the front and back (a flat edge is seen as a straight bar from the front).
    The trim is region < 0 (colour `inner` of the material); the contour on the edge belongs to the plate, so it stays clean over whatever lies below."""
    n, c, up = 72, V(centre), V(up).normalized()
    back = V((0, 1, 0))
    side = back.cross(up).normalized()
    at = lambda t, a, r=1.0: c + side * (radii[0] * r * math.sin(t) * math.cos(a)) + back * (radii[1] * r * math.sin(t) * math.sin(a)) + up * (radii[2] * (math.cos(t) - (1 - r)) - drop * math.sin(t) ** 2 * math.sin(a) ** 2)
    ts = [math.radians(cut) * i / 60 for i in range(1, 61)]
    rows = [(at(t, 0), [at(t, 2 * math.pi * k / n) for k in range(n)]) for t in ts]
    way = [0.0]
    for (a, _r), (b, _q) in zip(rows, rows[1:]):
        way.append(way[-1] + (b - a).length)
    left = [way[-1] - w for w in way]                          # distance to the edge
    vs = [at(0, 0)] + [v for _a, r in rows for v in r] + [at(ts[-1], 2 * math.pi * k / n, q) for q in (0.985, 0.9) for k in range(n)]
    left = [9.0] + [d for d in left for _ in range(n)] + [0.0] * (2 * n)
    ring = lambda i, k: 1 + i * n + k % n
    fs = [(0, ring(0, k), ring(0, k + 1)) for k in range(n)] + [(ring(i, k), ring(i + 1, k), ring(i + 1, k + 1), ring(i, k + 1)) for i in range(len(rows) + 1) for k in range(n)]
    fs.append(tuple(ring(len(rows) + 1, k) for k in range(n)))
    ob = tk.draw(tk.make(name, [(vs, fs)], mat, line=line))
    left = np.array(left)
    ink = np.minimum(np.abs(left - rim) - 0.0022, left - 0.002)
    ink[-2 * n:] = 0.02                                        # the inside is dark, but not a black wedge
    tk.put(ob, "ink", np.clip(ink, -0.01, 0.05))
    inside = np.full(len(left), 0.05)
    inside[-2 * n:] = -0.05
    tk.put(ob, "shade", inside)
    t = np.array([0.0] + [q for q in ts for _ in range(n)] + [3.0] * (2 * n))
    a = np.array([0.0] + [k * 360 / n for _ in ts for k in range(n)] + [0.0] * (2 * n))
    tk.put(ob, "gleam", np.maximum(np.abs(np.degrees(t) - 50) - 7 * np.clip(1 - ((a - 262) / 42) ** 2, -1, 1), 0 * t - 50) * 0.002)      # curved highlight on the front
    tk.put(ob, "region", np.clip(left - rim, -0.05, 0.05))
    return ob


def strap(name, mat, pts, width, thick=0.016, lines=(), tilt=0.0):
    """Flat strap along pts, running front to back over the shoulder; lines = places (0..1) of the seams across it; tilt = slope towards the arm."""
    P = [V(p) for p in pts]
    for _ in range(4):                                         # rounded path
        P = [P[0]] + [q for a, b in zip(P, P[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))] + [P[-1]]
    out = 1 if P[0].x > 0 else -1
    low, high = min(q.z for q in P), max(q.z for q in P)
    prof = [(-0.5, -0.5), (-0.5, 0.3), (-0.42, 0.5), (0.42, 0.5), (0.5, 0.3), (0.5, -0.5)]
    prof = [(a + (c - a) * t / 6, b + (d - b) * t / 6) for (a, b), (c, d) in zip(prof, prof[1:] + prof[:1]) for t in range(6)]
    vs, way, n = [], [0.0], len(prof)
    for i, q in enumerate(P):
        across = V((1, 0, -tilt * out * ((q.z - low) / (high - low)) ** 2)).normalized()      # flat on the chest, sloping only on the shoulder
        along = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        up = across.cross(along).normalized()
        up = up if up.dot(V((0, 0, 1))) >= 0 or abs(up.z) < 0.2 and up.y * (q.y or 1) > 0 else -up
        vs += [q + across * (a * width) + up * (b * thick) for a, b in prof]
        way.append(way[-1] + ((P[i + 1] - q).length if i + 1 < len(P) else 0))
    fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)]
    fs += [tuple(range(n)), tuple(range(len(vs) - n, len(vs)))]
    ob = tk.draw(tk.make(name, [(vs, fs)], mat, line=0.0055))
    w = np.array([q for q in way[:len(P)] for _ in range(n)])
    if lines:
        tk.put(ob, "ink", np.clip(np.min([np.abs(w - way[-1] * t) for t in lines], axis=0) - 0.0024, -0.01, 0.05))
    a = np.tile([q[0] for q in prof], len(P)) * out * width
    tk.put(ob, "half", np.clip((0.0 if out > 0 else 0.022) - a, -0.05, 0.05))
    return ob


def cuff(rig, name, mat, bone, x, start, end, radius):
    """Band around the forearm, line on the edge towards the elbow."""
    return under_side(rig, rig.skin(band(name, mat, lambda d, a, b: arm_at(x, d, 0.003 + a, b), start, end, radius), bone), x)


def torso_muscles():
    quiet = [ell((0, 0.02, 1.28), (0.175, 0.11, 0.17)), ell((0, 0.01, 1.08), (0.112, 0.08, 0.16)), ell((0, 0, 0.95), (0.135, 0.1, 0.09)),
             tube([(0, 0.022, 1.42), (0, 0.012, 1.62)], [0.09, 0.08])]
    mus = []
    for x in (1, -1):
        mus += [ell((x * 0.104, -0.055, 1.35), (0.118, 0.058, 0.076), (0.3 * x, 0.22, 1)),              # chest
                ell((x * 0.15, 0.05, 1.27), (0.07, 0.08, 0.16), (0.42 * x, 0, 1)),                     # side of the back
                tube([(x * 0.05, 0.045, 1.57), (x * 0.115, 0.04, 1.505), (x * 0.23, 0.025, 1.46)], [0.05, 0.066, 0.058]),   # neck to shoulder
                tube([(x * 0.072, 0.0, 1.575), (x * 0.044, -0.042, 1.51), (x * 0.013, -0.066, 1.452)], [0.024, 0.02, 0.014], n=12),
                ell((x * 0.092, -0.024, 1.12), (0.038, 0.056, 0.1), (0.2 * x, 0, 1))]
        for i, z in enumerate((1.215, 1.15, 1.085)):
            mus.append(ell((x * 0.033, -0.068 + 0.002 * i, z), (0.038, 0.03, 0.038)))
    return quiet, mus


def fist(x):
    """Large closed fist."""
    o = lambda d, off, y: arm_at(x, 0.54 + d * 1.0, off, y)
    ax = (x * A45, 0, -A45)
    p = [ell(o(0.055, 0.004, 0.0), (0.046, 0.058, 0.06), ax)]
    for i in range(4):
        y = -0.048 + i * 0.031
        c = 0.006 * (1.5 - abs(i - 1.5))
        p.append(tube([o(0.075, 0.034, y), o(0.118 + c, 0.026, y), o(0.128 + c, -0.012, y), o(0.1, -0.04, y)], [0.017, 0.0185, 0.018, 0.016], n=12))
    p.append(tube([o(0.035, -0.02, -0.055), o(0.08, -0.045, -0.062), o(0.115, -0.05, -0.03)], [0.02, 0.019, 0.016], n=12))
    w = arm_at(x, 0.54)
    return [([w + (v - w) * 1.2 for v in vs], fs) for vs, fs in p]


def grip(rig, side, y):
    """Point inside the closed fist (rest position of the finished figure): y runs along the row of fingers, -0.07 = beside the thumb, 0.07 = beside the little finger."""
    x = 1 if side == "L" else -1
    p = arm_at(x, 0.54 + 1.2 * 0.088, 1.2 * -0.008, 1.2 * y)
    return rig.fit(p * rig.k) if rig.fit else p * rig.k


def hands(rig, mat, by_hand=False):
    for s, x in (("L", 1), ("R", -1)):
        p = fist(x)
        ob = tk.draw(tk.make("Hand" + s, p, mat, voxel=0.0036, smooth=3, line=0.005), p, line=0.0042, carve=0.009)
        between = np.empty(len(ob.data.vertices), dtype=np.float32)
        ob.data.attributes["shade"].data.foreach_get("value", between)
        rig.skin(ob, "hand" + s)
        tk.put(ob, "between", between)                         # kept for another light in single shots (`limb_shapes(turn=)`)
        if by_hand:
            limb_shapes(rig, ob, x, between)


def dense(pts, w, n=8):
    """The same brush line with n times as many points."""
    pts = [V(q) for q in pts]
    fine = [(a.lerp(b, t / n), u + (v - u) * t / n) for a, b, u, v in zip(pts, pts[1:], w, w[1:]) for t in range(n)] + [(pts[-1], w[-1])]
    return [q for q, _u in fine], [u for _q, u in fine]


def melted(rig, name, parts, mat, bones, quiet=(), voxel=0.006, smooth=3, line=0.005, cut=False, ink=0.0042, snap=False, **drawing):
    ob = tk.make(name, parts, mat, voxel=voxel, smooth=smooth, line=line)
    if cut:
        ob["cut"] = True
    if quiet == "all" or snap:                                 # drawn folds lie exactly on the finished, smoothed surface
        skin = tk.bvh_of(ob)
        for key in ("paths", "wedges"):
            if key in drawing:
                if snap:                                       # enough points that the line follows the curved skin without gaps
                    drawing[key] = [dense(pts, w) for pts, w in drawing[key]]
                drawing[key] = [([skin.find_nearest(V(q))[0] for q in pts], w) for pts, w in drawing[key]]
    tk.draw(ob, parts if quiet != "all" else None, quiet if quiet != "all" else (), line=ink, **drawing)
    return rig.skin(ob, bones)


def folds(parts, axis, lines, w=0.0055, wedge=0.026):
    """Cloth folds: tapering ink line with a shadow wedge beside it. lines = [((deg, z), (deg, z), ...)], thick end first."""
    P, W = [], []
    for ln in lines:
        fine = []
        for a, b in zip(ln, ln[1:]):
            fine += [(a[0] + (b[0] - a[0]) * t / 5, a[1] + (b[1] - a[1]) * t / 5) for t in range(5)]
        fine.append(ln[-1])
        pts = tk.on_surface(parts, axis, fine)
        n = len(pts) - 1
        P.append((pts, [w * (1 - i / n) ** 0.7 + 0.0004 for i in range(n + 1)]))
        low = tk.on_surface(parts, axis, [(a, z - 0.006) for a, z in fine])
        W.append((low, [wedge * math.sin(math.pi * min(1, 0.15 + i / n * 0.85)) for i in range(n + 1)]))
    return dict(paths=P, wedges=W)


def cloth(sections, gathers=(), n=96, steps=7, power=2.3):
    """Loose cloth around a limb or the body, standing off it: sections = (z, centre x, half width, front, back), smoothly joined.
    gathers = (z, height, count, depth, phase): pleats around the cloth where it is gathered (belt, boot top); they make the outline uneven."""
    P = np.array(sections, float)
    z = np.concatenate([np.linspace(a, b, steps, endpoint=False) for a, b in zip(P[:-1, 0], P[1:, 0])] + [[P[-1, 0]]])
    q = (z - P[0, 0]) / (P[-1, 0] - P[0, 0])
    soft = lambda c: np.convolve(np.pad(np.interp(z, P[:, 0], P[:, c]), 2, mode="edge"), [0.1, 0.22, 0.36, 0.22, 0.1], "valid")
    cx, hw, fr, bk = (soft(c) for c in (1, 2, 3, 4))
    vs, fs = [], []
    for i in range(len(z)):
        for k in range(n):
            a = 2 * math.pi * k / n
            c, d = math.cos(a), math.sin(a)
            r = 1.0
            for gz, gh, cnt, depth, ph in gathers:
                w = math.cos(cnt * a + ph + 1.3 * math.sin(2 * a + ph))
                r += depth * math.exp(-((z[i] - gz) / gh) ** 2) * (abs(w) ** 0.6 * (1 if w > 0 else -1))
            e = 2 / power
            x = math.copysign(abs(c) ** e, c) * hw[i] * r
            y = (abs(d) ** e) * (bk[i] if d > 0 else -fr[i]) * r
            vs.append(V((cx[i] + x, y, z[i])))
    for i in range(len(z) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            fs.append((a, b, b + n, a + n))
    fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    return vs, fs


FOLD = 0.6          # width of the shadow beside a fold; wide filled wedges read as stains or holes


def drape(parts, axis, shades, lines=()):
    """Drawn cloth: shades = (points, width): large pointed shadow shapes with an ink line along their upper edge; lines = plain short creases.
    Points = (degrees, z), thick end first. Let the thick end begin at a hem, the waist, the crotch or the hollow of the knee: folds that float in the cloth read as stains."""
    P, W = [], []
    for pts, wide in [*shades, *((ln, 0) for ln in lines)]:
        wide *= FOLD
        fine = [tuple(np.array(a) + (np.array(b) - np.array(a)) * t / 8) for a, b in zip(pts, pts[1:]) for t in range(8)] + [pts[-1]]
        on = tk.on_surface(parts, axis, fine)
        n = len(on) - 1
        thick = [0.0075 * (1 - i / n) ** 0.6 + 0.0004 for i in range(n + 1)]
        keep = max(2, sum(q > 0.0032 for q in thick))          # stops before the line gets thinner than the mesh and breaks into dashes
        P.append((on[:keep], thick[:keep]))
        if wide:
            W.append((tk.on_surface(parts, axis, [(a, z - wide * 0.22) for a, z in fine]), [wide * min(1, 0.8 + 4 * i / n) * (1 - i / n) ** 0.75 for i in range(n + 1)]))
    return dict(paths=P, wedges=W, snap=True)


def proportions(shoulders=0.0, legs=1.0, neck=0.0):
    """Function for Rig.reshape: shoulders = metres each shoulder moves inwards, legs = length of the legs, neck = metres the neck gets longer."""
    ease = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, t)))

    def fit(p):
        x = abs(p.x)
        arm = ease((x - 0.3) / 0.05)
        inwards = shoulders * ease((x - 0.09) / 0.15) * max(arm, ease((p.z - 1.0) / 0.12))
        lift = (legs - 1) * 0.82 * (arm + (1 - arm) * min(1.0, max(0.0, (p.z - 0.11) / 0.82)))
        lift += neck * ease((p.z - 1.47) / 0.08) * (1 - ease((x - 0.12) / 0.08) * (p.z < 1.6))
        return V((p.x - math.copysign(inwards, p.x), p.y, p.z + lift))
    return fit
