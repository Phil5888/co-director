"""Head of a figure: skull, drawn face, ears and hair (runs in Blender). Shapes are given in head coordinates (x, z from the chin).

`size(value)` sets the head size before a figure is built. The four expressions of the shared format are in moods.py."""
import math

import bmesh
import bpy
import numpy as np

from scripts import toonkit as tk
from scripts.toonkit import V, mirror, stroke, tube

# ---------------------------------------------------------------------------- Head
Z0 = 1.56                  # chin height
HS = 1.36                  # head size; each figure sets its own


def size(value):
    """Head size of the figure that is built next."""
    global HS
    HS = value


# wide skull, dent at the eyes, cheekbone, then straight down to a narrow chin: (z, half width, front, back)
HEAD = [(0.0, 0.0235, -0.088, -0.055), (0.0025, 0.0275, -0.0945, -0.045), (0.018, 0.0435, -0.0935, -0.016), (0.034, 0.0605, -0.0905, 0.014), (0.043, 0.0695, -0.09, 0.03),
        (0.062, 0.0775, -0.0895, 0.055), (0.076, 0.0795, -0.088, 0.07), (0.092, 0.0795, -0.0865, 0.082), (0.112, 0.0845, -0.0905, 0.092),
        (0.14, 0.087, -0.0915, 0.1), (0.172, 0.083, -0.084, 0.1), (0.2, 0.07, -0.066, 0.088), (0.222, 0.046, -0.036, 0.062), (0.234, 0.015, -0.005, 0.03)]


def curve(pts, steps=5, closed=True):
    """Smooth line through points (x, z)."""
    n, out = len(pts), []
    get = (lambda i: pts[i % n]) if closed else (lambda i: pts[min(max(i, 0), n - 1)])
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = (np.array(get(i + k)) for k in (-1, 0, 1, 2))
        for t in np.arange(steps) / steps:
            out.append(tuple(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    return out if closed else out + [tuple(pts[-1])]


def inset(poly, d):
    """The same shape, smaller by d all around."""
    P, out = [V((x, z, 0)) for x, z in poly], []
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(P, P[1:] + P[:1]))
    for i, q in enumerate(P):
        t = (P[(i + 1) % len(P)] - P[i - 1]).normalized()
        n = V((-t.y, t.x, 0)) * (1 if area > 0 else -1)
        out.append(((q + n * d).x, (q + n * d).y))
    return out


def sides(poly):
    return [poly, mirror(poly)]


# Slim face: every shadow is a shape set by hand in (u, z); u = way around the head, equal to x at the front, 0.17 at the ear
CALM_FACE = {
    "by_hand": True, "near": -1, "gape": 0.84, "shade_color": "#e7ae80", "skin": ("#ffd6aa", "#e7ae80", "#cd8152"), "fine": 0.62, "iris": "#b9782c", "crease": "#120c10",
    "shade": [[(0.1, 0.16), (0.106, 0.118), (0.1, 0.092), (0.117, 0.068), (0.104, 0.044), (0.082, 0.02), (0.06, 0.003), (0.052, -0.004), (0.25, -0.004), (0.25, 0.045), (0.15, 0.05), (0.134, 0.072), (0.14, 0.098), (0.135, 0.16)],
              [(-0.112, 0.16), (-0.117, 0.118), (-0.112, 0.092), (-0.124, 0.068), (-0.113, 0.044), (-0.092, 0.02), (-0.068, 0.003), (-0.058, -0.004), (-0.25, -0.004), (-0.25, 0.045), (-0.15, 0.05), (-0.137, 0.072), (-0.142, 0.098), (-0.135, 0.16)],
              [(-0.12, 0.152), (0.12, 0.152), (0.1, 0.136), (0.03, 0.1385), (-0.04, 0.1415), (-0.1, 0.138)],
              *sides([(0.022, 0.0685), (0.04, 0.0645), (0.062, 0.0705), (0.042, 0.068)]), [(-0.006, 0.02), (0.007, 0.02), (0.002, 0.0155)]],
    "half": [[(0.064, 0.15), (0.077, 0.112), (0.067, 0.082), (0.074, 0.06), (0.052, 0.03), (0.034, -0.004), (0.25, -0.004), (0.25, 0.16)],
             [(-0.084, 0.15), (-0.094, 0.112), (-0.085, 0.082), (-0.092, 0.06), (-0.068, 0.028), (-0.046, -0.004), (-0.25, -0.004), (-0.25, 0.16)],
             *sides([(0.002, 0.096), (0.009, 0.1), (0.0145, 0.113), (0.005, 0.107)]), [(0.004, 0.08), (0.012, 0.074), (0.0165, 0.052), (0.0105, 0.044), (0.005, 0.05)]],
    "gleam": [[(-0.042, 0.0625), (-0.068, 0.0665), (-0.074, 0.059), (-0.062, 0.0605), (-0.05, 0.0555)]],
    "eye": [(0.0115, 0.0765), (0.0125, 0.0805), (0.03, 0.092), (0.05, 0.1015), (0.066, 0.1055), (0.0615, 0.0895), (0.053, 0.0805), (0.034, 0.0755)],
    "pupil": (0.029, 0.086, 0.0062, 0.0074),
    "ink": {"Brow": [(0.0045, 0.076), (0.005, 0.0865), (0.024, 0.099), (0.046, 0.111), (0.067, 0.1175), (0.083, 0.1085), (0.067, 0.104), (0.05, 0.099), (0.03, 0.09), (0.0125, 0.081)]},
    "marks": [],      # scars, beard, face paint of a character: (polygon (x, z), colour, layer); e.g. a scar through the brow in the colour of the skin
    "lines": [([(0.0115, 0.0765), (0.034, 0.0752), (0.053, 0.08), (0.0618, 0.0893), (0.0665, 0.105)], [0.0008, 0.0018, 0.002, 0.0026, 0.0034]), ([(0.018, 0.0705), (0.036, 0.0675), (0.06, 0.073)], [0.0004, 0.002, 0.0003]),
              ([(0.0032, 0.09), (0.005, 0.108)], [0.0018, 0.0003]), ([(0.0085, 0.094), (0.0125, 0.1095)], [0.0014, 0.0003])],
    "bones": [], "creases": [],
    "middle": [([(-0.0165, 0.0252), (-0.013, 0.0266), (0.002, 0.0272), (0.0145, 0.0266), (0.0165, 0.0258)], [0.0006, 0.0017, 0.0015, 0.0017, 0.0005]), ([(-0.004, 0.0207), (0.005, 0.0207)], [0.0003, 0.0011])]}


# Broad face: wider planes, heavy straight brows
PROUD_FACE = {
    "by_hand": True, "near": 1, "gape": 0.8, "fine": 0.66, "iris": "#9a3040", "crease": "#120c10", "shade_color": "#d39f70", "skin": ("#f3c496", "#d39f70", "#b06a42"),
    "shade": [[(0.094, 0.17), (0.099, 0.126), (0.091, 0.1), (0.109, 0.07), (0.095, 0.046), (0.073, 0.02), (0.05, -0.004), (0.25, -0.004), (0.25, 0.045), (0.15, 0.05), (0.134, 0.072), (0.14, 0.098), (0.135, 0.17)],
              [(-0.108, 0.17), (-0.113, 0.126), (-0.106, 0.1), (-0.121, 0.07), (-0.108, 0.046), (-0.086, 0.02), (-0.06, -0.004), (-0.25, -0.004), (-0.25, 0.045), (-0.15, 0.05), (-0.137, 0.072), (-0.142, 0.098), (-0.135, 0.17)],
              *sides([(0.02, 0.0685), (0.044, 0.0655), (0.058, 0.0735), (0.04, 0.0685)]), [(-0.006, 0.021), (0.007, 0.021), (0.0005, 0.017)]],
    "half": [[(0.058, 0.185), (0.066, 0.13), (0.072, 0.108), (0.062, 0.08), (0.07, 0.06), (0.05, 0.03), (0.034, -0.004), (0.25, -0.004), (0.25, 0.185)],
             [(-0.082, 0.185), (-0.09, 0.13), (-0.094, 0.108), (-0.084, 0.08), (-0.09, 0.06), (-0.066, 0.028), (-0.046, -0.004), (-0.25, -0.004), (-0.25, 0.185)],
             *sides([(0.002, 0.096), (0.01, 0.1), (0.0165, 0.114), (0.0055, 0.108)]), [(0.004, 0.08), (0.013, 0.073), (0.018, 0.052), (0.0105, 0.044), (0.005, 0.05)]],
    "gleam": [[(-0.04, 0.0625), (-0.064, 0.0665), (-0.071, 0.059), (-0.06, 0.0605), (-0.048, 0.0555)]],
    "eye": [(0.0115, 0.0765), (0.013, 0.0805), (0.034, 0.0915), (0.054, 0.0975), (0.068, 0.0995), (0.0625, 0.0855), (0.05, 0.0785), (0.03, 0.0752)],
    "pupil": (0.0305, 0.0845, 0.0058, 0.0066),
    "ink": {"Brow": [(0.004, 0.0765), (0.0045, 0.0895), (0.022, 0.0995), (0.046, 0.1095), (0.07, 0.113), (0.08, 0.1015), (0.066, 0.0975), (0.052, 0.0955), (0.032, 0.0895), (0.0125, 0.081)]},
    "marks": [],
    "lines": [([(0.0115, 0.0765), (0.03, 0.0748), (0.05, 0.078), (0.0628, 0.0853), (0.0685, 0.099)], [0.0008, 0.002, 0.0022, 0.0028, 0.0036]), ([(0.017, 0.07), (0.036, 0.0672), (0.056, 0.0725)], [0.0004, 0.0022, 0.0003]),
              ([(0.003, 0.0905), (0.0045, 0.109)], [0.0019, 0.0003]), ([(0.0088, 0.0955), (0.0135, 0.111)], [0.0015, 0.0003]), ([(-0.0005, 0.079), (0.006, 0.0775)], [0.0018, 0.0003])],
    "bones": [], "creases": [],
    "middle": [([(-0.0205, 0.0245), (-0.016, 0.0265), (0.002, 0.0272), (0.0165, 0.0268), (0.02, 0.0252)], [0.0006, 0.0019, 0.0016, 0.0019, 0.0006]), ([(-0.0045, 0.0217), (0.0055, 0.0217)], [0.0003, 0.0012])]}


SLIM = 0.94                # width of the head
TALL = ((-0.1, 0.0, 0.066, 0.12, 0.6), (-0.1, 0.0, 0.079, 0.135, 0.627))     # height: the jaw is stretched most, the eyes less, the hair hardly


def place(x, y, z):
    """Head coordinates (from the chin) -> figure space."""
    return V((x * HS * SLIM, y * HS, float(np.interp(z, *TALL)) * HS + Z0))


def unplace(p):
    """Figure space -> head coordinates."""
    return p.x / HS / SLIM, p.y / HS, float(np.interp((p.z - Z0) / HS, TALL[1], TALL[0]))


def warp(p, face):
    """Where a point of the face goes. "Shout": the jaw swings down, the face gets longer, cheeks go hollow. "Snarl": cheeks and mouth corners push up."""
    x, y, z = unplace(p)
    ease = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1.0, max(0.0, t)))
    bump = lambda cx, cz, w, h_: math.exp(-((abs(x) - cx) / w) ** 2 - ((z - cz) / h_) ** 2) * ease(-y / 0.04)
    if face == "Shout":
        jaw = ease((0.043 - z) / 0.036) * ease((0.045 - y) / 0.085)
        hollow = bump(0.052, 0.042, 0.014, 0.016)
        return place(x * (1 - 0.07 * jaw - 0.03 * hollow), y + 0.005 * jaw + 0.004 * hollow, z - 0.017 * jaw)
    cheek = bump(0.047, 0.056, 0.018, 0.013)
    chin = ease((0.02 - z) / 0.02) * ease(-y / 0.05)
    return place(x * (1 + 0.03 * cheek), y - 0.006 * cheek - 0.002 * chin, z + 0.0055 * cheek + 0.002 * chin)


def up(parts):
    return [([place(*v) for v in p[0]], p[1]) for p in parts]


# relief of the face: (x, z, reach across, reach up, forwards), head coordinates
RELIEF = [(0.03, 0.121, 0.03, 0.0095, 0.0075), (0.0, 0.112, 0.012, 0.012, 0.004), (0.036, 0.091, 0.02, 0.012, -0.0075), (0.054, 0.066, 0.015, 0.010, 0.0065), (0.05, 0.04, 0.013, 0.013, -0.0075),
          (0.0, 0.031, 0.022, 0.014, 0.0055), (0.0, 0.007, 0.017, 0.007, 0.0045), (0.07, 0.125, 0.012, 0.018, -0.005)]


# ear in its own plane: (u, z), u = away from the head, z = height above the chin. Broad on top, narrow lobe, leaning back; in front it runs into the cheek.
EAR = [(-0.006, 0.098), (0.004, 0.1055), (0.014, 0.1145), (0.027, 0.12), (0.038, 0.1155), (0.0435, 0.103), (0.0415, 0.088), (0.033, 0.0715), (0.022, 0.057), (0.012, 0.0495), (0.004, 0.049), (-0.001, 0.054), (-0.006, 0.062)]
EAR_LIT = [[(0.005, 0.1035), (0.0145, 0.1125), (0.027, 0.1178), (0.035, 0.1145), (0.026, 0.1125), (0.0165, 0.106), (0.0105, 0.095)], [(0.004, 0.0555), (0.012, 0.0535), (0.0205, 0.0615), (0.013, 0.0625), (0.0065, 0.06)]]
EAR_DEEP = [[(0.0375, 0.1135), (0.042, 0.103), (0.04, 0.0885), (0.0318, 0.0725), (0.021, 0.0585), (0.012, 0.0512), (0.0205, 0.063), (0.0295, 0.0775), (0.036, 0.092), (0.038, 0.104)],
            [(0.0185, 0.1), (0.0255, 0.1075), (0.031, 0.1045), (0.0265, 0.1005), (0.0235, 0.0935), (0.0195, 0.0955)], [(0.0145, 0.078), (0.0215, 0.0785), (0.022, 0.0725), (0.015, 0.067), (0.0105, 0.0705)]]
EAR_LINES = [([(0.03, 0.094), (0.0325, 0.1035), (0.0265, 0.1092), (0.0188, 0.104), (0.0155, 0.0935), (0.0175, 0.086)], [0.0004, 0.0013, 0.0014, 0.0013, 0.0012, 0.0008]),
             ([(0.0165, 0.0865), (0.0235, 0.087), (0.025, 0.0795), (0.0205, 0.0712)], [0.0006, 0.0013, 0.0013, 0.0005]), ([(0.0182, 0.0985), (0.0215, 0.0925), (0.0278, 0.0915)], [0.0011, 0.001, 0.0003]),
             ([(0.0222, 0.0792), (0.0145, 0.0785), (0.0102, 0.0705), (0.0148, 0.0665), (0.021, 0.0705)], [0.0004, 0.0012, 0.0013, 0.0011, 0.0004])]


def ears(look):
    """Both ears as thin plates with drawn planes and strokes. Base tone = the half tone of the cheek beside them, so that they grow out of the face."""
    out = []
    for x in (1, -1):
        def on(u, z, w=0.0, x=x):
            at = float(np.interp(z, [h[0] for h in HEAD], [h[1] for h in HEAD])) - 0.003
            return place(x * (at + 0.62 * u + 0.78 * w), 0.002 + (z - 0.05) * 0.2 + 0.78 * u - 0.62 * w, z)
        rim, mid = curve(EAR), (0.019, 0.084)
        rings = [[on(mid[0] + (u - mid[0]) * k, mid[1] + (z - mid[1]) * k, w) for u, z in rim] for k, w in ((0.03, -0.005), (0.85, -0.005), (1.0, 0.0), (0.95, 0.004), (0.03, 0.004))]
        n = len(rim)
        fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(4) for j in range(n)] + [tuple(range(n)), tuple(range(4 * n, 5 * n))]
        ob = tk.make("Ears", [([q for g in rings for q in g], fs)], tk.flat("EarBase", look["skin"][1]), line=0.0046)
        g = ob.vertex_groups.new(name="Ink")                   # no contour in front, where the ear grows out of the cheek
        for i in range(5 * n):
            u, z = rim[i % n]
            g.add([i], min(1.0, max(0.0, (u + 0.001) / 0.012)) if z > 0.06 else min(0.8, max(0.0, (u + 0.004) / 0.01)), "REPLACE")
        out.append(ob)
        for name, polys, colour, layer in (("EarDeep", EAR_DEEP, look["skin"][2], 1), ("EarLit", EAR_LIT, look["skin"][0], 1.5), ("EarLine", [stroke(curve(q, closed=False), np.interp(np.linspace(0, 1, 5 * len(q) - 4), np.linspace(0, 1, len(q)), w)) for q, w in EAR_LINES], "#120c10", 2)):
            for q in polys:
                bm = bmesh.new()
                vv = [bm.verts.new(on(u, z, 0.004 + 0.0005 * layer)) for u, z in q]
                bmesh.ops.triangle_fill(bm, use_beauty=True, edges=[bm.edges.new((vv[i], vv[(i + 1) % len(vv)])) for i in range(len(vv))])
                me = bpy.data.meshes.new(name)
                bm.to_mesh(me)
                bm.free()
                me.materials.append(tk.flat(name, colour))
                d = bpy.data.objects.new(name, me)
                bpy.context.scene.collection.objects.link(d)
                out.append(d)
    return out


def head(rig, skin, look):
    """Head with a drawn face; shapes for the figure's left half in head coordinates (x, z from the chin)."""
    vs, fs = tk.loft(tk.smooth_sections(HEAD, 18), n=260, power=2.35)
    for v in vs:                                               # brow ridge, eye sockets, cheekbones, hollow cheeks, mouth and chin
        if v.y < 0:
            front = min(1.0, -v.y / 0.05)
            v.y -= front * sum(d * math.exp(-((abs(v.x) - x) / w) ** 2 - ((v.z - z) / h_) ** 2) for x, z, w, h_, d in RELIEF)
    face = tk.make("Head", up([(vs, fs)]), skin, line=0.0052)
    obs, bvh = [face], tk.bvh_of(face)
    P = lambda poly: [(q.x, q.z) for q in (place(x, 0, z) for x, z in poly)]
    if look.get("by_hand"):
        tk.draw(face)
        u = np.array([0.11 * math.atan2(v.x, -(v.y - 0.02)) for v in vs])
        tk.shapes(face, np.stack([u, np.array([v.z for v in vs])], 1), shade=look["shade"], half=look["half"], gleam=look["gleam"])
    else:
        tk.draw(face)                                          # painted shadow shapes go into the skin itself, so they get a half tone at the edge
        co = tk.coords(face)
        tk.put(face, "shade", np.clip(np.min([tk.poly_region(P(q), y_max=0.0)(co) for q in look["shades"]], axis=0), -0.05, 0.05))
    # nose with planes: narrow bridge, broad tip, wings, dark underside
    nz = [V(p) for p in ((0.0045, -0.09, 0.09), (-0.0045, -0.09, 0.09), (0.003, -0.112, 0.066), (-0.003, -0.112, 0.066), (0.0045, -0.1245, 0.0525), (-0.0045, -0.1245, 0.0525),
                         (0.0145, -0.091, 0.051), (-0.0145, -0.091, 0.051), (0.0, -0.119, 0.0475), (0.009, -0.09, 0.0445), (-0.009, -0.09, 0.0445), (0.0095, -0.086, 0.078), (-0.0095, -0.086, 0.078))]
    nf = [(0, 2, 3, 1), (2, 4, 5, 3), (0, 11, 2), (11, 6, 2), (2, 6, 4), (1, 3, 12), (12, 3, 7), (3, 5, 7), (4, 8, 5), (4, 6, 9, 8), (5, 8, 10, 7), (8, 9, 10), (0, 1, 12, 7, 10, 9, 6, 11)]
    nose = tk.make("Nose", up([(nz, nf)]), skin, line=0.0034)
    nose.data.polygons.foreach_set("use_smooth", [False] * len(nf))
    if look.get("by_hand"):                                    # small nose: only tip, shadow side and underside, no ridge line
        bpy.data.objects.remove(nose)
        nz = [V(p) for p in ((0, -0.09, 0.077), (0.0005, -0.1185, 0.0535), (0.0125, -0.088, 0.0505), (-0.0125, -0.088, 0.0505), (0, -0.09, 0.0425))]
        nose = tk.make("Nose", up([(nz, [(0, 1, 2), (0, 3, 1), (1, 3, 4), (1, 4, 2), (0, 2, 4), (0, 4, 3)])]), tk.flat("NoseLit", look["skin"][0]), line=0.0062)
        g = nose.vertex_groups.new(name="Ink")                 # contour only from the bridge to the tip; it fades out where the nose grows out of the cheek
        for v in nose.data.vertices:
            q = unplace(v.co)
            g.add([v.index], 1.0 if q[1] < -0.11 else 0.3 if q[2] > 0.07 else 0.0, "REPLACE")
        nose.data.polygons.foreach_set("use_smooth", [False] * 6)
        nose.data.materials.append(tk.flat("NoseHalf", look["skin"][1]))
        nose.data.materials.append(tk.flat("NoseDeep", look["skin"][2]))
        for q in nose.data.polygons:
            c = sum((nose.data.vertices[k].co for k in q.vertices), V()) / 3
            q.material_index = 2 if q.normal.z < -0.5 else 1 if q.normal.x > 0.2 else 0
        tip, inkm = V(nz[1]), tk.flat("NoseInk", "#120c10")
        for x in (1, -1):                                      # lower edge of the wing, thick at the tip, and the short line of the nostril back towards the middle
            wing, mid = V((x * 0.0112, -0.0915, 0.0503)), V((x * 0.0035, -0.0945, 0.0455))
            obs.append(tk.make("NoseLine", up([tube([tip.lerp(wing, t) for t in (0, 0.35, 0.7, 1)], [0.0008, 0.0008, 0.0007, 0.0003], n=8),
                                               tube([wing, wing.lerp(mid, 0.5), mid], [0.0005, 0.0006, 0.0002], n=8)]), inkm, line=0))
        obs.append(nose)
    else:
        obs.append(tk.draw(nose))
    obs += ears(look)
    white, dark = tk.flat("EyeWhite", "#ffffff"), tk.flat("EyeInk", "#120c10")
    crease = tk.flat("Crease", look["crease"])

    def both(name, poly, mat, layer):
        for q in (poly, mirror(poly)):
            obs.append(tk.decal(name, P(q), bvh, mat, layer, cell=0.004))

    def oval(cx, cz, rx, rz):
        return [(cx + rx * math.cos(t * math.pi / 14), cz + rz * math.sin(t * math.pi / 14)) for t in range(28)]

    both("EyeWhite", look["eye"], white, 1)
    cx, cz, rx, rz = look["pupil"]
    both("Pupil", oval(cx, cz, rx, rz), dark, 2)
    both("Iris", [q for q in oval(cx, cz - rz * 0.1, rx * 0.74, rz * 0.72) if q[1] < cz + rz * 0.05], tk.flat("Iris", look["iris"]), 3)          # dark eye, colour only as a crescent below
    both("PupilCore", oval(cx, cz - rz * 0.05, rx * 0.36, rz * 0.34), dark, 3.5)
    fine = look.get("fine", 1.0)                               # thickness of the inner lines
    for poly, colour, layer in look["marks"]:
        obs.append(tk.decal("Mark", P(poly), bvh, tk.flat("Mark", colour), layer, cell=0.003))
    for name, poly in look["ink"].items():
        both(name, poly, dark, 5)
    for pts, w in look["lines"] + look["bones"]:
        both("Line", stroke(pts, [q * 1.5 * fine for q in w]), dark, 5)
    for pts, w in look["creases"]:
        both("Crease", stroke(pts, [q * 1.6 * fine for q in w]), crease, 2)
    for pts, w in look["middle"]:
        obs.append(tk.decal("Mouth", P(stroke(pts, [q * 1.4 * fine for q in w])), bvh, dark, 2, cell=0.004))
    # open, shouting mouth; hidden unless a scene shows it (rig.shout / rig.mouth)
    rig.mouth = [o for o in obs if o.name.startswith("Mouth")][:2]
    teeth, throat = tk.flat("Teeth", "#fffdf5"), tk.flat("Throat", "#8c2a2a")
    # shout: thin contour, dark throat, both rows of teeth as crescents, tongue as a mound with a groove and its own shadow
    line = 0.0015                                              # the layers of a mouth lie close together: seen from above, the teeth would slide over the contour
    lift = look.get("gape", 1.0)                               # < 1: mouth opens less far down and leaves room for a beard
    raise_ = lambda pts: [(x, z if z > 0.03 else 0.03 + (z - 0.03) * lift) for x, z in pts]
    # slanted: the corner on the side the camera sees (near) is torn wide open, the other one runs to a point below the nose; the tongue fills most of it
    near = look["near"]
    lean = lambda pts: [(-near * x, z) for x, z in raise_(pts)]
    G = [(0.0225, 0.0335), (0.012, 0.0378), (-0.003, 0.0394), (-0.016, 0.0428), (-0.0255, 0.0428), (-0.0318, 0.0362), (-0.0328, 0.027), (-0.0285, 0.0155), (-0.0175, 0.0082), (-0.004, 0.0066), (0.0085, 0.0112), (0.0175, 0.0225)]
    rim = curve(G)

    def offset(d):
        """The rim moved inwards by d[i] at every point."""
        return [tuple(np.array(a) + (np.array(b) - np.array(a)) * q) for a, b, q in zip(rim, inset(rim, 1.0), d)]

    def row(i0, i1, deep):
        """Row of teeth along the rim from point i0 to i1: (shape, inner edge)."""
        t = np.linspace(0, 1, i1 - i0 + 1)
        d = np.zeros(len(rim))
        d[i0:i1 + 1] = line + deep * np.minimum(1, np.minimum(t, 1 - t) * 5) ** 0.7
        inner = offset(d)[i0:i1 + 1]
        return offset([line] * len(rim))[i0:i1 + 1] + inner[-2:0:-1], inner
    up_, up_edge = row(3, 24, 0.0058)
    low_, low_edge = row(28, 53, 0.0056)
    mound = curve([(0.0065, 0.0145), (0.0095, 0.0205), (0.0045, 0.0295), (-0.0055, 0.0338), (-0.0185, 0.0355), (-0.0262, 0.0315), (-0.0272, 0.0255), (-0.0235, 0.0165), (-0.0145, 0.0112), (-0.003, 0.01)])
    side_ = curve([(-0.0105, 0.0355), (-0.0055, 0.0352), (0.0045, 0.0295), (0.0095, 0.0205), (0.0065, 0.0145), (-0.001, 0.0105), (-0.004, 0.02)])
    fine_ = lambda pts, w: stroke(lean(pts), w)
    rig.shout = [tk.decal("Shout", P(q), bvh, mt, 2 + 0.35 * (ly - 2), cell=0.003) for q, mt, ly in (
        (lean(rim), dark, 2), (lean(offset([line] * len(rim))), tk.flat("ThroatDeep", "#6e1a26"), 3), (lean(mound), tk.flat("Tongue", "#e2625f"), 4), (lean(side_), tk.flat("TongueShade", "#c4494e"), 5),
        (fine_(curve([(-0.0112, 0.0345), (-0.0095, 0.026), (-0.0085, 0.0175)], closed=False), list(np.linspace(0.0014, 0.0003, 11))), throat, 6),
        (lean(low_), teeth, 6), (lean(up_), teeth, 6), (fine_(up_edge, [0.0007] * len(up_edge)), dark, 7), (fine_(low_edge, [0.0007] * len(low_edge)), dark, 7))]
    # fighting face: clenched, bared teeth (rig.snarl replaces rig.mouth); rig.rage = furrows that go with teeth and shout
    # one side of the lip is pulled higher; dark pockets in the corners, the bite line breaks off in the middle
    lips = curve([(-0.0265, 0.0318), (-0.0225, 0.0398), (-0.0105, 0.0382), (0.0035, 0.0362), (0.0165, 0.0366), (0.024, 0.0335), (0.0235, 0.0252), (0.0165, 0.0196), (0.001, 0.02), (-0.0145, 0.0188), (-0.0242, 0.0238)])
    rig.snarl = [tk.decal("Snarl", P(q), bvh, mt, 2 + 0.35 * (ly - 2), cell=0.003) for q, mt, ly in (
        (lips, dark, 2), (inset(lips, 0.0011), teeth, 3),
        ([(-0.0262, 0.0335), (-0.0235, 0.0322), (-0.0208, 0.0293), (-0.0228, 0.0268), (-0.0245, 0.0245), (-0.0258, 0.029)], dark, 4),
        ([(0.0238, 0.0326), (0.0214, 0.0308), (0.0194, 0.0285), (0.021, 0.0262), (0.0232, 0.0252), (0.0242, 0.029)], dark, 4),
        (curve([(-0.0225, 0.0225), (-0.0145, 0.0196), (0.001, 0.0208), (0.0165, 0.0204), (0.0215, 0.0232), (0.015, 0.0222), (0.001, 0.0224), (-0.0135, 0.0216)]), tk.flat("TeethShade", "#c9cbd8"), 3.5))]
    bite = [([(-0.0212, 0.0293), (-0.014, 0.0287), (-0.0055, 0.0288)], [0.0016, 0.0009, 0.0002]), ([(0.0197, 0.0285), (0.0135, 0.0281), (0.0065, 0.0284)], [0.0016, 0.0009, 0.0002]),
            ([(-0.0165, 0.0318), (-0.0172, 0.0268)], [0.0002, 0.0009]), ([(0.0158, 0.0305), (0.0162, 0.0262)], [0.0002, 0.0009]),
            ([(-0.0085, 0.0143), (0.001, 0.0152), (0.0105, 0.0141)], [0.0003, 0.0014, 0.0003])]                         # fold below the lower lip
    rig.snarl += [tk.decal("SnarlLine", P(stroke(pts, w)), bvh, dark, 3.4, cell=0.003) for pts, w in bite]
    rig.rage = [tk.decal("Rage", P(q), bvh, dark, 5, cell=0.004) for pts, w in (
        ([(0.0165, 0.054), (0.0265, 0.0485), (0.0325, 0.041), (0.0338, 0.0315)], [0.0004, 0.0019, 0.0024, 0.0004]),          # fold from the nose around the mouth
        ([(0.0045, 0.0725), (0.0125, 0.0675)], [0.0026, 0.0006]),                                                       # wrinkle on the nose
        ([(0.0135, 0.098), (0.0195, 0.112)], [0.0017, 0.0003]), ([(0.006, 0.0935), (0.0092, 0.1175)], [0.0012, 0.0002]),       # one tight bundle at the root of the nose
        ([(0.048, 0.0655), (0.06, 0.069), (0.071, 0.0755)], [0.0004, 0.0016, 0.0004]), ([(0.0, 0.084), (0.007, 0.0825)], [0.0016, 0.0004])) for q in (stroke(pts, w), mirror(stroke(pts, w)))]
    rig.hidden = rig.shout + rig.snarl + rig.rage
    # fold beside the mouth: a shadow shape under the line
    fold = [(0.026, 0.049), (0.0325, 0.0415), (0.0338, 0.0315), (0.0385, 0.036), (0.0375, 0.0445), (0.032, 0.0495)]
    rig.rage += [tk.decal("Rage", P(q), bvh, tk.flat("FoldShade", look["shade_color"]), 1.5, cell=0.004) for q in (fold, mirror(fold))]
    rig.hidden = rig.shout + rig.snarl + rig.rage
    # the drawn mouths move along with jaw and cheeks; everything that both faces share gets both forms as shape keys
    for face_, drawn_ in (("Shout", rig.shout), ("Snarl", rig.snarl)):
        for o in drawn_:
            for v in o.data.vertices:
                v.co = warp(v.co, face_)
    def squeezed(p):
        """The chin beard moves below the open mouth: flatter, wider, still on the skin."""
        x, _y, z = unplace(p)
        if z > 0.02 or "gape" not in look:
            return p
        q = place(x * 1.2, 0, -0.0005 + max(0.0, z - 0.0015) * 0.85)
        hit = bvh.ray_cast(V((q.x, -2, q.z)), V((0, 1, 0)))
        return hit[0] + V((0, -0.002, 0)) if hit[0] else p
    rig.flesh = [face] + rig.rage + [o for o in obs if o.name.split(".")[0] in ("Line", "Crease", "Mark")]
    for o in rig.flesh:
        o.shape_key_add(name="Basis")
        for face_ in ("Shout", "Snarl"):
            key = o.shape_key_add(name=face_)
            for v, q in zip(o.data.vertices, key.data):
                q.co = warp(squeezed(v.co) if face_ == "Shout" and o.name.startswith("Mark") else v.co, face_)
    rig.look, rig.paint, rig.rest_face = look, (P, bvh), [o for o in obs if o.name.split(".")[0] in ("EyeWhite", "Pupil", "Iris", "PupilCore", "Brow", "Line")]      # for moods.py
    obs += rig.hidden
    for o in rig.hidden:
        o.hide_render = o.hide_viewport = True
    for o in obs:
        rig.skin(o, "head")


def hair_cap(rig, mat, hairline):
    """Close-fitting hair with a clean, drawn hairline. hairline(x, y) -> height above the chin where hair begins."""
    grown = [(z * 1.02 + 0.004, w + 0.007, f - 0.006, b + 0.012) for z, w, f, b in HEAD]
    ob = tk.make("HairCap", up([tk.loft(tk.smooth_sections(grown, 24), n=280, power=2.4)]), mat, line=0.005)
    ob["cut"] = True

    def region(co):
        c = np.stack([co[:, 0] / HS / SLIM, co[:, 1] / HS, np.interp((co[:, 2] - Z0) / HS, TALL[1], TALL[0])], 1)
        line = np.array([hairline(abs(x), y) for x, y in c[:, :2]])
        return (c[:, 2] - line) * 0.6
    tk.draw(ob, region=region)
    surface = tk.bvh_of(ob)                                     # before skinning: that scales the figure
    rig.skin(ob, "head")
    return surface


def hair_blades(rig, mat, blades, name="Hair", line=0.0052):
    vs, fs, st, th = [], [], [], []
    for b in blades:
        v, f, s, t = tk.blade(**b)
        k = len(vs)
        vs += v
        fs += [tuple(i + k for i in q) for q in f]
        st += s
        th += t
    ob = tk.make(name, up([(vs, fs)]), mat, line=line)
    ob.data.polygons.foreach_set("use_smooth", [False] * len(ob.data.polygons))
    tk.draw(ob, streak=st)
    ob.vertex_groups.new(name="Ink")
    for i, t in enumerate(th):
        ob.vertex_groups["Ink"].add([i], t, "REPLACE")
    rig.skin(ob, "head")


def B(base, direction, length, width, bend=(0, 0, 0), thick=0.45, face=(0, 1, 0), streak=0.16):
    return dict(base=base, direction=direction, length=length, width=width, bend=bend, thick=thick, face=face, streak=streak)
