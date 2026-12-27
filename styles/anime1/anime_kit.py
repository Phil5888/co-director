"""Anime style kit (runs in Blender): flat colours, one hard shadow step, dark outlines, big shiny eyes.

Ready to use, in the format all styles share (scripts/figure.py): figure() a character with joints, four expressions and walk;
stage() ground, backdrop and light for day, evening and night; tree(). Test scene: scripts/scenes/final/s00.py.
Building blocks:
- toon():   shading is computed from the surface normal and ONE light direction (node group "Stage"), not from lamps. So there is no noise,
            it renders fast, and the whole stage can be recoloured in one place: stage_light(direction, tint).
- Mesh:     collects simple forms (lathe, tube, ellipsoid, plate) into one object; object() adds the outline (inverted hull).
- Face:     draws eyes, brows and mouth as flat shapes projected from the front (-y) onto the head.
- Limb:     two-part arm or leg that reaches for a target point; Limb.solve() can be called for every frame.
Characters look towards -y, x is right in the picture, z is up. Colours are written "#rrggbb" as they look on screen.
"""
import math
import os
import random

import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from scripts import scene_helpers as h
from scripts.figure import Figure

INK = "#120B1C"
LINE = 0.011          # outline thickness in metres
FACE_STEP = -0.25     # toon(step=...) for heads: keeps the shadow edge at the rim of the face instead of across an eye
FONTS = ("/System/Library/Fonts/MarkerFelt.ttc",                        # macOS, then macOS/Windows, then Linux
         "/System/Library/Fonts/Supplemental/Comic Sans MS Bold.ttf", "C:/Windows/Fonts/comicbd.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def rgb(color):
    """Colour "#rrggbb" as linear RGBA, the way Blender's colour fields want it."""
    return (*h.linear(color), 1.0)


def shadow_of(color):
    """Shadow tone for a colour: darker and warmer (#FF9A3D to #DB5F2E)."""
    c = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(v * k):02X}" for v, k in zip(c, (0.86, 0.617, 0.754)))


def edge_of(color):
    """Light edge on the shadow side: the colour on its way to white (#FF9A3D to #FFD9A0); magenta on dark colours."""
    c = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    if sum(c) < 300:
        return "#B0489E"
    return "#" + "".join(f"{round(v + (255 - v) * k):02X}" for v, k in zip(c, (0.6, 0.624, 0.51)))


# ---------------------------------------------------------------------------- Look
def setup_look():
    """Colours exactly as chosen (no film curve), and no render time for what the look does not use. Call first in build()."""
    vs = bpy.context.scene.view_settings
    vs.view_transform = "Standard"
    vs.look = "None"
    e = bpy.context.scene.eevee
    e.taa_render_samples, e.use_shadows, e.use_raytracing = 16, False, False      # flat colours without lamps: only smooth edges count
    stage_light()


def _stage():
    g = bpy.data.node_groups.get("Stage")
    if g:
        return g
    g = bpy.data.node_groups.new("Stage", "ShaderNodeTree")
    g.interface.new_socket("Light", in_out="OUTPUT", socket_type="NodeSocketVector")
    g.interface.new_socket("Tint", in_out="OUTPUT", socket_type="NodeSocketColor")
    d = g.nodes.new("ShaderNodeCombineXYZ")
    d.name = "Dir"
    t = g.nodes.new("ShaderNodeRGB")
    t.name = "Tint"
    t.outputs[0].default_value = (1, 1, 1, 1)
    o = g.nodes.new("NodeGroupOutput")
    g.links.new(d.outputs[0], o.inputs["Light"])
    g.links.new(t.outputs[0], o.inputs["Tint"])
    return g


def stage_light(direction=(-0.5, -0.65, 0.75), tint="#FFFFFF"):
    """The one light of the look: where it comes from, and a colour that everything is multiplied with. Lamps have no effect."""
    g = _stage()
    d = Vector(direction).normalized()
    for i in range(3):
        g.nodes["Dir"].inputs[i].default_value = d[i]
    g.nodes["Tint"].outputs[0].default_value = rgb(tint)


def toon(name, base, shade=None, rim=None, gloss=None, stripes=None, step=0.12, fur=False, two_sided=False):
    """Toon material. shade = shadow colour (None: unlit), rim = edge light on the side away from the light, gloss = hard highlight,
    stripes = (colour, lines per metre), fur = shading normal from the attribute "sn" (smooth shading in spite of the tufts)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    def math_(op, a, b):
        n = N("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if hasattr(v, "links"):
                L(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def vec(op, a, b):
        n = N("ShaderNodeVectorMath")
        n.operation = op
        L(a, n.inputs[0])
        L(b, n.inputs[1])
        return n.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def mix(fac, a, b):
        n = N("ShaderNodeMix")
        n.data_type = "RGBA"
        L(fac, n.inputs[0])
        for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, str):
                sock.default_value = rgb(v)
            else:
                L(v, sock)
        return n.outputs[2]

    stage = N("ShaderNodeGroup")
    stage.node_tree = _stage()
    geo = N("ShaderNodeNewGeometry")
    normal = geo.outputs["Normal"]
    if fur:
        at = N("ShaderNodeAttribute")
        at.attribute_name = "sn"
        tr = N("ShaderNodeVectorTransform")
        tr.vector_type, tr.convert_from, tr.convert_to = "NORMAL", "OBJECT", "WORLD"
        L(at.outputs["Vector"], tr.inputs[0])
        normal = tr.outputs[0]

    lit_col, dark_col = base, shade
    if stripes:
        pos = N("ShaderNodeTexCoord")
        sep = N("ShaderNodeSeparateXYZ")
        L(pos.outputs["Object"], sep.inputs[0])
        noise = N("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 5
        L(pos.outputs["Object"], noise.inputs["Vector"])
        wob = math_("MULTIPLY", noise.outputs[0], 0.05)
        bow = math_("MULTIPLY", math_("ABSOLUTE", sep.outputs[0], 0), 0.25)
        phase = math_("MULTIPLY", math_("ADD", math_("ADD", sep.outputs[2], bow), wob), stripes[1] * math.tau)
        line = math_("GREATER_THAN", math_("SINE", phase, 0), 0.55)
        lit_col, dark_col = mix(line, base, stripes[0]), mix(line, shade, stripes[2])

    if shade is None:
        col = N("ShaderNodeRGB")
        col.outputs[0].default_value = rgb(base)
        col = col.outputs[0]
    else:
        ndl = vec("DOT_PRODUCT", normal, stage.outputs["Light"])
        col = mix(math_("GREATER_THAN", ndl, step), dark_col, lit_col)
        if gloss:
            half = N("ShaderNodeVectorMath")
            half.operation = "NORMALIZE"
            L(vec("ADD", geo.outputs["Incoming"], stage.outputs["Light"]), half.inputs[0])
            col = mix(math_("GREATER_THAN", vec("DOT_PRODUCT", normal, half.outputs[0]), 0.975), col, gloss)
        if rim:
            ndv = vec("DOT_PRODUCT", normal, geo.outputs["Incoming"])
            edge = math_("MULTIPLY", math_("LESS_THAN", ndv, 0.42), math_("LESS_THAN", ndl, 0.25))
            col = mix(edge, col, rim)
    tint = N("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    L(col, tint.inputs[0])
    L(stage.outputs["Tint"], tint.inputs[1])
    em = N("ShaderNodeEmission")
    L(tint.outputs[0], em.inputs["Color"])
    out = N("ShaderNodeOutputMaterial")
    L(em.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = not two_sided and name.startswith("Ink")
    if m.use_backface_culling:                                # Cycles ignores the switch above: there the outline's back is see-through
        out.target = "EEVEE"
        cyc, see, mx = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader")
        cyc.target = "CYCLES"
        L(geo.outputs["Backfacing"], mx.inputs[0])
        L(em.outputs[0], mx.inputs[1])
        L(see.outputs[0], mx.inputs[2])
        L(mx.outputs[0], cyc.inputs["Surface"])
    return m


def ink():
    return toon("InkLine", INK)


# ---------------------------------------------------------------------------- Forms
def smooth_curve(pts, per=6):
    """Catmull-Rom curve through tuples of any length."""
    p = [Vector(q) if len(q) in (2, 3, 4) else q for q in pts]
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-1])
    return out


class Mesh:
    def __init__(self):
        self.v, self.f, self.mi, self.sm, self.sn, self.mats = [], [], [], [], [], []

    def _slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, verts, faces, mat, smooth=True, normals=None):
        o = len(self.v)
        self.v += [Vector(q) for q in verts]
        self.sn += normals or [None] * len(verts)
        s = self._slot(mat)
        for f in faces:
            self.f.append([o + i for i in f])
            self.mi.append(s)
            self.sm.append(smooth)
        return range(o, len(self.v))

    def rings(self, rings, mat, smooth=True, normals=None):
        """Closed skin over rings of equal size, both ends closed with a centre point."""
        n, verts, faces = len(rings[0]), [], []
        for r in rings:
            verts += r
        for i in range(len(rings) - 1):
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n
                faces.append((a, b, b + n, a + n))
        for ring, first, flip in ((rings[0], 0, True), (rings[-1], (len(rings) - 1) * n, False)):
            c = len(verts)
            verts.append(sum((Vector(q) for q in ring), Vector()) / n)
            for j in range(n):
                t = (first + j, first + (j + 1) % n, c)
                faces.append(t[::-1] if flip else t)
        return self.add(verts, faces, mat, smooth, normals and [normals] * len(verts))

    def lathe(self, profile, mat, depth=1.0, square=2.0, seg=36, at=(0, 0, 0), per=6):
        """Turned form: profile = [(z, radius)], depth = y in relation to x, square > 2 makes the cross-section boxier."""
        rings = []
        for z, r in smooth_curve(profile, per):
            r = max(r, 0.002)
            ring = []
            for j in range(seg):
                a = math.tau * j / seg
                c, s = math.cos(a), math.sin(a)
                k = (abs(c) ** square + abs(s) ** square) ** (-1 / square)
                ring.append(Vector((r * k * c, r * k * s * depth, z)) + Vector(at))
            rings.append(ring)
        return self.rings(rings, mat)

    def tube(self, path, radii, mat, seg=10, flat=1.0, smooth=True, normals=None):
        """Tube along a path; radii = one number or one per point; round ends."""
        p = [Vector(q) for q in path]
        r = list(radii) if hasattr(radii, "__len__") else [radii] * len(p)
        if r[0] > 0.006:
            d = (p[0] - p[1]).normalized()
            p, r = [p[0] + d * r[0] * 0.8, p[0] + d * r[0] * 0.5] + p, [r[0] * 0.45, r[0] * 0.85] + r
        if r[-1] > 0.006:
            d = (p[-1] - p[-2]).normalized()
            p, r = p + [p[-1] + d * r[-1] * 0.5, p[-1] + d * r[-1] * 0.8], r + [r[-1] * 0.85, r[-1] * 0.45]
        rings, side = [], None
        for i, q in enumerate(p):
            t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            if side is None:
                side = t.cross(Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))).normalized()
            side = (side - t * side.dot(t)).normalized()
            up = t.cross(side)
            rings.append([q + (side * math.cos(math.tau * j / seg) + up * math.sin(math.tau * j / seg) * flat) * max(r[i], 0.0015)
                          for j in range(seg)])
        return self.rings(rings, mat, smooth, normals)

    def ball(self, at, radii, mat, seg=20):
        r = (radii,) * 3 if isinstance(radii, (int, float)) else radii
        rings = []
        for i in range(1, 12):
            a = math.pi * i / 12 - math.pi / 2
            rings.append([Vector(at) + Vector((r[0] * math.cos(a) * math.cos(math.tau * j / seg),
                                               r[1] * math.cos(a) * math.sin(math.tau * j / seg), r[2] * math.sin(a))) for j in range(seg)])
        return self.rings(rings, mat)

    def cyl(self, a, b, radius, mat, seg=36, radius2=None):
        a, b = Vector(a), Vector(b)
        q = (b - a).to_track_quat("Z", "Y")
        ring = lambda c, r: [c + q @ Vector((r * math.cos(math.tau * j / seg), r * math.sin(math.tau * j / seg), 0)) for j in range(seg)]
        n = self.rings([ring(a, radius), ring(b, radius2 or radius)], mat, smooth=False)
        return n

    def plate(self, outline, y0, y1, mat, smooth=False):
        """Flat plate: outline [(x, z)] pulled from y0 (front) to y1 (back)."""
        n = len(outline)
        area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1] for i in range(n))
        o = list(outline) if area > 0 else list(outline)[::-1]
        verts = [(x, y0, z) for x, z in o] + [(x, y1, z) for x, z in o]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        faces += [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)]
        return self.add(verts, faces, mat, smooth)

    def transform(self, rng, matrix):
        for i in rng:
            self.v[i] = matrix @ self.v[i]

    def bvh(self):
        return BVHTree.FromPolygons(self.v, self.f)

    def tufts(self, count, length, width, mat, seed=1, down=0.7, skip=None, src=None, drop=None):
        """Shaggy fur: large pointed tufts over everything built so far. drop = like skip, but leaves all other tufts where they are."""
        rng = random.Random(seed)
        faces, area = [], []
        for f in (self.f if src is None else self.f[src[0]:src[1]]):
            p = [self.v[i] for i in f]
            nrm = (p[1] - p[0]).cross(p[2] - p[0])
            if nrm.length < 1e-9:
                continue
            c = sum(p, Vector()) / len(p)
            faces.append((c, nrm.normalized()))
            area.append(nrm.length)
        for c, nrm in rng.choices(faces, area, k=count):
            if skip and skip(c, nrm):
                continue
            side = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.3))) * 0.35
            fall = Vector((0, 0, -down)) + side
            fall -= nrm * fall.dot(nrm)                       # along the skin, otherwise the tips sink into the body
            ln = length * rng.uniform(0.7, 1.25)
            if drop and drop(c, nrm):
                continue
            a = c - nrm * width * 0.7
            tip = c + fall * ln + nrm * ln * 0.55
            path = smooth_curve([a, c + fall * ln * 0.45 + nrm * ln * 0.36, tip], 3)
            n = len(path) - 1
            self.tube(path, [width * (1 - (i / n) ** 1.5) + 0.001 for i in range(n + 1)], mat, seg=7, normals=nrm)

    def object(self, name, parent=None, at=(0, 0, 0), rot=(0, 0, 0), line=LINE, line_mat=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(q) for q in self.v], [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mi)
        me.polygons.foreach_set("use_smooth", self.sm)
        me.update()
        if any(m.node_tree.nodes.get("Attribute") for m in self.mats):
            at_ = me.attributes.new("sn", "FLOAT_VECTOR", "POINT")
            for i, vert in enumerate(me.vertices):
                at_.data[i].vector = self.sn[i] if self.sn[i] is not None else vert.normal
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location, ob.rotation_euler, ob.parent = at, rot, parent
        if line:
            k = len(self.mats)
            for _ in range(k):
                me.materials.append(line_mat or ink())
            s = ob.modifiers.new("Outline", "SOLIDIFY")
            s.thickness, s.offset, s.use_flip_normals, s.use_rim, s.material_offset = line, 1, True, False, k
        return ob


def empty(name, at=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    o.location, o.parent = at, parent
    bpy.context.scene.collection.objects.link(o)
    return o


def lettering(text, size, mat, parent, at, rot=(math.pi / 2, 0, 0), font=None, shear=0.15):
    """Flat text, readable from the front (-y). font: path of a font file (None: the first of FONTS on this computer; for the same
    letters on every computer put a font file into the film folder and pass its path)."""
    cu = bpy.data.curves.new("Text_" + text, "FONT")
    cu.body, cu.size, cu.shear = text, size, shear
    cu.align_x = cu.align_y = "CENTER"
    cu.extrude = 0.002                    # no cu.offset: it produces a stray spike with this font
    path = next((p for p in ((font,) if font else FONTS) if os.path.exists(bpy.path.abspath(p))), None)
    if path:
        cu.font = bpy.data.fonts.load(path, check_existing=True)
    else:
        print("NOTE: font not found, using Blender's own:", font or "none of FONTS")
    cu.materials.append(mat)
    ob = bpy.data.objects.new("Text_" + text, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler, ob.parent = at, rot, parent
    return ob


# ---------------------------------------------------------------------------- Face
class Face:
    """Flat drawing on the front of a head. Points are (x, z) in head coordinates."""

    def __init__(self, bvh, parent, name, lift=0.004):
        self.bvh, self.parent, self.name, self.lift, self.n = bvh, parent, name, lift, 0
        self.brow_reach = self.lash_reach = 1.25                # outer end of brows and lashes, 1 = edge of the eye

    def _on(self, x, z, layer):
        hit = self.bvh.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))[0]
        if hit is None:
            hit = self.bvh.find_nearest(Vector((x, -0.3, z)))[0]
        return Vector((x, hit.y - self.lift - 0.0035 * layer, z))

    def _obj(self, verts, faces, mat, tag):
        self.n += 1
        me = bpy.data.meshes.new(f"{self.name}_{tag}{self.n}")
        me.from_pydata([tuple(q) for q in verts], [], faces)
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        ob.parent = self.parent
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def patch(self, pts, layer, mat, tag="patch"):
        cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        n, k = len(pts), 5
        verts, faces = [self._on(cx, cz, layer)], []
        for r in range(1, k + 1):
            verts += [self._on(cx + (x - cx) * r / k, cz + (z - cz) * r / k, layer) for x, z in pts]
        faces += [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
        for r in range(k - 1):
            faces += [(1 + r * n + j, 1 + (r + 1) * n + j, 1 + (r + 1) * n + (j + 1) % n, 1 + r * n + (j + 1) % n) for j in range(n)]
        return self._obj(verts, faces, mat, tag)

    def stroke(self, path, widths, layer, mat, tag="stroke", per=6):
        """Brush line with changing width."""
        p = smooth_curve([(x, z, w) for (x, z), w in zip(path, widths)], per)
        verts, faces = [], []
        for i, q in enumerate(p):
            a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
            d = Vector((b.x - a.x, b.y - a.y)).normalized()
            w = max(q.z, 0.0005) / 2
            verts += [self._on(q.x - d.y * w, q.y + d.x * w, layer), self._on(q.x + d.y * w, q.y - d.x * w, layer)]
            if i:
                j = 2 * i
                faces.append((j - 2, j - 1, j + 1, j))
        return self._obj(verts, faces, mat, tag)

    def eye(self, side, x, z, w, h, iris, iris_light, lash, lid=0.62, tilt=0.3, look=(0, 0), brow=None, brow_gap=0.05, brow_w=0.03,
            brow_tilt=None, iris_k=1.0, arch=0.0):
        """Big anime eye. side +1 right in the picture, -1 left; lid = how open (1 = round), tilt = determined look.
        brow_tilt = slope of the brow on its own (None: follows the lid), iris_k = size of iris and pupil (small = excited),
        arch = how round the lash line is (0 = straight, determined)."""
        white, soft = toon("EyeWhite", "#FFFFFF"), toon("EyeShade", "#CFC4E8")
        dark = toon("Pupil", "#170A22")
        cx = side * x

        def top(px):
            u = (px - cx) / w
            return z + h * lid + tilt * h * side * u - arch * h * u * u       # same curve as the lash line below

        shape = []
        for j in range(48):
            a = math.tau * j / 48
            c, s = math.cos(a), math.sin(a)
            k = (abs(c) ** 2.4 + abs(s) ** 2.4) ** (-1 / 2.4)
            px = cx + w * k * c
            shape.append((px, min(z + h * k * s, top(px))))

        def inside(pts):
            out = []
            for px, pz in pts:
                for _ in range(40):
                    u, v = (px - cx) / w, (pz - z) / h
                    if abs(u) ** 2.4 + abs(v) ** 2.4 <= 0.97 and pz <= top(px):
                        break
                    px, pz = px + (cx - px) * 0.04, pz + (z - h * 0.1 - pz) * 0.04
                out.append((px, pz))
            return out

        def oval(ox, oz, a, b, clip=True):
            pts = [(cx + ox + a * math.cos(math.tau * j / 32), z + oz + b * math.sin(math.tau * j / 32)) for j in range(32)]
            return inside(pts) if clip else pts

        lx, lz = look[0] * w, look[1] * h
        ring = [(cx + (px - cx) * 1.1, z + (pz - z) * 1.08) for px, pz in shape]
        parts = [self.patch(ring, 0, lash, "eye"), self.patch(shape, 1, white, "eye")]
        lid_pts = [(cx + w * u, top(cx + w * u)) for u in (-0.95, -0.5, 0, 0.5, 0.95)]
        parts.append(self.stroke([(a, b - h * 0.12) for a, b in inside(lid_pts)], [h * 0.02, h * 0.2, h * 0.24, h * 0.2, h * 0.02], 2, soft, "eye"))
        p, q = w * iris_k, h * iris_k
        parts.append(self.patch(oval(lx, lz, p * 0.66, q * 0.74), 3, dark, "eye"))
        parts.append(self.patch(oval(lx, lz - q * 0.02, p * 0.58, q * 0.66), 4, iris, "eye"))
        parts.append(self.patch(oval(lx, lz - q * 0.33, p * 0.42, q * 0.27), 5, iris_light, "eye"))
        parts.append(self.patch(oval(lx, lz + q * 0.04, p * 0.29, q * 0.38), 6, dark, "eye"))
        parts.append(self.patch(oval(lx - p * 0.26, lz + q * 0.2, p * 0.2, q * 0.19), 7, white, "eye"))
        parts.append(self.patch(oval(lx + p * 0.27, lz - q * 0.34, p * 0.11, q * 0.1), 7, white, "eye"))
        # upper lash line, thick towards the outside, with a small flick
        us = (-1.02, -0.5, 0.1, 0.7, min(1.08, self.lash_reach + 0.04), min(1.3, self.lash_reach + 0.12))
        path = [(cx + side * w * u, z + h * 1.0 * lid + tilt * h * min(u, 1.1) - (0.1 * h if u < -1 else 0) + (0.14 * h if u == us[-1] else 0) - arch * h * u * u) for u in us]
        parts.append(self.stroke(path, [h * 0.05, h * 0.17, h * 0.22, h * 0.25, h * 0.2, 0.001], 7.5, lash, "lash"))
        if brow:
            parts.append(self.brow(side, cx, z + h * lid + brow_gap, w, h, tilt if brow_tilt is None else brow_tilt, brow, brow_w))
        return parts

    def brow(self, side, cx, bz, w, h, tilt, mat, width, arch=0.012):
        path = [(cx + side * w * u, bz + tilt * h * 1.25 * u + arch * (1 - u * u)) for u in (-1.0, -0.3, 0.5, self.brow_reach)]
        return self.stroke(path, [width * 0.9, width * 1.15, width * 0.9, 0.002], 8, mat, "brow")

    def shut(self, side, x, z, w, h, line, joy=False):
        """Closed eye as one drawn brush line: joy = arch upwards (laughing), otherwise a lowered lid with two lashes."""
        cx = side * x
        us = (-0.95, -0.55, 0.0, 0.55, 1.0)
        if joy:
            return [self.stroke([(cx + side * w * u, z + h * (0.32 - 0.75 * u * u)) for u in us], [0.004, h * 0.2, h * 0.27, h * 0.22, 0.004], 7, line, "shut")]

        def low(u):
            return z - h * 0.3 + h * 0.3 * u * u + h * 0.1 * u
        parts = [self.stroke([(cx + side * w * u, low(u)) for u in us], [0.004, h * 0.15, h * 0.2, h * 0.2, h * 0.1], 7, line, "shut")]
        for u in (0.55, 0.95):
            parts.append(self.stroke([(cx + side * w * u, low(u)), (cx + side * w * (u + 0.13), low(u) - h * 0.14), (cx + side * w * (u + 0.32), low(u) - h * 0.2)],
                                     [h * 0.12, h * 0.08, 0.001], 7, line, "shut"))
        return parts

    def grit(self, z, w, h, lip, smile=0.35, skew=0.0, fang=0.03):
        """Clenched teeth: one row above, one below, drawn gaps, corner teeth pointed."""
        def mid(u):
            return z - h * 0.5 + smile * h * u * u + skew * h * u

        def half(u):
            return h * 0.5 * (1 - abs(u) ** 3.5) ** 0.6

        us = [-1 + i / 9 for i in range(19)]
        out = [(w * u, mid(u) + half(u)) for u in us] + [(w * u, mid(u) - half(u)) for u in us[::-1][1:-1]]
        cx, cz = sum(p[0] for p in out) / len(out), sum(p[1] for p in out) / len(out)
        self.patch([(cx + (a - cx) * (1 + 0.014 / w), cz + (b - cz) * (1 + 0.028 / h)) for a, b in out], 0, lip, "mouth")
        self.patch(out, 1, toon("Teeth", "#FFFFFF"), "mouth")
        gap = toon("MouthIn", "#5A0B35")
        self.stroke([(w * u, mid(u)) for u in (-0.97, -0.5, 0, 0.5, 0.97)], [0.005, 0.008, 0.008, 0.008, 0.005], 2, gap, "mouth")
        for u in (-0.5, -0.17, 0.17, 0.5):
            self.stroke([(w * u, mid(u) + half(u) * 0.96), (w * u, mid(u) - half(u) * 0.96)], [0.005, 0.005], 2, gap, "mouth", 3)
        for s in (-1, 1):                                       # long corner teeth: bite over the lower row
            a, b = s * 0.62, s * 0.88
            top = [(w * a, mid(a) + half(a) * 0.8), (w * b, mid(b) + half(b) * 0.7)]
            tip = w * (a + b) / 2, mid(s * 0.75) - fang
            self.stroke([(w * a, mid(a) + half(a) * 0.5), tip, (w * b, mid(b) + half(b) * 0.3)], [0.005, 0.007, 0.005], 4, gap, "fang", 1)
            self.patch(top + [tip], 3, toon("Teeth", "#FFFFFF"), "fang")

    def smirk(self, z, w, line, lift=0.03, fang=0.045):
        """Closed mouth, one corner up, one fang showing."""
        def y(u):
            return z - 0.012 + lift * u + 0.022 * u * u
        self.stroke([(w * u, y(u)) for u in (-0.9, -0.4, 0.1, 0.6, 1.0)], [0.005, 0.02, 0.025, 0.026, 0.016], 2, line, "mouth")
        self.stroke([(w * 0.93, y(1.0) + 0.02), (w * 1.05, y(1.0) + 0.002), (w * 1.04, y(1.0) - 0.018)], [0.003, 0.014, 0.003], 2, line, "mouth")
        a, b = 0.42, 0.68
        rim = [(w * (a - 0.05), y(a)), (w * (b + 0.05), y(b)), (w * (a + b) / 2, y(0.55) - fang - 0.012)]
        self.patch(rim, 1, toon("LashInk", INK), "fang")
        self.patch([(w * a, y(a)), (w * b, y(b)), (w * (a + b) / 2, y(0.55) - fang)], 3, toon("Teeth", "#FFFFFF"), "fang")

    def mouth(self, z, w, h, lip, smile=0.35, x=0.0, fangs=True, teeth=False, fang=0.05, skew=0.0):
        """Open mouth; fangs and tongue. smile = how far the corners rise, skew = lopsided grin."""
        def upper(u):
            return z + smile * h * u * u + skew * h * u

        n = 14
        us = [-1 + 2 * i / n for i in range(n + 1)]
        up = [(x + w * u, upper(u)) for u in us]
        low = [(x + w * u, upper(u) - h * (1 - abs(u) ** 2.6) ** 0.7) for u in us[::-1][1:-1]]
        outline = up + low
        cx, cz = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
        ring = [(cx + (a - cx) * (1 + 0.012 / w), cz + (b - cz) * (1 + 0.026 / h)) for a, b in outline]
        self.patch(ring, 0, lip, "mouth")
        self.patch(outline, 1, toon("MouthIn", "#5A0B35"), "mouth")
        self.patch([(x + w * 0.52 * math.cos(math.tau * j / 28), z - h * 0.76 + h * 0.2 * math.sin(math.tau * j / 28)) for j in range(28)],
                   2, toon("Tongue", "#F2608E"), "mouth")
        white = toon("Teeth", "#FFFFFF")
        if teeth:
            top = [(x + w * 0.9 * u, upper(0.9 * u) - 0.002) for u in us]
            self.patch(top + [(a, b - h * 0.2 * (1 - abs(u) ** 4)) for (a, b), u in list(zip(top, us))[::-1]], 3, white, "mouth")
        if fangs:
            for s in (-1, 1):
                a, b = x + s * w * 0.56, x + s * w * 0.8
                self.patch([(a, upper(s * 0.56)), (b, upper(s * 0.8)), ((a + b) / 2, upper(s * 0.68) - fang)], 4, white, "fang")


# ---------------------------------------------------------------------------- Limbs
class Limb:
    """Two straight parts and an end piece (hand or foot). All coordinates in the space of the character's root."""

    def __init__(self, name, root, body, shoulder, l1, l2, r, mat, end, bend, spikes=0, cuff=None, studs=True):
        self.body, self.shoulder, self.l1, self.l2, self.bend, self.name = body, Vector(shoulder), l1, l2, Vector(bend), name
        self.parts = []
        for ln, tag, r0, r1 in ((l1, "up", r * 1.15, r), (l2, "low", r, r * 0.85)):
            m = Mesh()
            m.tube([(0, 0, 0), (0, 0, ln / 2), (0, 0, ln)], [r0, (r0 + r1) / 2 * 0.9, r1], mat)
            for i in range(spikes if tag == "low" else 0):              # bristles
                z = ln * (0.25 + 0.5 * i / max(spikes - 1, 1))
                for s in (-1, 1):
                    m.tube([(0, 0, z), (s * r * 1.5, 0, z + r * 0.5), (s * r * 2.3, 0, z + r * 1.3)], [r * 0.4, r * 0.25, 0.001], mat, seg=6)
            if cuff and tag == "low":                                   # studded wristband
                m.cyl((0, 0, ln * 0.74), (0, 0, ln * 0.92), r * 1.75, cuff, seg=18)
                for k in range(8 if studs else 0):
                    a = math.tau * k / 8
                    d = Vector((math.cos(a), math.sin(a), 0))
                    c = Vector((0, 0, ln * 0.83))
                    m.tube([c + d * r * 1.6, c + d * r * 2.9], [r * 0.5, 0.001], toon("Stud", "#FFF3DC", "#C9A9C9"), seg=6)
            self.parts.append(m.object(f"{name}_{tag}", root))
        self.end = end
        if end:
            end.parent = root

    def solve(self, target, end_rot=None):
        """Bends the limb so that its end reaches `target`. end_rot: rotation matrix (3x3) of hand/foot, default along the lower part."""
        s = self.body.matrix_basis @ self.shoulder
        t = Vector(target)
        d = t - s
        dist = min(d.length, (self.l1 + self.l2) * 0.999)
        d.normalize()
        a = (self.l1 ** 2 - self.l2 ** 2 + dist ** 2) / (2 * dist)
        side = self.bend - d * self.bend.dot(d)
        elbow = s + d * a + side.normalized() * math.sqrt(max(self.l1 ** 2 - a * a, 0))
        t = s + d * dist
        for ob, p, q in ((self.parts[0], s, elbow), (self.parts[1], elbow, t)):
            ob.location = p
            ob.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
        if self.end:
            self.end.location = t
            self.end.rotation_euler = (end_rot or (t - elbow).to_track_quat("Z", "Y").to_matrix()).to_euler()
        return t

    def objects(self):
        return self.parts + ([self.end] if self.end else [])


def hand(name, mat, kind="fist", size=1.0, flip=1):
    """Hand along +z, seen from -y. kind: fist | horns | open | point; flip = side of the thumb (+1: towards +x)."""
    m = Mesh()
    k = size
    m.ball((0, 0, 0.05 * k), (0.052 * k, 0.036 * k, 0.055 * k), mat)
    longs = {"fist": (), "horns": (0, 3), "open": (0, 1, 2, 3), "point": (3,)}[kind]
    for i in range(4):
        x = (-0.042 + 0.028 * i) * k * flip
        if i in longs:
            ln = (0.1 if i in (0, 3) else 0.115) * k
            fan = (i - 1.5) * 0.02 * k * flip * (1.4 if kind == "open" else 0.8)
            m.tube([(x, 0, 0.075 * k), (x + fan * 0.6, -0.004, 0.075 * k + ln * 0.6), (x + fan, 0, 0.08 * k + ln)], [0.0165 * k, 0.0155 * k, 0.013 * k], mat, seg=8)
        else:
            m.tube([(x, 0, 0.08 * k), (x, -0.04 * k, 0.1 * k), (x, -0.052 * k, 0.06 * k)], [0.016 * k, 0.017 * k, 0.015 * k], mat, seg=8)
    if kind == "open":
        m.tube([(0.03 * k * flip, 0, 0.03 * k), (0.08 * k * flip, -0.01, 0.06 * k), (0.105 * k * flip, -0.01, 0.1 * k)], [0.018 * k, 0.017 * k, 0.013 * k], mat, seg=8)
    else:
        m.tube([(0.045 * k * flip, -0.01, 0.03 * k), (0.045 * k * flip, -0.05 * k, 0.055 * k), (0.0, -0.066 * k, 0.07 * k)], [0.017 * k, 0.017 * k, 0.014 * k], mat, seg=8)
    return m.object(name, line=LINE * 0.8)


def boot(name, mat, sole, size=1.0):
    """Boot: ankle at the origin, toe towards -y, sole at z = -0.09 * size."""
    m, k = Mesh(), size
    m.tube([(0, 0.01 * k, -0.05 * k), (0, 0, 0.0), (0, 0, 0.07 * k)], [0.052 * k, 0.047 * k, 0.055 * k], mat, seg=14)
    m.ball((0, -0.065 * k, -0.045 * k), (0.066 * k, 0.11 * k, 0.045 * k), mat)
    m.ball((0, -0.05 * k, -0.075 * k), (0.074 * k, 0.13 * k, 0.018 * k), sole)
    return m.object(name)


class Arm:
    """An arm that reaches and holds, hanging on the joint arm_l or arm_r. Free, it swings with walk(), face() and pose() like the stiff
    arm; between reach() and release() the hand stays at its target. Call bake(last frame) once all movement of the figure is set.
        hero = kit.figure("Hero", reach=True)
        hand = hero.arms["r"]
        hand.hold(cup)                                 # origin of the object = where the fist closes around it, z = up
        hand.reach(h.frame_at(1), (0.2, -0.3, 0.3))    # on the way from the key before, there at second 1
        hand.reach(h.frame_at(2), (0.3, -0.1, 0.7), tilt=(0, 30, 0))
        hand.release(h.frame_at(3))
        hand.bake(h.frame_at(5))
    Targets in the space of the joint "body": x right in the picture, -y to the front, z up, 0 = hip, 0.45 = shoulder, 0.8 = eyes."""

    def __init__(self, name, joint, side, mat, cuff, wrist, l1=0.192, l2=0.183):
        self.joint, self.thing, self.keys, self.wrist = joint, None, [], Vector(wrist)
        self.size = 1.25
        fist = hand(name + "_Hand", mat, "fist", self.size, side)
        self.limb = Limb(name, joint, empty(name + "_still", parent=joint), (0, 0, 0), l1, l2, 0.031, mat, fist, (side * 0.8, 0.25, -0.6), cuff=cuff, studs=False)
        self.grip = Matrix(((0, -side, 0), (0, 0, -1), (side, 0, 0)))      # fingers to the front, palm inwards, thumb side up
        self._place(self.wrist, 0.0, Matrix.Identity(3))

    def hold(self, thing):
        thing.parent, self.thing = self.joint, thing
        self._place(self.wrist, 0.0, Matrix.Identity(3))

    def reach(self, frame, target, tilt=(0, 0, 0)):
        """Hand at `target` from this frame on; tilt = the held object leans, degrees around x, y, z."""
        self.keys.append((frame, Vector(target), Vector(tilt)))

    def release(self, frame):
        """Arm hangs again from this frame on (a held object stays in the fist)."""
        self.keys.append((frame, None, Vector((0, 0, 0))))

    def _place(self, at, grip, turn):
        """at = hand in joint space, grip = 0 (hand follows the arm) to 1 (hand upright around the object), turn = direction of the object."""
        at = self.limb.solve(at)
        fist = self.limb.end
        if self.thing:
            rot = fist.rotation_euler.to_quaternion().slerp((turn @ self.grip).to_quaternion(), grip).to_matrix()
            fist.rotation_euler = rot.to_euler()
            self.thing.location = at + rot @ Vector((0, -0.031, 0.074)) * self.size
            self.thing.rotation_euler = (rot @ self.grip.transposed()).to_euler()

    def bake(self, last):
        keys = sorted(self.keys, key=lambda k: k[0])
        if not keys:
            return
        swing = {fc.array_index: fc for fc in h.iter_fcurves(self.joint) if fc.data_path == "rotation_euler"}
        obs, before = self.limb.objects() + ([self.thing] if self.thing else []), None
        for f in range(1, last + 1):
            angle = Euler([swing[i].evaluate(f) if i in swing else self.joint.rotation_euler[i] for i in range(3)]).to_matrix().transposed()

            def spot(key):                                       # hand of one key in joint space at this frame
                return (self.wrist, 0.0) if key[1] is None else (angle @ (key[1] - self.joint.location), 1.0)
            n = next((i for i, k in enumerate(keys) if k[0] > f), len(keys))
            a, b = keys[max(n - 1, 0)], keys[min(n, len(keys) - 1)]
            u = 0.0 if a is b else min(max((f - a[0]) / max(b[0] - a[0], 1), 0), 1)
            u = u * u * (3 - 2 * u)
            (p, g), (q, k) = spot(a), spot(b)
            tilt = a[2].lerp(b[2], u)
            now = (p.lerp(q, u), g + (k - g) * u, angle @ Euler([math.radians(v) for v in tilt]).to_matrix())
            if before and (now[0] - before[0]).length < 1e-6 and now[1:] == before[1:]:
                continue
            before = now
            self._place(*now)
            for ob in obs:
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)
        for ob in obs:                                           # holds stay still instead of drifting to the next key
            for fc in h.iter_fcurves(ob):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


# ---------------------------------------------------------------------------- Character
def _faces(head, bvh, name, iris, iris_light, brow, line, lift):
    """Eyes, brows and mouth for the four expressions of scripts/figure.py: expression → objects."""
    lash, brow_mat = toon("LashInk", INK), toon(name + "_Brow", brow)
    line_mat, inside = toon(name + "_FaceLine", line), toon("MouthIn", "#5A0B35")
    iris_mats = dict(iris=toon(name + "_Iris", iris), iris_light=toon(name + "_IrisLight", iris_light), lash=lash, brow=brow_mat)
    x, z, w, hh = 0.118, 0.275, 0.094, 0.125
    mz = 0.105                                                # height of the closed mouth

    def neutral(f):
        for s in (-1, 1):
            f.eye(s, x, z, w, hh, lid=0.9, tilt=0.0, arch=0.2, brow_gap=0.034, brow_tilt=-0.03, **iris_mats)
        f.stroke([(-0.07, mz + 0.012), (-0.03, mz), (0.03, mz), (0.07, mz + 0.012)], [0.004, 0.016, 0.016, 0.004], 2, line_mat, "mouth")

    def happy(f):
        for s in (-1, 1):
            f.shut(s, x, z, w, hh, line_mat, joy=True)
            f.brow(s, s * x, z + hh * 0.8, w, hh, 0.02, brow_mat, 0.03)
        f.mouth(0.145, 0.12, 0.115, lash, smile=0.3)

    def sad(f):
        for s in (-1, 1):
            f.eye(s, x, z, w, hh, lid=0.55, tilt=-0.2, look=(0, -0.14), brow_gap=0.05, brow_tilt=-0.26, **iris_mats)
        f.stroke([(-0.075, mz - 0.016), (-0.035, mz + 0.008), (0.035, mz + 0.008), (0.075, mz - 0.016)], [0.004, 0.017, 0.017, 0.004], 2, line_mat, "mouth")

    def surprised(f):
        for s in (-1, 1):
            f.eye(s, x, z - 0.022, w, hh * 0.98, lid=1.0, tilt=0.0, iris_k=0.68, arch=0.42, **{**iris_mats, "brow": None})
            f.brow(s, s * x, z + hh + 0.022, w, hh, -0.06, brow_mat, 0.024, arch=0.035)
        for layer, (a, b, mat) in enumerate(((0.054, 0.062, lash), (0.044, 0.052, inside))):
            f.patch([(a * math.cos(math.tau * j / 32), mz - 0.012 + b * math.sin(math.tau * j / 32)) for j in range(32)], layer, mat, "mouth")
        f.patch([(0.028 * math.cos(math.tau * j / 24), mz - 0.043 + 0.014 * math.sin(math.tau * j / 24)) for j in range(24)], 2, toon("Tongue", "#F2608E"), "mouth")

    out = {}
    for draw in (neutral, happy, sad, surprised):
        before = set(head.children)
        f = Face(bvh, head, f"{name}_{draw.__name__}", lift)
        f.lash_reach = f.brow_reach = 0.98                    # ends at the eye, otherwise it sticks out of the round head
        draw(f)
        out[draw.__name__] = [o for o in head.children if o not in before]
    return out


def ground_shadow(name, pos, rx, ry, follow=None):
    """Flat shadow on the ground; with `follow` it stays under that object, without going up or down with it."""
    mat = bpy.data.materials.get("GroundShadow")
    if not mat:
        mat = bpy.data.materials.new("GroundShadow")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        em, tr, mx, out = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
        em.inputs[0].default_value, mx.inputs[0].default_value = rgb("#35195F"), 0.28
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        mat.surface_render_method = "BLENDED"
    m = Mesh()
    m.add([(rx * math.cos(math.tau * j / 48), ry * math.sin(math.tau * j / 48), 0) for j in range(48)], [tuple(range(48))], mat, False)
    ob = m.object(name + "_Shadow", at=(pos[0], pos[1], pos[2] + 0.006), line=0)
    if follow:
        c = ob.constraints.new("COPY_LOCATION")
        c.target, c.use_z = follow, False
    return ob


def figure(name, pos=(0, 0, 0), color="#FF9A3D", limbs="#4A3A72", accent="#F01E7E", iris="#7B2FD0", iris_light="#E58BFF",
           brow="#471024", line=INK, gloss="#8C7BC4", fur=True, feelers=True, size=1.0, reach=False):
    """A cheeky anime creature about 1 m tall that faces the camera: big head, thin arms, big fists, heavy boots.
    `fur`: large tufts or smooth and shiny; `line`: colour of closed eyes and mouth (light on a dark head); `gloss`: highlight of the smooth skin;
    `reach`: arms with elbows that can reach and hold (hero.arms["l"], hero.arms["r"], see Arm). Returns a Figure
    (scripts/figure.py). A film's own character starts as a copy: change forms and colours, keep joints and expressions."""
    k = 0.62 * size                                           # built 1.6 units tall, so that the outline keeps its share of the head
    root = empty(name, pos)
    root.scale = (k, k, k)
    skin = toon(name + "_Skin", color, shadow_of(color), rim=edge_of(color), gloss=None if fur else gloss, fur=fur)
    face = toon(name + "_Face", color, shadow_of(color), rim=edge_of(color), gloss=None if fur else gloss, fur=fur, step=FACE_STEP)
    limb = toon(name + "_Limb", limbs, shadow_of(limbs), rim=edge_of(limbs))
    boots, bright = toon("Black", "#2C2140", "#170F24", rim="#B0489E"), toon(name + "_Accent", accent, shadow_of(accent), gloss="#FFB3D6")
    hip = 0.42
    joints = {"body": empty(name + "_body", (0, 0, hip), root)}
    joints["head"] = empty(name + "_head", (0, 0, 0.56), joints["body"])

    m = Mesh()
    m.lathe([(-0.06, 0.0), (-0.04, 0.14), (0.1, 0.225), (0.26, 0.235), (0.42, 0.19), (0.56, 0.12), (0.6, 0.0)], skin, depth=0.85)
    if fur:
        m.tufts(110, 0.11, 0.03, skin, seed=3)
    m.object(name + "_Body", joints["body"])

    m = Mesh()
    m.lathe([(-0.01, 0.0), (0.0, 0.13), (0.1, 0.27), (0.24, 0.31), (0.38, 0.27), (0.48, 0.15), (0.51, 0.0)], face, depth=0.88)
    bvh = m.bvh()
    if fur:
        m.tufts(150, 0.11, 0.032, face, seed=5, skip=lambda p, n: p.y < -0.05 and abs(p.x) < 0.235 and 0.02 < p.z < 0.44,
                drop=lambda p, n: p.y < -0.04 and abs(p.x) < 0.27 and 0.3 < p.z < 0.455)
        for i, x in enumerate((-0.08, 0.0, 0.08)):            # fringe that stands up
            m.tube([(x, -0.06, 0.47), (x * 1.5 + 0.02, -0.09, 0.55), (x * 2.1 + 0.05, -0.09, 0.61 + 0.04 * (i % 2))], [0.045, 0.032, 0.001], face,
                   seg=7, normals=Vector((0, -0.6, 0.7)))
    m.object(name + "_Head", joints["head"])
    if feelers:
        m = Mesh()
        for s in (-1, 1):
            path = smooth_curve([(s * 0.13, 0, 0.43), (s * 0.2, -0.01, 0.58), (s * 0.31, -0.02, 0.68)], 5)
            m.tube(path, [0.026 - 0.008 * i / (len(path) - 1) for i in range(len(path))], limb, seg=10)
            m.ball(path[-1], 0.045, bright, seg=14)
        m.object(name + "_Feelers", joints["head"])

    arms = {}
    for s, side in ((-1, "l"), (1, "r")):                     # l and r as seen by the camera
        arm = joints["arm_" + side] = empty(f"{name}_arm_{side}", (s * 0.17, -0.02, 0.45), joints["body"])
        elbow, wrist = Vector((s * 0.13, 0.015, -0.14)), Vector((s * 0.19, -0.05, -0.3))
        if reach:
            arms[side] = Arm(f"{name}_Arm_{side}", arm, s, limb, bright, wrist)
        else:
            m = Mesh()
            m.tube(smooth_curve([(0, 0, 0), elbow, wrist], 4), 0.031, limb, seg=10)
            d = (wrist - elbow).normalized()
            m.cyl(wrist - d * 0.055, wrist - d * 0.005, 0.052, bright, seg=18)
            m.object(f"{name}_Arm_{side}", arm)
            fist = hand(f"{name}_Hand_{side}", limb, "fist", 1.25, s)
            back = (Vector((0, 1, 0)) - d * d.y).normalized()
            fist.parent, fist.location = arm, wrist
            fist.rotation_euler = Matrix((back.cross(d), back, d)).transposed().to_euler()

        leg = joints["leg_" + side] = empty(f"{name}_leg_{side}", (s * 0.12, 0, hip), root)
        ankle = Vector((s * 0.015, 0, 0.127 - hip))
        m = Mesh()
        m.tube([(0, 0, 0.02), ankle / 2, ankle], [0.05, 0.043, 0.043], limb, seg=12)
        m.object(f"{name}_Leg_{side}", leg)
        shoe = boot(f"{name}_Boot_{side}", boots, bright, 1.25)
        shoe.parent, shoe.location, shoe.rotation_euler = leg, ankle, (0, 0, s * 0.25)

    ground_shadow(name, pos, 0.3 * size, 0.15 * size, root)
    faces = _faces(joints["head"], bvh, name, iris, iris_light, brow, line, 0.008 if fur else 0.004)
    out = Figure(root, joints, faces, leg=hip * k)
    out.arms = arms
    return out


# ---------------------------------------------------------------------------- Set
def gradient_sky(name, stops):
    """Sky as a gradient from the bottom to the top of the picture, independent of the camera. stops: [(height 0 … 1, colour), …]."""
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree
    tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    nt.links.new(sep.outputs[1], ramp.inputs[0])
    e = ramp.color_ramp.elements
    for el, (at, color) in zip((e[0], e[1]), (stops[0], stops[-1])):
        el.position, el.color = at, rgb(color)
    for at, color in stops[1:-1]:
        e.new(at).color = rgb(color)
    nt.links.new(ramp.outputs[0], nt.nodes["Background"].inputs["Color"])
    bpy.context.scene.world = w


def cloud(m, x, z, size, y, light, shade, seed):
    """Flat anime cloud: round bumps on a straight base, a second, darker layer below."""
    rng = random.Random(seed)
    for k, (mat, drop) in enumerate(((light, 0.0), (shade, 0.42))):
        for i in range(7):
            u = -1 + i / 3
            rad = size * (0.2 + 0.3 * (1 - u * u)) * rng.uniform(0.85, 1.15) * (1 - 0.25 * k)
            pts = [(x + u * size * 1.5 + rad * 1.25 * math.cos(math.pi * j / 18), z - drop * size * 0.28 + rad * (1 - drop) * math.sin(math.pi * j / 18)) for j in range(19)]
            m.plate(pts, y - 0.02 * k - 0.001 * i, y + 0.005 - 0.02 * k, mat)


def star(m, x, z, r, y, mat):
    """Four-pointed star."""
    pts = [(x + (r if k % 2 == 0 else r * 0.22) * math.cos(k * math.pi / 4), z + (r if k % 2 == 0 else r * 0.22) * math.sin(k * math.pi / 4)) for k in range(8)]
    m.plate(pts, y, y + 0.02, mat)


MOODS = {   # sky from bottom to top, ground, pool of light, two rows of hills, cloud and its shadow, light from, tint of the light, stars
    "day": (((0.0, "#FFE9EF"), (1.0, "#CDBDF2")), "#B9A3E0", "#CDBCEE", ("#C9B4EA", "#D9C8F1"), ("#FFF6FF", "#EBDCF8"),
            (-0.5, -0.65, 0.75), "#FFFFFF", 0),
    "evening": (((0.25, "#FFA0C4"), (0.6, "#C77BDD"), (1.0, "#6A45B8")), "#A77FD6", "#C9A8EE", ("#7A4DB5", "#9A6BD0"), ("#F2A9D8", "#D98AD2"),
                (-0.5, -0.65, 0.75), "#FFFFFF", 14),
    "night": (((0.2, "#5B3FA0"), (0.6, "#35206E"), (1.0, "#1C1242")), "#7A5FC0", "#9A82DA", ("#4A3390", "#5F45A8"), ("#7B62C4", "#6650AC"),
              (0.5, -0.6, 0.7), "#B9B4F0", 34),
}


def stage(mood="day"):
    """Plain set with the light of the style: flat ground with a pool of light, two rows of hills, clouds, gradient sky."""
    sky, ground, pool, hills, clouds, source, tint, stars = MOODS[mood]
    setup_look()
    stage_light(source, tint)
    gradient_sky("Sky", sky)
    m = Mesh()
    m.add([(-40, -14, 0), (40, -14, 0), (40, 15, 0), (-40, 15, 0)], [(0, 1, 2, 3)], toon("StageGround", ground), False)
    m.add([(1.5 * math.cos(math.tau * j / 64), 0.05 + 0.75 * math.sin(math.tau * j / 64), 0.003) for j in range(64)], [tuple(range(64))], toon("StagePool", pool), False)
    for row, (color, top, y) in enumerate(((hills[0], 0.45, 14.0), (hills[1], 1.15, 14.6))):
        line = [(-24 + 0.5 * i, top + 0.32 * math.sin(0.55 * i * 0.5 + 2.1 * row) + 0.14 * math.sin(1.3 * i * 0.5 + row)) for i in range(97)]
        m.plate([(-24, -0.5), (24, -0.5)] + line[::-1], y, y + 0.1, toon(f"StageHill{row}", color))
    light, shade = toon("StageCloud", clouds[0]), toon("StageCloudShade", clouds[1])
    for i, (x, z, size) in enumerate(((-3.4, 1.75, 0.55), (1.2, 1.95, 0.4), (6.2, 1.8, 0.7), (-9.5, 2.6, 1.3), (4.0, 3.9, 1.0), (12, 3.0, 1.5))):
        cloud(m, x, z, size, 15.4, light, shade, 20 + i)
    rng = random.Random(4)
    for _ in range(stars):
        star(m, rng.uniform(-8, 8), rng.uniform(2.6, 6), rng.uniform(0.05, 0.13), 15.8, toon("Star", "#FFF6FF"))
    m.object("Stage", line=0)


def tree(pos, size=1.0, leaves="#35B79A", trunk="#8A4E5E"):
    """A round tree with shaggy leaves."""
    k, line = size, LINE * 0.62 * size
    crown, bark = toon("Leaves" + leaves, leaves, shadow_of(leaves), rim=edge_of(leaves), fur=True), toon("Trunk" + trunk, trunk, shadow_of(trunk))
    m = Mesh()
    m.tube([(0, 0, -0.02 * k), (0, 0, 0.2 * k), (0.01 * k, 0, 0.6 * k)], [0.085 * k, 0.058 * k, 0.05 * k], bark, seg=14)
    m.object("Trunk", at=pos, line=line)
    ground_shadow("Tree", pos, 0.36 * k, 0.15 * k)
    m = Mesh()
    for (x, y, z), r in (((0, 0, 0.78), 0.27), ((-0.19, 0.02, 0.66), 0.18), ((0.2, -0.01, 0.68), 0.19), ((0.03, 0.0, 1.02), 0.19)):
        m.ball((x * k, y * k, z * k), r * k, crown)
    m.tufts(130, 0.08 * k, 0.026 * k, crown, seed=10)
    m.object("Crown", at=pos, line=line)
