"""A lake as a set, with boat, bucket and fish, and the shapes they are made of (runs in Blender).

    lake.stage("day", shots=SHOTS)      # instead of picturebook.stage(): first line of build(); a shot may carry "mood": "evening"
    boat = lake.boat()
Shapes for your own things: loft (skin over rings of points), lathe (turned on a potter's wheel), plank (straight board).
"""
import math
import random

import bmesh
import bpy

from scripts import scene_helpers as h
from scripts import watercolor as w
from scripts.picturebook import MOODS, pair


# ------------------------------------------------------------------ shapes
def loft(name, rings, mat, line=.010, mask=None):
    """Closed skin over rings of points (all the same length); first and last ring are closed."""
    n = len(rings[0])
    vs = [p for r in rings for p in r]
    fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rings) - 1) for j in range(n)]
    fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    o = w.mesh(name, vs, fs, mat)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    if mask:
        o.data.attributes.new("mask", "FLOAT", "POINT").data.foreach_set("value", [float(mask(*v.co)) for v in o.data.vertices])
    if line:
        w.outline(o, line, seed=len(name))
    return o


def lathe(name, profile, mat, line=.007, seg=28):
    """Turned shape: profile = [(radius, z), ...] around the z axis."""
    return loft(name, [[(r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z) for j in range(seg)] for r, z in profile], mat, line)


def plank(name, centre, size, mat, line=.007):
    x, y, z = centre
    a, b, c = size
    ring = lambda u: [(u, y + sy * b, z + sz * c) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]    # noqa: E731
    o = loft(name, [ring(x - a + 2 * a * i / 8) for i in range(9)], mat, line)
    for p in o.data.polygons:
        p.use_smooth = False
    return o


def empty(name, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.rotation_mode = "QUATERNION"
    return o


# ------------------------------------------------------------------ things
def boat(paint=("#a9c0bd", "#6f8794"), stripe="#b5584a"):
    """Rowing boat, 3 m, along x, the bow at +x; origin on the water line in the middle. Returns the empty that carries everything: make it
    the parent of who sits in it (seats at x = -.62 and .28, z = .20, for the fisherman .24; deck at the bow x = 1.02, z = .42) and rock it."""
    root = empty("Boat")
    paint = w.wash("BoatPaint", *pair(paint), 2.2, second=stripe)
    wood = w.wash("Wood", "#c69a6c", "#94705c", 4)
    rings, outer = [], []
    half = lambda u: max(.012, .50 * (1 - abs(u) ** 2.7) ** .75)                    # noqa: E731
    rim = lambda u: .355 + .17 * abs(u) ** 2.2 + (.05 * u if u > 0 else 0)           # noqa: E731
    keel = lambda u: -.14 + .22 * abs(u) ** 3                                       # noqa: E731
    pw = lambda v, e: math.copysign(abs(v) ** e, v)                                 # noqa: E731
    for i in range(41):
        u = -1 + 2 * i / 40
        x, b, r, k = 1.5 * u, half(u), rim(u), keel(u)
        b2 = max(.004, b - .035)
        out = [(x, -b * pw(math.cos(a), .75), r - (r - k) * math.sin(a) ** .75) for a in (math.pi * j / 18 for j in range(19))]
        inn = [(x, b2 * pw(math.cos(a), .75), r - (r - k - .04) * math.sin(a) ** .75) for a in (math.pi * j / 18 for j in range(19))]
        rings.append(out + inn)
        outer.append((x, b, r, k))
    parts = [loft("Hull", rings, paint, .012, mask=lambda x, y, z: 1.0 if z > rim(x / 1.5) - .085 else 0.0)]
    pen = w.flat("Pen", w.INK)
    for share in (.42, .72):                                                        # plank lines on the front side
        pts = [(x, -b * (1 - share ** 3) ** .55 - .004, r - (r - k) * share * .8) for x, b, r, k in outer[2:-2:2]]
        parts.append(w.tube("PlankLine", pts, [.0035] * len(pts), pen, line=0, seg=6))
    for x, a, z, b in ((-.62, .15, .185, .33), (.28, .13, .185, .46), (1.02, .17, .40, .19)):    # thwarts and the small deck at the bow
        parts.append(plank("Thwart", (x, 0, z), (a, b, .018), wood))
    for o in parts:
        o.parent = root
    return root


def bucket(parent=None):
    """Tin bucket, 25 cm high, origin at its bottom."""
    o = lathe("Bucket", [(.085, 0), (.112, .23), (.120, .235), (.120, .247), (.106, .245), (.080, .02), (.02, .018)], w.wash("Tin", "#a7b3bd", "#7c8398", 6, bloom=.5))
    o.parent = parent
    o.rotation_mode = "QUATERNION"
    return o


def fish(name="Fish", parent=None, size=1.0, color="#e2694d"):
    """Fish along x (head at +x), about 24 cm. Returns the empty that carries it."""
    root = empty(name, parent)
    mat = w.wash("Fish", *pair(color), 9, bloom=.4)
    parts = [w.blob("FishBody", (0, 0, 0), (.090, .026, .042), mat, line=.0045, seg=26, rings=16),
             w.blob("FishTail", (-.108, 0, .022), (.036, .008, .016), mat, rot=(0, .65, 0), line=.0038, seg=16, rings=10),
             w.blob("FishTail", (-.108, 0, -.022), (.036, .008, .016), mat, rot=(0, -.65, 0), line=.0038, seg=16, rings=10),
             w.blob("FishFin", (-.005, 0, .040), (.034, .006, .014), mat, line=.0035, seg=16, rings=10)]
    for s in (-1, 1):
        parts += [w.blob("FishEye", (.056, .021 * s, .010), (.0105, .006, .0105), w.flat("Glint", "#ffffff"), line=.002, seg=12, rings=8),
                  w.blob("FishPupil", (.058, .027 * s, .010), (.0055, .003, .0065), w.flat("EyeInk", "#33231b"), line=0, seg=10, rings=8)]
    for o in parts:
        o.parent = root
    root.scale = (size,) * 3
    return root


# ------------------------------------------------------------------ set
def _reeds(x, y, count, rng):
    green = [w.wash("Reed1", "#8fa36c", "#728a68", 3), w.wash("Reed2", "#a3a86a", "#86885f", 3)]
    head = w.wash("ReedHead", "#96694a", "#77534a", 8)
    for _ in range(count):
        a, b, z, lean = x + rng.gauss(0, .38), y + rng.gauss(0, .3), rng.uniform(.6, 1.35), rng.uniform(-.16, .16)
        w.tube("Reed", [(a, b, -.02), (a + lean * .3, b, z * .55), (a + lean, b, z)], [.014, .011, .004], rng.choice(green), .004, seg=6)
        if rng.random() < .3:
            w.blob("ReedHead", (a + lean * .95, b, z + .05), (.026, .026, .085), head, line=.005, seg=14, rings=10)


def stage(mood="day", shots=None, reeds=((-3.0, 2.2, 26), (3.9, 3.4, 22), (-6.5, 7.5, 24)), shade=True, seconds=30):
    """Water up to the hills, wet sky, reeds, light strokes that breathe, soft light and the paper finish. Call it first in build().
    shots: the SHOTS of the scene; "mood": "day", "evening" or "night" in a shot then changes the time of day from there on.
    reeds: (x, y, number) per clump; shade: the shadow of a boat lying at the origin."""
    w.reset()
    h.sky("#ffffff", .45)
    h.sun(source=(.45, -.65, .75), strength=3.0, color="#ffffff", softness=8)
    w.mesh("Lake", [(-60, -12, 0), (60, -12, 0), (60, 50, 0), (-60, 50, 0)], [(0, 1, 2, 3)], w.water_material(), False)
    w.backdrop(90, -75, 75, -6, 62)
    w.hills("HillFar", 70, -62, 62, -1, 11, w.layer_material("HillFar", "hill", .45), 3, .6)
    w.hills("HillMid", 60, -55, 55, -1, 6, w.layer_material("HillMid", "hill", .2), 11)
    w.hills("HillNear", 49, -48, 48, -1, 2.6, w.layer_material("HillNear", "hill"), 23, 2.0)
    rng = random.Random(4)
    for x, y, count in reeds:
        _reeds(x, y, count, rng)
    if shade:
        w.blob("BoatShade", (.05, -.22, -.004), (1.62, .62, .010), w.wash("BoatShade", "#7d9aab", "#6f86a0", 1.2), line=0)
    white = w.flat("Glimmer", w.PAPER)
    for _ in range(34):
        x, y, phase = rng.uniform(-4.5, 4.5), rng.choice((rng.uniform(-2.2, -.75), rng.uniform(1.0, 6))), rng.uniform(0, 6.3)
        o = w.blob("Glimmer", (x, y, .004), (rng.uniform(.10, .34), .010, .003), white, line=0, seg=16, rings=6)
        for f in range(1, int(seconds * h.FPS) + 7, 6):
            t = f / h.FPS
            o.scale.x, o.location.x = .65 + .45 * math.sin(1.3 * t + phase), x + .08 * math.sin(.6 * t + phase)
            o.keyframe_insert("scale", index=0, frame=f)
            o.keyframe_insert("location", index=0, frame=f)
    w.paper_finish()
    spans = []
    for s in shots or [{"dur": 1.0}]:
        mood = s.get("mood", mood)
        spans.append({"dur": s["dur"], "style": {**MOODS[mood], **s.get("style", {})}})
    w.variants_by_shot(spans)
