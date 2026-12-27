"""Drawn anime look (Blender, EEVEE): two-tone toon material, black outlines, organic shapes, drawn-on faces, poseable body.

Figures face -y (towards the camera), x is the figure's left, z up, metres. All parts of one figure hang on one armature.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, geometry
from mathutils.bvhtree import BVHTree

from scripts import scene_helpers as h

V = Vector


# ---------------------------------------------------------------------------- Look
def setup_look():
    """Flat, saturated colours: no film-like tone mapping."""
    vs = bpy.context.scene.view_settings
    vs.view_transform = "Standard"
    vs.look = "None"
    bpy.context.scene.render.film_transparent = False


def backdrop(color):
    """Background colour ("#rrggbb") that only the camera sees (it does not light the figures)."""
    w = bpy.data.worlds.new("Backdrop")
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    lp = n.new("ShaderNodeLightPath")
    n["Background"].inputs["Color"].default_value = (*h.linear(color), 1)
    l.new(lp.outputs["Is Camera Ray"], n["Background"].inputs["Strength"])
    bpy.context.scene.world = w


hexc = h.linear            # '#rrggbb' (as seen on screen) -> linear colour, the same function for all styles


SUN = Vector((-0.6, -0.85, 0.75)).normalized()


def cel_light(m, flatten=0.9, wobble=0.0, stretch=(1, 1, 1)):
    """Brightness of the surface like on a painted cel: the form is turned towards the camera (few, simple shadow shapes) and nothing casts
    a shadow on it. wobble = brush-like unrest of the shadow edge. Returns a node output (about -1 to 1)."""
    n, l = m.node_tree.nodes, m.node_tree.links
    geo = n.new("ShaderNodeNewGeometry")

    def vec(op, a, b=None, scale=None):
        x = n.new("ShaderNodeVectorMath")
        x.operation = op
        l.new(a, x.inputs[0])
        if b is not None:
            if isinstance(b, Vector):
                x.inputs[1].default_value = b
            else:
                l.new(b, x.inputs[1])
        if scale is not None:
            x.inputs["Scale"].default_value = scale
        return x
    turned = vec("NORMALIZE", vec("ADD", geo.outputs["Normal"], vec("SCALE", geo.outputs["Incoming"], scale=flatten).outputs[0]).outputs[0])
    out = vec("DOT_PRODUCT", turned.outputs[0], SUN).outputs["Value"]
    if wobble:
        tc, mp, nz, ad = (n.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMath"))
        mp.inputs["Scale"].default_value = stretch
        l.new(tc.outputs["Object"], mp.inputs[0])
        l.new(mp.outputs[0], nz.inputs["Vector"])
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.6, 6
        ad.operation = "MULTIPLY_ADD"
        l.new(nz.outputs[0], ad.inputs[0])
        ad.inputs[1].default_value = wobble
        l.new(out, ad.inputs[2])
        out = ad.outputs[0]
    return out


def painted(name, tones, edges, flatten=0.0, wobble=0.9, stretch=(1.6, 1.6, 0.35)):
    """Background painting: several tones with brush-like edges, no line. tones from dark to light, edges between them (0 to 1)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, em, ramp, half = (n.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeValToRGB", "ShaderNodeMath"))
    half.operation = "MULTIPLY_ADD"
    l.new(cel_light(m, flatten, wobble, stretch), half.inputs[0])
    half.inputs[1].default_value, half.inputs[2].default_value = 0.5, 0.5 - wobble * 0.25
    l.new(half.outputs[0], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*hexc(tones[0]), 1)
    e[1].position, e[1].color = 1.0, (*hexc(tones[-1]), 1)
    for t0, t1, x in zip(tones, tones[1:], edges):          # short, soft transitions like wet paint
        e.new(x - 0.012).color = (*hexc(t0), 1)
        e.new(x + 0.012).color = (*hexc(t1), 1)
    l.new(ramp.outputs[0], em.inputs["Color"])
    l.new(em.outputs[0], out.inputs["Surface"])
    return m


def toon(name, light, shadow, high=None, edge=0.3, high_edge=0.93):
    """Two tones with a hard edge, optional third tone for highlights. Colours as '#rrggbb'. Needs one sun of strength pi."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, em = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission")
    dif, s2r = n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeShaderToRGB")
    dif.inputs["Color"].default_value = (1, 1, 1, 1)
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*hexc(shadow), 1)
    e[1].position, e[1].color = edge, (*hexc(light), 1)
    if high:
        x = e.new(high_edge)
        x.color = (*hexc(high), 1)
    l.new(dif.outputs[0], s2r.inputs[0])
    l.new(s2r.outputs[0], ramp.inputs[0])
    l.new(ramp.outputs[0], em.inputs["Color"])
    l.new(em.outputs[0], out.inputs["Surface"])
    return m


def drawn(name, main, inner=None, band=None, band_w=0.02, cut=False, high=None, edge=0.35, flatten=0.9, glow=None, half=0.13, glow_edge=0.9, by_hand=False):
    """Toon material that reads drawn information from the mesh (see `draw`): ink lines, shadow wedges, hair streaks and a region.
    main/inner/band = (light, shadow) as '#rrggbb'. Region < 0: `inner` colours, or a hole with cut=True; 0..band_w: `band` (trim).
    Between light and shadow lies a half tone (`half` = its width), `glow` = colour of the brightest planes; both give the form depth.
    by_hand: no computed light at all, only the shapes set by hand (attributes shade, half, gleam; negative = inside)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, em = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission")
    bright = cel_light(m, flatten)

    def attr(k):
        x = n.new("ShaderNodeAttribute")
        x.attribute_name = k
        return x.outputs["Fac"]

    def math_(op, a, b):
        x = n.new("ShaderNodeMath")
        x.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                x.inputs[i].default_value = v
            else:
                l.new(v, x.inputs[i])
        return x.outputs[0]

    def mix(f, a, b):
        x = n.new("ShaderNodeMix")
        x.data_type = "RGBA"
        l.new(f, x.inputs["Factor"])
        for k, v in (("A", a), ("B", b)):
            sock = [q for q in x.inputs if q.name == k and q.type == "RGBA"][0]
            if isinstance(v, str):
                sock.default_value = (*hexc(v), 1)
            else:
                l.new(v, sock)
        return [q for q in x.outputs if q.type == "RGBA"][0]

    shade = attr("shade")
    lit = math_("MULTIPLY", math_("GREATER_THAN", bright, edge), math_("GREATER_THAN", shade, 0.0))
    full = math_("MULTIPLY", math_("GREATER_THAN", bright, edge + half), math_("GREATER_THAN", shade, 0.0055))
    if by_hand:
        lit = math_("GREATER_THAN", shade, 0.0)
        full = math_("MULTIPLY", lit, math_("GREATER_THAN", attr("half"), 0.0))

    def tone(pair):
        a, b = ([int(q[i:i + 2], 16) for i in (1, 3, 5)] for q in pair)
        between = "#" + "".join(f"{round(x * 0.52 + y * 0.48):02x}" for x, y in zip(a, b))
        return mix(full, mix(lit, pair[1], between), pair[0])
    col = tone(main)
    if glow and by_hand:
        col = mix(math_("MULTIPLY", full, math_("LESS_THAN", attr("gleam"), 0.0)), col, glow)
    elif glow:
        col = mix(math_("MULTIPLY", math_("GREATER_THAN", bright, glow_edge), math_("GREATER_THAN", shade, 0.012)), col, glow)
    if high:
        sheen = "#" + "".join(f"{round(int(main[0][i:i + 2], 16) * 0.68 + int(high[0][i:i + 2], 16) * 0.32):02x}" for i in (1, 3, 5))
        col = mix(math_("LESS_THAN", attr("streak"), 0.13), col, sheen)          # broad, dull sheen around the bright streak
        col = mix(math_("LESS_THAN", attr("streak"), 0.0), col, high[0])
    reg = attr("region")
    if band:
        col = mix(math_("LESS_THAN", reg, band_w), col, tone(band))
        col = mix(math_("COMPARE", reg, band_w), col, "#120c10")
        col.node.inputs["Factor"].links[0].from_node.inputs[2].default_value = 0.0022
    if inner:
        col = mix(math_("LESS_THAN", reg, 0.0), col, tone(inner))
    if inner or band or cut:
        f = math_("COMPARE", reg, 0.0)
        f.node.inputs[2].default_value = 0.002
        col = mix(f, col, "#120c10")
    col = mix(math_("LESS_THAN", attr("ink"), 0.0), col, "#120c10")
    l.new(col, em.inputs["Color"])
    if cut:
        _hole(m, em.outputs[0], out)
    else:
        l.new(em.outputs[0], out.inputs["Surface"])
    return m


def _hole(m, surface, out):
    """Surface vanishes where region < 0."""
    n, l = m.node_tree.nodes, m.node_tree.links
    at, gt, tr, mx = (n.new(k) for k in ("ShaderNodeAttribute", "ShaderNodeMath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    at.attribute_name = "region"
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.0
    l.new(at.outputs["Fac"], gt.inputs[0])
    l.new(gt.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(surface, mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])


def ink_cut():
    """Outline ink that also vanishes in the cut region."""
    m = bpy.data.materials.get("InkCut")
    if not m:
        m = flat("InkCut", "#120c10", outline=True)
        n = m.node_tree.nodes
        _hole(m, [x for x in n if x.type == "EMISSION"][0].outputs[0], [x for x in n if x.type == "OUTPUT_MATERIAL"][0])
    return m


def flat(name, color, outline=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, em = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*hexc(color), 1)
    l.new(em.outputs[0], out.inputs["Surface"])
    if outline:
        m.use_backface_culling = True
        m.use_backface_culling_shadow = True
    return m


def ink():
    return bpy.data.materials.get("Ink") or flat("Ink", "#120c10", outline=True)


LINE = 1.0                 # thickness of all contours (measured against the references: 4 to 5 px on a face 400 px wide)


def swell(obj):
    """Contour like a brush line: a little thinner on the lit side, swelling on the shadow side and below; it never fades out."""
    g = obj.vertex_groups.new(name="Ink")
    for v in obj.data.vertices:
        g.add([v.index], min(1.0, max(0.66, 0.8 - 0.35 * v.normal.dot(SUN))), "REPLACE")


def outline(obj, width=0.006, mat=None):
    """Black contour: a slightly larger, inside-out copy of the shape."""
    width *= LINE
    k = len(obj.data.materials)
    obj.data.materials.append(mat or (ink_cut() if obj.get("cut") else ink()))
    m = obj.modifiers.new("Outline", "SOLIDIFY")
    m.thickness, m.offset = width, 1
    m.use_flip_normals, m.use_rim = True, False
    m.material_offset = k
    if "Ink" in obj.vertex_groups:          # thinner line towards hair tips
        m.vertex_group, m.thickness_vertex_group = "Ink", 0.0


# ---------------------------------------------------------------------------- Shapes (verts, faces)
def tube(points, radii, n=20, flatten=1.0, side=None):
    """Closed round limb through `points`; `flatten` squeezes it across `side`."""
    P = [V(p) for p in points]
    ax0, ax1 = (P[1] - P[0]).normalized(), (P[-1] - P[-2]).normalized()
    rings = [(P[0] - ax0 * radii[0] * c, radii[0] * s, ax0) for c, s in ((0.95, 0.31), (0.7, 0.71), (0.38, 0.92))]
    for i, p in enumerate(P):
        a = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        rings.append((p, radii[i], a))
    rings += [(P[-1] + ax1 * radii[-1] * c, radii[-1] * s, ax1) for c, s in ((0.38, 0.92), (0.7, 0.71), (0.95, 0.31))]
    vs, fs = [], []
    ref = V(side) if side else V((0, 1, 0))
    for c, r, a in rings:
        u = (ref - a * ref.dot(a))
        u = u.normalized() if u.length > 1e-4 else a.orthogonal().normalized()
        w = a.cross(u)
        for k in range(n):
            t = 2 * math.pi * k / n
            vs.append(c + u * r * math.cos(t) * flatten + w * r * math.sin(t))
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            fs.append((a, b, b + n, a + n))
    fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    return vs, fs


def ell(c, r, axis=(0, 0, 1), side=(0, 1, 0), nu=24, nv=14):
    """Ellipsoid; r = (along x', along side, along axis)."""
    a = V(axis).normalized()
    u = V(side) - a * V(side).dot(a)
    u.normalize()
    w = u.cross(a)
    vs, fs = [V(c) - a * r[2]], []
    for i in range(1, nv):
        t = math.pi * i / nv
        for k in range(nu):
            p = 2 * math.pi * k / nu
            vs.append(V(c) + w * r[0] * math.sin(t) * math.cos(p) + u * r[1] * math.sin(t) * math.sin(p) - a * r[2] * math.cos(t))
    vs.append(V(c) + a * r[2])
    for k in range(nu):
        fs.append((0, 1 + (k + 1) % nu, 1 + k))
        for i in range(nv - 2):
            q = 1 + i * nu
            fs.append((q + k, q + (k + 1) % nu, q + nu + (k + 1) % nu, q + nu + k))
        q = 1 + (nv - 2) * nu
        fs.append((q + k, q + (k + 1) % nu, len(vs) - 1))
    return vs, fs


def loft(sections, n=48, power=2.3):
    """Stacked horizontal cross-sections: (z, half width, y front, y back)."""
    vs, fs = [], []
    for z, w, f, b in sections:
        cy, d = (f + b) / 2, (b - f) / 2
        for k in range(n):
            t = 2 * math.pi * k / n
            c, s = math.cos(t), math.sin(t)
            vs.append(V((w * math.copysign(abs(c) ** (2 / power), c), cy + d * math.copysign(abs(s) ** (2 / power), s), z)))
    for i in range(len(sections) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            fs.append((a, b, b + n, a + n))
    fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    return vs, fs


def smooth_sections(keys, steps=6):
    """Catmull-Rom between section keys."""
    out = []
    for i in range(len(keys) - 1):
        p0, p1, p2, p3 = keys[max(i - 1, 0)], keys[i], keys[i + 1], keys[min(i + 2, len(keys) - 1)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [keys[-1]]


def spike(base, direction, length, width, bend=(0, 0, 0), thick=0.6, side=None, n=16, rows=22):
    """Hair spike: pointed, slightly bulging, curved by `bend` (offset of the tip)."""
    b, d, e = V(base), V(direction).normalized(), V(bend)
    vs, fs = [], []
    ref = V(side) if side else V((0, 1, 0))
    for i in range(rows):
        t = i / rows
        c = b + d * length * t + e * t * t
        a = (d * length + e * 2 * t).normalized()
        u = ref - a * ref.dot(a)
        u = u.normalized() if u.length > 1e-3 else a.orthogonal().normalized()
        w = a.cross(u)
        r = width * (1 - t) ** 0.85 * (1 + 0.5 * t)
        for k in range(n):
            p = 2 * math.pi * k / n
            vs.append(c + w * r * math.cos(p) + u * r * thick * math.sin(p))
    vs.append(b + d * length + e)
    for i in range(rows - 1):
        for k in range(n):
            q = i * n
            fs.append((q + k, q + (k + 1) % n, q + n + (k + 1) % n, q + n + k))
    q = (rows - 1) * n
    fs += [(q + k, q + (k + 1) % n, len(vs) - 1) for k in range(n)]
    fs.append(tuple(reversed(range(n))))
    return vs, fs


def make(name, parts, mat, voxel=None, smooth=6, line=0.006):
    """Object from shapes; `voxel` melts them into one skin."""
    vs, fs = [], []
    for v, f in parts:
        k = len(vs)
        vs += v
        fs += [tuple(i + k for i in q) for q in f]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in vs], [], fs)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if voxel:
        r = ob.modifiers.new("R", "REMESH")
        r.mode, r.voxel_size = "VOXEL", voxel
        s = ob.modifiers.new("S", "SMOOTH")
        s.factor, s.iterations = 0.5, smooth
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.clear()
        ob.data = new
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    if line:
        ob["line"] = line
    return ob


# ---------------------------------------------------------------------------- Ink on the mesh itself
def put(ob, name, values):
    at = ob.data.attributes.get(name) or ob.data.attributes.new(name, "FLOAT", "POINT")
    at.data.foreach_set("value", np.asarray(values, dtype=np.float32))


def coords(ob):
    co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def path_distance(co, pts, widths):
    """Distance to a 3D brush line minus its half width (negative = inside the line)."""
    best = np.full(len(co), 9.0)
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i + 1])
        ab = b - a
        t = np.clip(((co - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
        d = np.linalg.norm(co - (a + t[:, None] * ab), axis=1) - (widths[i] + (widths[i + 1] - widths[i]) * t) / 2
        best = np.minimum(best, d)
    return best


def draw(ob, parts=None, quiet=(), line=0.0042, paths=(), wedges=(), region=None, streak=None, carve=0.0):
    """Writes ink, shade, region and streak onto the mesh. `parts`: the shapes it was melted from; ink runs along their seams
    (muscle lines), fading where two shapes meet smoothly. `quiet`: indices of filler shapes without lines.
    `carve`: width of the hard shadow on the lower side of every muscle seam."""
    co = coords(ob)
    ink_ = np.full(len(co), 9.0)
    shade = np.full(len(co), 9.0)
    if parts:
        trees = [BVHTree.FromPolygons(v, f) for i, (v, f) in enumerate(parts) if i not in quiet]
        for i, v in enumerate(ob.data.vertices):
            near = []
            for t in trees:
                hit = t.find_nearest(v.co, 0.03)
                if hit[0]:
                    near.append((hit[3], hit[1]))
            if len(near) > 1:
                near.sort(key=lambda q: q[0])
                k = min(1.0, max(0.0, (1 - near[0][1].dot(near[1][1]) - 0.3) / 0.6))
                ink_[i] = near[1][0] - near[0][0] - line * k if k > 0.42 else 9.0          # weaker lines would break into dots
                if carve and k > 0 and near[0][1].z < near[1][1].z:
                    shade[i] = near[1][0] - near[0][0] - carve * k
    for pts, w in paths:
        ink_ = np.minimum(ink_, path_distance(co, pts, w))
    for pts, w in wedges:
        shade = np.minimum(shade, path_distance(co, pts, w))
    put(ob, "ink", np.clip(ink_, -0.01, 0.05))
    put(ob, "shade", np.clip(shade, -0.05, 0.05))
    put(ob, "half", np.clip(shade - 0.005, -0.05, 0.05))       # materials set by hand: a narrow half tone around every shadow, no bright planes
    put(ob, "gleam", np.full(len(co), 0.05))
    put(ob, "region", np.full(len(co), 9.0) if region is None else region(co))
    put(ob, "streak", np.full(len(co), 9.0) if streak is None else streak)
    return ob


def shapes(ob, uv, **sets):
    """Shadow shapes set by hand: shade / half / gleam = lists of polygons in the plane `uv` (one point per vertex)."""
    flat3 = np.stack([uv[:, 0], np.full(len(uv), -1.0), uv[:, 1]], 1)
    for name, polys in sets.items():
        put(ob, name, np.clip(np.min([poly_region(q)(flat3) for q in polys], axis=0), -0.05, 0.05))


def poly_region(poly, y_max=0.03):
    """Region function: negative inside the polygon (x, z) seen from the front."""
    P = np.array(poly)

    def f(co):
        p = co[:, [0, 2]]
        d, inside = np.full(len(p), 9.0), np.zeros(len(p), bool)
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            ab = b - a
            t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
            d = np.minimum(d, np.linalg.norm(p - (a + t[:, None] * ab), axis=1))
            c = (a[1] > p[:, 1]) != (b[1] > p[:, 1])
            with np.errstate(divide="ignore", invalid="ignore"):
                inside ^= c & (p[:, 0] < (b[0] - a[0]) * (p[:, 1] - a[1]) / (b[1] - a[1]) + a[0])
        return np.where(co[:, 1] > y_max, 9.0, np.where(inside, -d, d))
    return f


def on_surface(parts, axis, spots):
    """Points on a limb: spots = [(degrees around the axis, height)], 0 = front, 90 = figure's left. axis(z) -> (x, y)."""
    vs, fs = [], []
    for v, f in parts:
        k = len(vs)
        vs += v
        fs += [tuple(i + k for i in q) for q in f]
    t = BVHTree.FromPolygons(vs, fs)
    out = []
    for ang, z in spots:
        a = math.radians(ang)
        d = V((math.sin(a), -math.cos(a), 0))
        c = V((*axis(z), z))
        hit = t.ray_cast(c + d * 0.6, -d)
        out.append(hit[0] if hit[0] else c + d * 0.1)
    return out


def blade(base, direction, length, width, bend=(0, 0, 0), thick=0.45, face=(0, 1, 0), streak=0.3, rows=20):
    """Large flat hair blade with sharp edges. Returns (verts, faces, streak values, thinness of the outline)."""
    b, d, e = V(base), V(direction).normalized(), V(bend)
    U = [-1, -0.62, -0.3, 0, 0.3, 0.62, 1, 0.62, 0.3, 0, -0.3, -0.62]
    n = len(U)
    vs, fs, st, th = [], [], [], []
    for i in range(rows):
        t = i / rows
        c = b + d * length * t + e * t * t
        a = (d * length + e * 2 * t).normalized()
        u = V(face) - a * V(face).dot(a)
        u = u.normalized() if u.length > 1e-3 else a.orthogonal().normalized()
        w = a.cross(u)
        r = width * (1 - t) ** 0.9 * (1 + 0.9 * t)
        for k, q in enumerate(U):
            h = (1 - abs(q)) * thick * (1 if k > 6 or k == 0 else -1)
            vs.append(c + w * r * q + u * r * h)
            s = math.sin(math.pi * min(1, max(0, (t - 0.12) / 0.6)))
            st.append((abs(q - streak) - 0.17 * s) if s > 0.02 else 0.5)
            th.append(min(1.0, (1 - t) * 3))
    vs.append(b + d * length + e)
    st.append(0.5)
    th.append(0.03)
    for i in range(rows - 1):
        for k in range(n):
            q = i * n
            fs.append((q + k, q + (k + 1) % n, q + n + (k + 1) % n, q + n + k))
    q = (rows - 1) * n
    fs += [(q + k, q + (k + 1) % n, len(vs) - 1) for k in range(n)]
    fs.append(tuple(reversed(range(n))))
    return vs, fs, st, th


# ---------------------------------------------------------------------------- Drawn-on surfaces (eyes, brows, lapels)
def stroke(points, widths):
    """Brush line as an outline polygon in the picture plane (x, z)."""
    P = [V((p[0], p[1])) for p in points]
    up, dn = [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = V((-t.y, t.x)) * widths[i] / 2
        up.append(p + nrm)
        dn.append(p - nrm)
    return [tuple(q) for q in up + dn[::-1]]


def bvh_of(*objs):
    vs, fs = [], []
    for o in objs:
        k = len(vs)
        vs += [o.matrix_world @ v.co for v in o.data.vertices]
        fs += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


def decal(name, poly, bvh, mat, layer=1, cell=0.006, back=False):
    """Polygon (x, z) painted onto the surface seen from the front (or the back). Higher layers lie on top."""
    bm = bmesh.new()
    vv = [bm.verts.new((x, 0, z)) for x, z in poly]
    ee = [bm.edges.new((vv[i], vv[(i + 1) % len(vv)])) for i in range(len(vv))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, edges=ee)
    for _ in range(7):
        long = [e for e in bm.edges if e.calc_length() > cell]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    d = V((0, -1 if back else 1, 0))
    last = 0.0
    for v in bm.verts:
        hit = bvh.ray_cast(V((v.co.x, 0, v.co.z)) - d * 2, d)
        if hit[0]:
            last = hit[0].y
            nrm = hit[1] if hit[1].dot(d) < 0 else -hit[1]
            v.co = hit[0] + nrm * 0.0012 * layer
        else:
            v.co.y = last - d.y * 0.0012 * layer
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mirror(poly):
    return [(-x, z) for x, z in poly][::-1]


# ---------------------------------------------------------------------------- Body: bones and poses
class Rig:
    """joints: name -> position. bones: name -> (from, to, parent)."""

    def __init__(self, name, joints, bones, k=1.0):
        self.k, self.fit = k, None
        self.j, self.bones = {n: V(v) * k for n, v in joints.items()}, bones
        arm = bpy.data.armatures.new(name)
        self.ob = bpy.data.objects.new(name, arm)
        bpy.context.scene.collection.objects.link(self.ob)
        bpy.context.view_layer.objects.active = self.ob
        bpy.ops.object.mode_set(mode="EDIT")
        for b, (p, q, par) in bones.items():
            e = arm.edit_bones.new(b)
            e.head, e.tail = self.j[p], self.j[q]
            if par:
                e.parent = arm.edit_bones[par]
        bpy.ops.object.mode_set(mode="OBJECT")

    def skin(self, ob, only=None, power=7):
        """Attaches an object: to one bone (rigid) or smoothly to several."""
        ob.data.transform(Matrix.Scale(self.k, 4), shape_keys=True)
        names = [only] if isinstance(only, str) else list(only or self.bones)
        groups = {b: ob.vertex_groups.new(name=b) for b in names}
        for v in ob.data.vertices:
            w = {}
            for b in names:
                p, q = self.j[self.bones[b][0]], self.j[self.bones[b][1]]
                c, t = geometry.intersect_point_line(v.co, p, q)
                c = p.lerp(q, min(1, max(0, t)))
                w[b] = 1 / max((v.co - c).length, 0.004) ** power
            tot = sum(w.values())
            w = {b: max(0.0, x / tot - 0.02) for b, x in w.items()}          # fades out to zero; a hard cut leaves tiny steps where the outline shows through as dots
            tot = sum(w.values())
            for b, x in w.items():
                if x > 0:
                    groups[b].add([v.index], x / tot, "REPLACE")
        m = ob.modifiers.new("Rig", "ARMATURE")
        m.object = self.ob
        m.use_deform_preserve_volume = True
        ob.parent = self.ob
        if "line" in ob:
            if "Ink" not in ob.vertex_groups:
                swell(ob)
            outline(ob, ob["line"])
        if self.fit:                            # drawn after reshape(), e.g. further expressions
            self._move(ob)
        return ob

    def _move(self, ob):
        keys = ob.data.shape_keys
        for points in [ob.data.vertices, *([b.data for b in keys.key_blocks] if keys else [])]:
            for v in points:
                v.co = self.fit(v.co)
        ob.data.update()

    def reshape(self, fit):
        """Changes the proportions of the finished figure: fit(point at scale 1) -> new point. Moves meshes and bones, the skin weights stay."""
        k = self.k
        self.fit = lambda p: V(fit(V(p) / k)) * k
        for ob in self.ob.children:
            if ob.type == "MESH":
                self._move(ob)
        self.j = {n: self.fit(p) for n, p in self.j.items()}
        bpy.context.view_layer.objects.active = self.ob
        bpy.ops.object.mode_set(mode="EDIT")
        for b, (p, q, _par) in self.bones.items():
            e = self.ob.data.edit_bones[b]
            e.head, e.tail = self.j[p], self.j[q]
        bpy.ops.object.mode_set(mode="OBJECT")

    def solve(self, dirs, twist=None):
        """Rotation of every bone (figure space)."""
        twist = twist or {}
        rot = {}
        for b, (p, q, par) in self.bones.items():
            base = rot[par] if par else Matrix.Identity(3)
            rest = (self.j[q] - self.j[p]).normalized()
            r = base
            if b in dirs:
                now = base @ rest
                r = now.rotation_difference(V(dirs[b]).normalized()).to_matrix() @ base
            if b in twist:
                r = Matrix.Rotation(math.radians(twist[b]), 3, r @ rest) @ r
            rot[b] = r
        return rot

    def full(self, pose):
        """The same pose with a direction for every bone (needed to blend two poses)."""
        rot = self.solve(pose["dirs"], pose.get("twist"))
        return dict(dirs={b: tuple(rot[b] @ (self.j[q] - self.j[p]).normalized()) for b, (p, q, _par) in self.bones.items()}, twist=dict(pose.get("twist") or {}))

    def locate(self, pose, bone, t=1.0, root=(0, 0, 0), turn=0.0):
        """World position on a bone (0 = start, 1 = end) in this pose, without touching the scene."""
        rot, head = self.solve(pose["dirs"], pose.get("twist")), {}
        for b, (p, _q, par) in self.bones.items():
            head[b] = head[par] + rot[par] @ (self.j[p] - self.j[self.bones[par][0]]) if par else self.j[p].copy()
        p, q, _par = self.bones[bone]
        return V(root) + Matrix.Rotation(math.radians(turn), 3, "Z") @ (head[bone] + rot[bone] @ (self.j[q] - self.j[p]) * t)

    def carry(self, pose, bone, points, root=(0, 0, 0), turn=0.0):
        """Where points that hang rigidly on a bone (given in rest position) end up in this pose."""
        a, b = self.locate(pose, bone, 0, root, turn), self.solve(pose["dirs"], pose.get("twist"))[bone]
        m = Matrix.Rotation(math.radians(turn), 3, "Z") @ b
        return [a + m @ (V(p) - self.j[self.bones[bone][0]]) for p in points]

    def pose(self, dirs, root=(0, 0, 0), turn=0.0, twist=None, frame=None, stepped=True):
        """dirs: bone -> direction it points to (figure space); missing bones follow their parent.
        twist: bone -> degrees around its own axis. With `frame` the pose is keyed (stepped)."""
        rot = self.solve(dirs, twist)
        for b, (p, q, par) in self.bones.items():
            pb = self.ob.pose.bones[b]
            rest = pb.bone.matrix_local.to_3x3()
            parent_rot = rot[par] if par else Matrix.Identity(3)
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = (rest.inverted() @ parent_rot.inverted() @ rot[b] @ rest).to_quaternion()
            if frame:
                pb.keyframe_insert("rotation_quaternion", frame=frame)
        self.ob.location = root
        self.ob.rotation_euler = (0, 0, math.radians(turn))
        if frame:
            self.ob.keyframe_insert("location", frame=frame)
            self.ob.keyframe_insert("rotation_euler", frame=frame)
            if not stepped:                     # the caller steps all keys at the end (much faster)
                return
            for fc in h.iter_fcurves(self.ob):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
