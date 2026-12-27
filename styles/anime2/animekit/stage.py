"""Set of the anime style (runs in Blender): painted sky, sand, mesas, dust clouds and the light; stage() puts it all up, tree() is a simple prop.

The figures carry their light in their materials (hand-set shadows, sun from the upper left), so the light never moves: evening and night are a
painted sky plus a tint over the whole picture, the way a cel is graded."""
import math
import random

import bpy

from scripts import scene_helpers as h
from scripts import toonkit as tk
from scripts.toonkit import V, ell, tube

DEEP = 2.4        # the cameras stand this many times further away with a longer lens (flat, drawn space); the background moves back with them

MOODS = {   # sky: top, middle, horizon, clouds; tint over the whole picture (white = none)
    "day": (("#1a48b4", "#3f86e6", "#a4dcf6", "#fbfaf4"), "#ffffff"),
    "evening": (("#5a4f9c", "#e88a5c", "#ffd890", "#ffe9c4"), "#ffd9b4"),
    "night": (("#16204e", "#3c5590", "#8fa6cc", "#a9b8dc"), "#8396d6"),
}


def painted_sky(top="#1a48b4", mid="#3f86e6", low="#a4dcf6", cloud="#fbfaf4"):
    """Sky as a painting: gradient plus torn cloud streaks. Only the camera sees it; it lights nothing."""
    w = bpy.data.worlds.new("PaintedSky")
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    tc, sep, lp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeLightPath")
    l.new(tc.outputs["Generated"], sep.inputs[0])

    def noise(scale, stretch, detail):
        mp, nz = n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value = stretch
        mp.inputs["Rotation"].default_value = (0, 0.12, 0)
        l.new(tc.outputs["Generated"], mp.inputs[0])
        l.new(mp.outputs[0], nz.inputs["Vector"])
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, detail
        return nz.outputs[0]

    add = n.new("ShaderNodeMath")                      # brush strokes: noise shifts the gradient a little
    add.operation = "MULTIPLY_ADD"
    l.new(noise(3.0, (1, 1, 5), 5), add.inputs[0])
    add.inputs[1].default_value = 0.22
    l.new(sep.outputs["Z"], add.inputs[2])
    grad = n.new("ShaderNodeValToRGB")
    e = grad.color_ramp.elements
    e[0].position, e[0].color = 0.1, (*tk.hexc(low), 1)
    e[1].position, e[1].color = 0.62, (*tk.hexc(top), 1)
    e.new(0.3).color = (*tk.hexc(mid), 1)
    l.new(add.outputs[0], grad.inputs[0])
    cl = n.new("ShaderNodeValToRGB")
    cl.color_ramp.elements[0].position, cl.color_ramp.elements[1].position = 0.54, 0.6
    l.new(noise(2.1, (1, 1, 4.5), 7), cl.inputs[0])
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    l.new(cl.outputs[0], mix.inputs["Factor"])
    A, B = [q for q in mix.inputs if q.type == "RGBA"]
    l.new(grad.outputs[0], A)
    B.default_value = (*tk.hexc(cloud), 1)
    l.new([q for q in mix.outputs if q.type == "RGBA"][0], n["Background"].inputs["Color"])
    l.new(lp.outputs["Is Camera Ray"], n["Background"].inputs["Strength"])
    bpy.context.scene.world = w


def mesa(pos, height, radius, seed=1, mat=None, line=False):
    """Rock tower with vertical cracks."""
    rng = random.Random(seed)
    parts = []
    for i in range(9):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.15, 0.7) * radius
        h, r = height * rng.uniform(0.55, 1.0), radius * rng.uniform(0.35, 0.6)
        n, z, secs = 7, -0.3, []
        ph = rng.uniform(0, 6)
        vs, fs = [], []
        rows = [(z, 1.35), (h * 0.25, 1.05), (h * 0.55, 0.95), (h * 0.62, 1.04), (h * 0.95, 0.92), (h, 0.7)]
        for zz, f in rows:
            for k in range(n):
                t = ph + 2 * math.pi * k / n
                q = r * f * rng.uniform(0.86, 1.12)
                vs.append(V((d * math.cos(a) + q * math.cos(t), d * math.sin(a) + q * math.sin(t), zz)))
        for j in range(len(rows) - 1):
            for k in range(n):
                fs.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
        fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
        parts.append((vs, fs))
    ob = tk.make("Mesa", parts, mat, line=0)
    ob.data.polygons.foreach_set("use_smooth", [False] * len(ob.data.polygons))
    ob.location = pos
    if line:
        tk.outline(ob, 0.012 * radius)
    return ob


def dust(pos, size, seed=1, mat=None, count=14, flat=0.62):
    """Billowing dust cloud: many round lobes melted into one, lit in two tones."""
    rng = random.Random(seed)
    parts = []
    count *= 2
    for i in range(count):
        t = i / (count - 1) * 2 - 1
        r = size * (0.12 + 0.2 * (1 - t * t)) * rng.choice((0.75, 0.95, 1.2, 1.5))        # uneven lobes, flat like a drawing
        parts.append(ell((t * size * 1.25, rng.uniform(-0.3, 0.3) * size, rng.uniform(-0.1, 0.75) * size * flat * (1 - t * t)), (r * 1.15, r * 0.75, r * 0.9)))
    ob = tk.make("Dust", parts, mat, voxel=size * 0.022, smooth=2, line=0)
    ob.location = pos
    tk.outline(ob, 0.006 * size ** 0.5, bpy.data.materials.get("DustLine") or tk.flat("DustLine", "#a8763c", outline=True))
    return ob


def ground():
    bpy.ops.mesh.primitive_grid_add(size=300, x_subdivisions=300, y_subdivisions=300)
    g = bpy.context.object
    rng = random.Random(4)
    ph = [(rng.uniform(0.15, 0.7), rng.uniform(0.15, 0.7), rng.uniform(0, 6), rng.uniform(0.02, 0.05)) for _ in range(7)]
    for v in g.data.vertices:
        d = min(1.0, max(0.0, (math.hypot(v.co.x, v.co.y / DEEP) - 4) / 8)) if v.co.y > 0 else 0.0
        v.co.z = d * sum(h * math.sin(a * v.co.x + b * v.co.y + p) for a, b, p, h in ph) * 1.6
    g.data.polygons.foreach_set("use_smooth", [True] * len(g.data.polygons))
    m = tk.toon("Ground", "#dca04e", "#9a5c22", edge=0.42)
    g.data.materials.append(m)
    n, l = m.node_tree.nodes, m.node_tree.links                 # painted streaks in the sand
    em = next(x for x in n if x.type == "EMISSION")
    base = em.inputs["Color"].links[0].from_socket
    tc, mp, nz, rp, mx = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeMix"))
    mp.inputs["Scale"].default_value = (0.16, 0.2, 1)
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.3, 7
    l.new(tc.outputs["Object"], mp.inputs[0])
    l.new(mp.outputs[0], nz.inputs["Vector"])
    l.new(nz.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.42, (*tk.hexc("#eedcc0"), 1)
    e[1].position, e[1].color = 0.47, (1, 1, 1, 1)
    e.new(0.58).color = (1, 1, 1, 1)
    e.new(0.62).color = (1.12, 1.1, 1.02, 1)
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    A, B = [q for q in mx.inputs if q.type == "RGBA"]
    l.new(base, A)
    l.new(rp.outputs[0], B)
    l.new([q for q in mx.outputs if q.type == "RGBA"][0], em.inputs["Color"])
    return g


def desert(sky=MOODS["day"][0]):
    painted_sky(*sky)
    ground()
    rock = tk.painted("Rock", ("#4e2826", "#7d4434", "#ac6a4a", "#c98a64", "#dfab84"), (0.36, 0.5, 0.68, 0.8))
    far = tk.painted("RockFar", ("#7a6488", "#9c7f92", "#c49a88", "#e0ba94"), (0.38, 0.52, 0.72))
    for x, y, h, r, s in ((-9, 17, 6.5, 2.6, 1), (-4.2, 26, 8.5, 2.6, 2), (8.5, 19, 7.5, 2.8, 3), (3.2, 34, 9, 3.2, 4), (15, 28, 11, 4, 5), (-17, 30, 12, 4.4, 6)):
        mesa((x, y * DEEP, 0), h, r, s, rock if y < 25 else far)
    cream = tk.painted("DustCream", ("#d98f3e", "#f8c878", "#feeebc"), (0.66, 0.89), flatten=0.35, wobble=0.25, stretch=(1.5, 1.5, 1.5))
    for x, y, z, s, k in ((-6.5, 10, 0.1, 1.7, 1), (6.8, 11, 0.1, 1.9, 2), (0.6, 15, 0.1, 1.8, 3), (-12, 14, 0.2, 2.5, 4), (12.5, 15, 0.2, 2.6, 5)):
        dust((x, y * DEEP, z), s, k, cream)


def sunlight():
    """The one sun of this style; the materials are made for exactly this direction and strength."""
    return h.sun(source=(-0.6, -0.85, 0.75), strength=math.pi, color="#ffffff", softness=0.5)


def grade(tint):
    """Tints the whole picture ("#ffffff" = off)."""
    vs = bpy.context.scene.view_settings
    vs.use_curve_mapping = tint.lower() != "#ffffff"
    if vs.use_curve_mapping:
        vs.curve_mapping.white_level = [1 / max(0.02, c) for c in h.linear(tint)]
        vs.curve_mapping.update()


def stage(mood="day"):
    """Rocky desert under a painted sky with the light that suits the style: day, evening or night."""
    sky, tint = MOODS[mood]
    tk.setup_look()
    desert(sky)
    sunlight()
    grade(tint)


def tree(pos, size=1.0, leaves=("#2f6b3c", "#5a9a4a", "#93c766"), trunk=("#5d3b28", "#96643e"), seed=5):
    """A tree with a crown of round lobes in three tones, about 1.2 m tall at size 1. leaves: dark to light, trunk: shadow and light."""
    line = bpy.data.materials.get("TreeLine") or tk.flat("TreeLine", "#120c10", outline=True)
    bark = tk.painted("Bark", trunk, (0.5,), flatten=0.6, wobble=0.25, stretch=(6, 6, 1))
    wood = tk.make("Trunk", [tube([(0, 0, -0.03), (0.015, 0, 0.2), (-0.01, 0, 0.42), (0.02, 0, 0.72)], [0.075, 0.052, 0.045, 0.03]),
                             tube([(0.0, 0, 0.4), (0.09, 0, 0.55), (0.17, 0, 0.7)], [0.034, 0.026, 0.018]),
                             tube([(0.0, 0, 0.45), (-0.09, 0, 0.58), (-0.16, 0, 0.7)], [0.03, 0.024, 0.016])], bark, voxel=0.01, smooth=3, line=0)
    rng, parts = random.Random(seed), []
    for x, z, r in ((0, 0.84, 0.25), (-0.23, 0.74, 0.17), (0.24, 0.76, 0.18), (0.05, 1.03, 0.17), (-0.13, 0.96, 0.16)):
        parts.append(ell((x, 0, z), (r, r * 0.85, r * 0.9)))
        for i in range(9):                                      # small lobes around every large one: the bumpy outline of drawn foliage
            a = 2 * math.pi * i / 9 + rng.uniform(-0.25, 0.25)
            q = r * rng.uniform(0.26, 0.4)
            parts.append(ell((x + r * 0.84 * math.cos(a), rng.uniform(-0.6, 0.1) * r, z + r * 0.78 * math.sin(a)), (q, q, q * 0.9)))
    crown = tk.make("Crown", parts, tk.painted("Leaves", leaves, (0.6, 0.83), flatten=0.5, wobble=0.35, stretch=(7, 7, 7)), voxel=0.012, smooth=2, line=0)
    for ob in (wood, crown):
        ob.location, ob.scale = pos, (size,) * 3
        tk.outline(ob, 0.009, line)
    return crown
