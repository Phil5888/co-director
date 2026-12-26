"""Watercolour picture-book paint (runs in Blender, EEVEE only): wash materials, wobbly brown ink line, paper finish in the compositor.

Every adjustable value is a named parameter. use_params({...}) sets them, per shot via variants_by_shot().
Paper finish = edge pigment, granulation, irregular white border, paper grain. Paper stays still while the picture moves.
"""
import math
import random

import bpy
from mathutils import Vector, noise

from scripts.scene_helpers import linear

# Bright day; EVENING changes only the colours that differ
DEFAULTS = dict(line=0.85, bg_line=0.0, border=0.45, wash=0.35, pigment=0.7, grain=0.5, wobble=1.0, sky_white=0.6,
                sky_top="#8fb3cf", sky_low="#f7ead0", cloud="#b9c3cf", hill="#8fa9a3", water="#a9c4d0", ground="#b7bf84",
                tint="#ffffff", wall="#f3e3bf", floor="#d9b48a", _px=1.0)
EVENING = dict(sky_top="#77879c", sky_low="#f6cfa4", cloud="#8b8f9e", hill="#6f7f88", water="#93a2ae", ground="#a8ae7c",
               tint="#ffe2c4", sky_white=0.3)
PAPER = "#fbf6ea"
INK = "#5a3b28"
_sockets = {}        # parameter name -> [(socket, factor)]
_lines = []          # (modifier, thickness, parameter name)


def rgb(hexa):
    """'#rrggbb' (as seen on screen) -> linear RGBA."""
    return (*linear(hexa), 1.0)


class Net:
    """Tiny helper so that node trees read like formulas."""
    def __init__(self, tree):
        self.t = tree

    def node(self, kind, out=0, inputs=None, **attrs):
        n = self.t.nodes.new(kind)
        for k, v in attrs.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.put(n.inputs[k], v)
        return n.outputs[out]

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = rgb(v)
        else:
            sock.default_value = v

    def m(self, op, a, b=0.0, c=None, clamp=False):
        return self.node("ShaderNodeMath", inputs={0: a, 1: b, **({2: c} if c is not None else {})}, operation=op, use_clamp=clamp)

    def ramp(self, v, lo, hi, a=0.0, b=1.0):
        return self.node("ShaderNodeMapRange", inputs={0: v, 1: lo, 2: hi, 3: a, 4: b}, interpolation_type="SMOOTHSTEP")

    def mix(self, f, a, b, mode="MIX"):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", mode
        socks = {s.identifier: s for s in n.inputs}
        for k, v in (("Factor_Float", f), ("A_Color", a), ("B_Color", b)):
            self.put(socks[k], v)
        return next(s for s in n.outputs if s.identifier == "Result_Color")

    def noise(self, vec, scale, detail=3.0, rough=0.5, distortion=0.0, color=False):
        return self.node("ShaderNodeTexNoise", 1 if color else 0,
                         {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": distortion})

    def vec(self, op, a, b, scale=None):
        n = self.t.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs["Scale"] if op == "SCALE" else n.inputs[1], b)
        return n.outputs[0]

    def bloom(self, col, vec, scale, strength=1.0):
        """Dried puddle: thin dark pigment edge on one side, paler wash behind it."""
        q = self.noise(vec, scale, 5, 0.55, 0.9)
        band = self.m("MULTIPLY", self.ramp(q, 0.50, 0.512), self.ramp(q, 0.512, 0.60, 1.0, 0.0))
        pale = self.ramp(q, 0.36, 0.505, 1.0, 0.0)
        pale = self.m("MULTIPLY", pale, self.ramp(q, 0.50, 0.508, 1.0, 0.0))
        col = self.mix(self.m("MULTIPLY", pale, self.param("wash", 1.0 * strength), clamp=True), col, PAPER)
        return self.mix(self.m("MULTIPLY", band, self.param("pigment", 0.85 * strength), clamp=True), col, self.mix(1.0, col, col, "MULTIPLY"))

    def param(self, name, factor=1.0):
        d = DEFAULTS[name]
        n = self.t.nodes.new("ShaderNodeRGB" if isinstance(d, str) else "ShaderNodeValue")
        _sockets.setdefault(name, []).append((n.outputs[0], factor))
        n.outputs[0].default_value = rgb(d) if isinstance(d, str) else d * factor
        return n.outputs[0]


def between(a, b, t):
    """Mixes two palettes: t = 0 is a, 1 is b (missing values come from DEFAULTS)."""
    out = {}
    for k in {**a, **b}:
        x, y = a.get(k, DEFAULTS[k]), b.get(k, DEFAULTS[k])
        out[k] = "#" + "".join(f"{round(int(x[i:i + 2], 16) * (1 - t) + int(y[i:i + 2], 16) * t):02x}" for i in (1, 3, 5)) if isinstance(x, str) else x * (1 - t) + y * t
    return out


def use_params(values):
    p = {**DEFAULTS, **values}
    for name, socks in _sockets.items():
        for s, f in socks:
            s.default_value = rgb(p[name]) if isinstance(p[name], str) else p[name] * f
    for mod, thick, name in _lines:
        mod.thickness = thick * p[name]
        mod.show_render = mod.show_viewport = p[name] > 0.01


def variants_by_shot(shots, fps=24):
    """Shots may carry "style": {...}; the values switch at the start of the shot."""
    spans, t = [], 0.0
    for s in shots:
        spans.append((1 + round(t * fps), s.get("style", {})))
        t += s["dur"]

    def on_frame(scene, *_):
        px = scene.render.resolution_x / 1920 * scene.render.resolution_percentage / 100
        use_params({**[v for f, v in spans if f <= max(scene.frame_current, 1)][-1], "_px": px})
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(on_frame)


# ------------------------------------------------------------------ materials
def _new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat, Net(mat.node_tree)


def _finish(net, color):
    e = net.node("ShaderNodeEmission", inputs={"Color": color, "Strength": 1.0})
    out = net.t.nodes.new("ShaderNodeOutputMaterial")
    net.t.links.new(e, out.inputs["Surface"])


def wash(name, color, shade, scale=2.5, param=None, bloom=1.0, second=None, blush=None, paper=1.0):
    """Lit wash: two soft tones with a wavy border, paper shining through, pigment collecting at the rim.
    The paint sticks to the resting shape (attribute "rest"), so it does not swim when a figure bends.
    second = second colour where the vertex attribute "mask" is 1 (stripes, patches); blush = colour for attribute "blush"."""
    mat, n = _new_material(name)
    pos = n.node("ShaderNodeAttribute", 1, attribute_name="rest")
    diff = n.node("ShaderNodeBsdfDiffuse", inputs={"Color": (1, 1, 1, 1)})
    light = n.node("ShaderNodeShaderToRGB", inputs={0: diff})
    light = n.node("ShaderNodeRGBToBW", inputs={0: light})
    n1 = n.noise(pos, scale, 4, 0.6, 0.6)
    n2 = n.noise(pos, scale * 0.6, 2, 0.5, 1.0)
    tone = n.ramp(n.m("ADD", light, n.m("MULTIPLY", n.m("SUBTRACT", n1, 0.5), 0.6)), 0.18, 0.55)
    base = n.param(param) if param else color
    if second:
        k = n.m("ADD", n.node("ShaderNodeAttribute", 2, attribute_name="mask"), n.m("MULTIPLY", n.m("SUBTRACT", n.noise(pos, scale * 5, 4, 0.6), 0.5), 0.7))
        base = n.mix(n.ramp(k, 0.40, 0.60), base, second)
    if blush:
        base = n.mix(n.m("MULTIPLY", n.node("ShaderNodeAttribute", 2, attribute_name="blush"), 0.75), base, blush)
    col = n.mix(tone, n.mix(0.6, base, n.mix(1.0, base, shade, "MULTIPLY")), base)
    bare = n.m("MULTIPLY", n.ramp(n2, 0.42, 0.72), n.param("wash", paper))
    col = n.mix(n.m("MULTIPLY", bare, tone), col, PAPER)
    col = n.bloom(col, pos, scale * 0.9, bloom)
    facing = n.node("ShaderNodeLayerWeight", 1, {"Blend": 0.35})
    rim = n.m("MULTIPLY", n.ramp(facing, 0.55, 0.95), n.param("pigment", 0.7))
    col = n.mix(rim, col, n.mix(1.0, col, shade, "MULTIPLY"))
    _finish(n, n.mix(0.6, col, n.mix(1.0, col, n.param("tint"), "MULTIPLY")))
    return mat


def flat(name, color):
    mat, n = _new_material(name)
    _finish(n, color)
    return mat


def _ink():
    mat = bpy.data.materials.get("Ink") or flat("Ink", INK)
    mat.use_backface_culling = True
    return mat


def outline(obj, thick=0.012, param="line", seed=0):
    """Ink contour of uneven width (enlarged inside-out hull), stable in motion."""
    vg = obj.vertex_groups.new(name="Ink")
    for v in obj.data.vertices:
        k = noise.noise(v.co * 4.0 + Vector((seed, 0, 0)))
        vg.add([v.index], min(1.0, max(0.25, 0.65 + 0.7 * k)), "REPLACE")
    obj.data.materials.append(_ink())
    mod = obj.modifiers.new("Ink", "SOLIDIFY")
    mod.offset, mod.use_flip_normals, mod.use_rim = 1.0, True, False
    mod.material_offset, mod.vertex_group, mod.thickness = len(obj.data.materials) - 1, "Ink", thick
    _lines.append((mod, thick, param))
    return obj


def sky_material():
    """Wet-in-wet sky: gradient, two layers of torn clouds, bare paper in the gaps."""
    mat, n = _new_material("Sky")
    uv = n.node("ShaderNodeTexCoord", 2)
    z = n.node("ShaderNodeSeparateXYZ", 1, {0: uv})
    v = n.vec("MULTIPLY", uv, (3.2, 7.0, 1.0))
    big = n.noise(v, 0.9, 6, 0.55, 0.5)
    fine = n.noise(v, 2.2, 8, 0.62, 0.3)
    h = n.m("ADD", z, n.m("MULTIPLY", n.m("SUBTRACT", big, 0.5), 0.35))
    col = n.mix(n.ramp(h, 0.22, 0.50), n.param("sky_low"), n.param("sky_top"))
    c1 = n.ramp(big, 0.50, 0.58)
    c2 = n.ramp(n.m("ADD", n.m("MULTIPLY", big, 0.6), n.m("MULTIPLY", fine, 0.4)), 0.52, 0.57)
    col = n.mix(n.m("MULTIPLY", c1, n.param("sky_white")), col, PAPER)
    col = n.mix(n.m("MULTIPLY", c2, 0.55), col, n.param("cloud"))
    col = n.mix(n.m("MULTIPLY", n.m("MULTIPLY", c2, n.ramp(fine, 0.5, 0.62)), 0.5), col, n.mix(0.3, n.param("cloud"), n.param("sky_top"), "MULTIPLY"))
    _finish(n, n.bloom(col, n.vec("MULTIPLY", uv, (5.0, 7.0, 1.0)), 0.9, 0.7))
    return mat


def layer_material(name, param, depth=0.0):
    """Hill as one wash: dark at the top edge, running out into mist at the bottom."""
    mat, n = _new_material(name)
    uv = n.node("ShaderNodeTexCoord", 2)
    z = n.node("ShaderNodeSeparateXYZ", 1, {0: uv})
    ns = n.noise(n.vec("MULTIPLY", uv, (9.0, 3.0, 1.0)), 1.3, 6, 0.6, 0.6)
    a = n.ramp(n.m("ADD", z, n.m("MULTIPLY", n.m("SUBTRACT", ns, 0.5), 0.9)), 0.0, 0.8, 0.15, 1.0)
    col = n.mix(depth, n.param(param), n.param("sky_low"))
    _finish(n, n.bloom(n.mix(a, n.mix(0.7, col, n.param("sky_low")), col), n.vec("MULTIPLY", n.node("ShaderNodeTexCoord", 3), (0.09, 1.0, 0.16)), 1.0, 0.55))
    return mat


def water_material():
    mat, n = _new_material("Water")
    pos = n.node("ShaderNodeTexCoord", 3)
    s = n.noise(n.vec("MULTIPLY", pos, (0.22, 1.1, 1.0)), 1.0, 5, 0.6, 0.4)
    col = n.mix(n.ramp(s, 0.35, 0.65), n.param("water"), n.mix(0.25, n.param("water"), n.param("sky_top"), "MULTIPLY"))
    col = n.mix(n.ramp(s, 0.56, 0.62, 0.0, 0.75), col, n.param("sky_low"))
    _finish(n, col)
    return mat


# ------------------------------------------------------------------ shapes
def mesh(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(mat)
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for v in me.vertices for c in v.co])
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def blob(name, pos, size, mat, rot=(0, 0, 0), taper=0.0, bend=0.0, line=0.012, param="line", seg=40, rings=24):
    """Ellipsoid with half axes `size`; taper narrows the top, bend curves it sideways. Origin at `pos`."""
    vs, fs = [(0, 0, -size[2])], []
    def shape(x, y, z):
        k = 1 - taper * (z + 1) / 2
        return (x * size[0] * k + bend * (z + 1) ** 2 / 4, y * size[1] * k, z * size[2])
    vs[0] = shape(0, 0, -1)
    for i in range(1, rings):
        a = math.pi * i / rings
        for j in range(seg):
            b = 2 * math.pi * j / seg
            vs.append(shape(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), -math.cos(a)))
    vs.append(shape(0, 0, 1))
    for j in range(seg):
        fs.append((0, 1 + (j + 1) % seg, 1 + j))
        top = 1 + (rings - 2) * seg
        fs.append((len(vs) - 1, top + j, top + (j + 1) % seg))
        for i in range(rings - 2):
            a = 1 + i * seg
            fs.append((a + j, a + (j + 1) % seg, a + seg + (j + 1) % seg, a + seg + j))
    o = mesh(name, vs, fs, mat)
    o.location, o.rotation_euler = pos, rot
    if line:
        outline(o, line, param, seed=sum(map(ord, name)) % 97)
    return o


def _smooth(pts, radii, steps=8):
    """Catmull-Rom curve through the points, so that arms, tails and scarves bend softly."""
    if len(pts) < 3:
        return pts, radii
    out, rad = [], []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(steps):
            t = k / steps
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            rad.append(radii[i] + (radii[i + 1] - radii[i]) * t)
    return out + [pts[-1]], rad + [radii[-1]]


def tube(name, points, radii, mat, line=0.012, param="line", seg=14):
    """Round stroke through points with a radius per point."""
    pts, radii = _smooth([Vector(p) for p in points], list(radii))
    vs, fs = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = d.cross(Vector((0.13, 1, 0.07))).normalized()
        w = d.cross(u)
        vs += [p + (u * math.cos(2 * math.pi * j / seg) + w * math.sin(2 * math.pi * j / seg)) * radii[i] for j in range(seg)]
    for i in range(len(pts) - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            fs.append((a, b, b + seg, a + seg))
    fs += [tuple(reversed(range(seg))), tuple(range(len(vs) - seg, len(vs)))]
    o = mesh(name, vs, fs, mat)
    if line:
        outline(o, line, param)
    return o


def hills(name, y, x0, x1, base, height, mat, seed=0, rough=1.0):
    n = 240
    vs, fs = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        u = i / n * 6
        h = height * (0.65 + 0.5 * noise.noise((u * 0.8, seed, 0)) + 0.10 * rough * noise.noise((u * 5, seed, 1)) + 0.05 * rough * noise.noise((u * 22, seed, 2)))
        vs += [(x, y, base), (x, y, base + h)]
        if i:
            a = 2 * i
            fs.append((a - 2, a, a + 1, a - 1))
    o = mesh(name, vs, fs, mat, False)
    uv = o.data.uv_layers.new()
    for l in o.data.loops:
        uv.data[l.index].uv = ((l.vertex_index // 2) / n, l.vertex_index % 2)
    return o


def backdrop(y, x0, x1, z0, z1):
    o = mesh("Sky", [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], sky_material(), False)
    uv = o.data.uv_layers.new()
    for l, c in zip(o.data.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[l.index].uv = c
    return o


# ------------------------------------------------------------------ paper finish
def paper_finish():
    sc = bpy.context.scene
    vs = sc.view_settings
    vs.view_transform, vs.look = "Standard", "None"
    tree = bpy.data.node_groups.new("Watercolour", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    sc.compositing_node_group = tree
    sc.render.use_compositing = True
    n = Net(tree)
    img = n.node("CompositorNodeRLayers", 0)
    xy = n.vec("SCALE", n.node("CompositorNodeImageCoordinates", 0, {0: img}), 0.5)        # -0.5 … 0.5 across the width
    px = n.param("_px")                                  # pixel sizes follow the render resolution

    nz = n.vec("SUBTRACT", n.noise(xy, 38.0, 2, 0.5, color=True), (0.5, 0.5, 0.5))
    img = n.node("CompositorNodeDisplace", inputs={"Image": img, "Displacement": n.vec("SCALE", nz, n.m("MULTIPLY", n.param("wobble", 7.0), px))})
    def blur(im, size):
        return n.node("CompositorNodeBlur", inputs={"Image": im, "Size": n.node("ShaderNodeCombineXYZ", inputs={0: n.m("MULTIPLY", px, size), 1: n.m("MULTIPLY", px, size)})})
    def bw(im):
        return n.node("CompositorNodeRGBToBW", inputs={0: im})
    lum = bw(img)
    edge = n.m("MAXIMUM", n.m("SUBTRACT", bw(blur(img, 9)), lum), 0.0)
    img = n.mix(n.m("MULTIPLY", edge, n.param("pigment", 2.2), clamp=True), img, n.mix(1.0, img, img, "MULTIPLY"))
    gran = n.noise(xy, 520.0, 4, 0.75)
    blot = n.noise(xy, 7.0, 6, 0.62, 0.4)
    dark = n.m("SUBTRACT", 1.0, lum, clamp=True)
    k = n.m("MULTIPLY", n.ramp(gran, 0.35, 0.68), n.m("MULTIPLY", dark, n.param("grain", 0.38)), clamp=True)
    img = n.mix(k, img, PAPER)
    img = n.mix(n.m("MULTIPLY", n.ramp(blot, 0.5, 0.72), n.param("wash", 0.5), clamp=True), img, PAPER)

    x, y = (n.m("ABSOLUTE", n.node("ShaderNodeSeparateXYZ", i, {0: xy})) for i in (0, 1))
    rim = n.m("MAXIMUM", n.m("SUBTRACT", x, 0.5), n.m("SUBTRACT", y, 0.28125))          # 0 at the picture edge, negative inside
    rim = n.m("ADD", rim, n.m("MULTIPLY", n.m("SUBTRACT", blot, 0.5), n.param("border", 0.15)))
    rim = n.m("ADD", rim, n.m("MULTIPLY", n.m("SUBTRACT", n.noise(xy, 45.0, 4, 0.6), 0.5), 0.012))
    rim = n.m("ADD", rim, n.m("ADD", n.param("border", 0.055), 0.008))
    img = n.mix(n.ramp(rim, n.m("SUBTRACT", -0.002, n.param("border", 0.018)), n.m("ADD", n.param("border", 0.012), 0.002)), img, PAPER)
    img = n.mix(1.0, img, n.mix(n.ramp(gran, 0.3, 0.7), "#f6f4ef", "#ffffff"), "MULTIPLY")
    out = tree.nodes.new("NodeGroupOutput")
    tree.links.new(img, out.inputs[0])


def reset():
    _sockets.clear()
    _lines.clear()
    random.seed(1)
