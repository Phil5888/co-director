"""Needle-felt style kit (runs in Blender): soft merged shapes, real wool fibres, felt spines, felt material.

Every part is a mesh with a colour attribute "col" plus an optional hair-curves object with real fibres, parented to the mesh.
Colours are written "#rrggbb" as they look on screen. On a part they come from a function color(points, normals) -> (n, 3) array
(flat() for one colour, mix() for patches), so mesh and fibres always match.
The kit's characters share the format of all styles (scripts/figure.py): figure() below, stage() and tree() for the set.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from scripts import scene_helpers as h
from scripts.figure import Figure


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, pos, parent=None):
    """Joint: everything parented to it turns around `pos` (local to the parent)."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.05
    e.location = pos
    return link(e, parent)


# ---------------------------------------------------------------------------- Materials
def felt_material(name="Felt", bump=0.5, scale=60.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.1
    b.inputs["Sheen Weight"].default_value = 0.25
    b.inputs["Sheen Roughness"].default_value = 0.6
    if bump:
        co = nt.nodes.new("ShaderNodeTexCoord")
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = scale
        no.inputs["Detail"].default_value = 6.0
        bu = nt.nodes.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value = bump
        bu.inputs["Distance"].default_value = 0.01
        nt.links.new(co.outputs["Object"], no.inputs["Vector"])
        nt.links.new(no.outputs["Fac"], bu.inputs["Height"])
        nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    return m


def button_material(name, color, roughness=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*h.linear(color), 1)
    b.inputs["Roughness"].default_value = roughness
    return m


# ---------------------------------------------------------------------------- Meshes
def flat(rgb):
    rgb = np.array(h.linear(rgb), float)
    return lambda p, n: np.tile(rgb, (len(p), 1))


def mix(a, b, t):
    t = np.clip(t, 0, 1)[:, None]
    a, b = (h.linear(c) if isinstance(c, str) else c for c in (a, b))
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def mesh_arrays(me):
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    n = np.empty(len(me.vertices) * 3)
    me.vertex_normals.foreach_get("vector", n)
    return v.reshape(-1, 3), n.reshape(-1, 3)


def paint(me, color):
    v, n = mesh_arrays(me)
    c = np.ones((len(v), 4))
    c[:, :3] = color(v, n)
    att = me.attributes.get("col") or me.attributes.new("col", "FLOAT_COLOR", "POINT")
    att.data.foreach_set("color", c.ravel())


def mesh_object(name, verts, faces, color, parent=None, material=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    me.shade_smooth()
    paint(me, color)
    me.materials.append(material or felt_material())
    return link(bpy.data.objects.new(name, me), parent)


def ellipsoid(center, radii, rot=None, seg=32, rings=18):
    v, f = [], []
    r = rot or Matrix.Identity(3)
    for i in range(rings + 1):
        th = math.pi * i / rings
        for j in range(seg):
            ph = 2 * math.pi * j / seg
            p = Vector((radii[0] * math.sin(th) * math.cos(ph), radii[1] * math.sin(th) * math.sin(ph), radii[2] * math.cos(th)))
            v.append(tuple(r @ p + Vector(center)))
    for i in range(rings):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            f.append((a, a + seg, b + seg, b))
    return v, f


def merged(name, shapes, color, parent=None, voxel=0.011, smooth=10):
    """Several (verts, faces) shapes melted into one soft felt body."""
    verts, faces = [], []
    for v, f in shapes:
        o = len(verts)
        verts += v
        faces += [tuple(i + o for i in q) for q in f]
    me = bpy.data.meshes.new(name + "_raw")
    me.from_pydata(verts, [], faces)
    tmp = link(bpy.data.objects.new(name + "_raw", me))
    r = tmp.modifiers.new("Remesh", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    s = tmp.modifiers.new("Smooth", "SMOOTH")
    s.factor, s.iterations = 0.5, smooth
    out = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    out.name = name
    out.shade_smooth()
    out.materials.clear()
    out.materials.append(felt_material())
    paint(out, color)
    return link(bpy.data.objects.new(name, out), parent)


def tube(points, radii, seg=16):
    """Round limb along points with a radius per point, closed ends."""
    pts = [Vector(p) for p in points]
    v, f = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        x = d.cross(Vector((0.13, 1, 0.07))).normalized()
        y = d.cross(x)
        for j in range(seg):
            a = 2 * math.pi * j / seg
            v.append(tuple(p + (x * math.cos(a) + y * math.sin(a)) * radii[i]))
    for i in range(len(pts) - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            f.append((a, b, b + seg, a + seg))
    f += [tuple(range(seg))[::-1], tuple(range(len(v) - seg, len(v)))]
    return v, f


def bvh(obj):
    me = obj.data
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def front_point(tree, x, z):
    """Point and normal on the front (-y) of a part."""
    p, n, _i, _d = tree.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))
    if p is None:
        raise ValueError(f"nothing in front at x={x}, z={z}")
    return p, (n if n.y < 0 else -n)


# ---------------------------------------------------------------------------- Fibres
def sample(me, count, rng):
    """Random points, evenly spread over the surface."""
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    t = t.reshape(-1, 3)
    v, vn = mesh_arrays(me)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = rng.choice(len(t), count, p=area / area.sum())
    r1, r2 = np.sqrt(rng.random(count)), rng.random(count)
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)[:, :, None]
    p = (v[t[k]] * w).sum(1)
    n = (vn[t[k]] * w).sum(1)
    return p, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def fibres(obj, count, color, length=0.035, lift=0.35, radius=0.0007, stray=0.06, seed=1, keep=None, shade=0.22):
    """Wool on a part: short curled fibres close to the surface plus a few stray ones that stand off."""
    rng = np.random.default_rng(seed)
    p, n = sample(obj.data, count, rng)
    if keep is not None:
        k = keep(p, n)
        p, n = p[k], n[k]
    m = len(p)
    t = np.cross(n, rng.normal(size=(m, 3)))
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    s = np.cross(n, t)
    far = rng.random(m) < stray
    ln = length * rng.uniform(0.5, 1.2, m) * np.where(far, 1.5, 1.0)
    up = lift * rng.uniform(0.3, 1.2, m) * np.where(far, 2.2, 1.0)
    curl = rng.uniform(-0.6, 0.6, m)
    u = np.linspace(0, 1, 5)
    pos = np.empty((m, 5, 3))
    for i, q in enumerate(u):
        pos[:, i] = (p - n * 0.002 + t * (ln * q)[:, None] + n * (ln * up * math.sin(q * 2.2))[:, None]
                     + s * (ln * curl * q * q)[:, None])
    cu = bpy.data.hair_curves.new(obj.name + "_wool")
    cu.add_curves([5] * m)
    cu.attributes["position"].data.foreach_set("vector", pos.astype(np.float32).ravel())
    rad = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.tile(radius * np.array([1, 1, 0.9, 0.7, 0.35]), m).astype(np.float32))
    c = np.ones((m, 4))
    c[:, :3] = np.clip(color(p, n) * rng.uniform(1 - shade, 1 + shade, m)[:, None], 0, 1)
    cu.attributes.new("col", "FLOAT_COLOR", "CURVE").data.foreach_set("color", c.astype(np.float32).ravel())
    cu.materials.append(felt_material("FeltFibre", bump=0))
    return link(bpy.data.objects.new(obj.name + "_wool", cu), obj)


# ---------------------------------------------------------------------------- Spines
def spread_points(me, spacing, keep, rng, tries=9000):
    """Points with a minimum distance (evenly set spines instead of clumps)."""
    p, n = sample(me, tries, rng)
    k = keep(p, n)
    p, n = p[k], n[k]
    got = np.empty((0, 3))
    idx = []
    for i, q in enumerate(p):
        if not len(got) or np.min(np.sum((got - q) ** 2, 1)) > spacing ** 2:
            got = np.vstack([got, q])
            idx.append(i)
    return p[idx], n[idx]


def spines(name, body, keep, spacing, length, radius, root, tip, parent=None, lean=(0, 0.1, 0.12), tip_from=0.6, seed=3, wool=30, fan=0.8):
    """Felt spines: soft spindles, dark at the root, light at the tip, each with its own fibres.
    `fan` spreads them outwards seen from the front, so that they frame the face."""
    rng = np.random.default_rng(seed)
    root, tip = h.linear(root), h.linear(tip)
    p, n = spread_points(body.data, spacing, keep, rng)
    mid_z = float(mesh_arrays(body.data)[0][:, 2].mean())
    seg = 8
    prof = [(0, 0.8), (0.25, 1.0), (0.5, 0.9), (0.72, 0.68), (0.88, 0.42), (0.97, 0.2), (1, 0.03)]
    verts, faces, cols = [], [], []
    for q, m in zip(p, n):
        d = Vector(m) + Vector(lean) + Vector((q[0], 0, q[2] - mid_z)).normalized() * fan
        d.y = max(d.y, 0.0)                                  # never towards the face
        d += Vector(rng.normal(0, 0.09, 3))
        d.normalize()
        x = d.orthogonal().normalized()
        y = d.cross(x)
        ln, r = length * rng.uniform(0.82, 1.15), radius * rng.uniform(0.85, 1.15)
        tone = rng.uniform(0.8, 1.2)
        o = len(verts)
        for u, w in prof:
            c = Vector(q) + d * (ln * u - 0.012)
            for j in range(seg):
                a = 2 * math.pi * j / seg
                verts.append(c + (x * math.cos(a) + y * math.sin(a)) * (r * w))
                k = min(max((u - tip_from) / 0.25, 0), 1)
                cols.append([(root[i] * (1 - k) + tip[i] * k) * tone for i in range(3)])
        for i in range(len(prof) - 1):
            for j in range(seg):
                a, b = o + i * seg + j, o + i * seg + (j + 1) % seg
                faces.append((a, b, b + seg, a + seg))
    cols = np.array(cols)
    obj = mesh_object(name, verts, faces, lambda _p, _n: cols, parent)
    if wool:
        from mathutils.kdtree import KDTree
        kd = KDTree(len(verts))
        for i, v in enumerate(verts):
            kd.insert(v, i)
        kd.balance()
        fibres(obj, len(p) * wool, lambda a, _n: cols[[kd.find(Vector(v))[1] for v in a]],
               length=0.018, lift=0.45, radius=0.0004, stray=0.08, seed=seed)
    print(f"{name}: {len(p)} spines")
    return obj


# ---------------------------------------------------------------------------- Things made of felt
def soft_box(name, center, size, color, bevel=0.012, parent=None, material=None):
    """Block with rounded edges; vertices in world coordinates so that the felt grain has the same size everywhere."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector(center) + Vector(v.co[i] * size[i] for i in range(3))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=3, profile=0.5, affect="EDGES")
    verts = [v.co.copy() for v in bm.verts]
    bm.verts.index_update()
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    o = mesh_object(name, verts, faces, flat(color), parent, material)
    for p in o.data.polygons:
        p.use_smooth = p.area < 0.6 * min(size) ** 2 or len(p.vertices) != 4
    return o


def lathe(name, center, profile, color, seg=48, parent=None, wave=None, material=None):
    """Round thing from a profile [(radius, height), …] bottom to top; color = rgb or function; wave(angle, i) -> (dr, dz)."""
    verts, faces = [], []
    c = Vector(center)
    for i, (r, z) in enumerate(profile):
        for j in range(seg):
            a = 2 * math.pi * j / seg
            dr, dz = wave(a, i) if wave else (0, 0)
            verts.append(c + Vector(((r + dr) * math.cos(a), (r + dr) * math.sin(a), z + dz)))
    n = len(profile)
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    faces += [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))]
    return mesh_object(name, verts, faces, color if callable(color) else flat(color), parent, material)


def joined(shapes):
    verts, faces = [], []
    for v, f in shapes:
        o = len(verts)
        verts += v
        faces += [tuple(i + o for i in q) for q in f]
    return verts, faces


# ---------------------------------------------------------------------------- Character
def _line(tree, points, radius, color, parent, name, off):
    """A thread laid onto the surface along (x, z) points, thinner towards the ends."""
    pts = []
    for x, z in points:
        p, n = front_point(tree, x, z)
        pts.append(p + n * off)
    last = len(pts) - 1
    radii = [radius * (0.45 + 0.55 * math.sin(math.pi * (0.12 + 0.76 * i / last))) for i in range(last + 1)]
    v, f = tube(pts, radii, seg=8)
    return mesh_object(name, v, f, flat(color), parent)


def _patch(tree, width, top, bottom, color, parent, name, off, mid_x=0.0):
    """A flat piece of felt on the surface between the curves top(u) and bottom(u), u = -1 … 1 across its width."""
    nx, nz = 20, 6
    verts, faces = [], []
    for i in range(nx + 1):
        u = 2 * i / nx - 1
        for j in range(nz + 1):
            p, n = front_point(tree, mid_x + u * width, bottom(u) + (top(u) - bottom(u)) * j / nz)
            verts.append(p + n * off)
    for i in range(nx):
        for j in range(nz):
            a = i * (nz + 1) + j
            faces.append((a, a + nz + 1, a + nz + 2, a + 1))
    return mesh_object(name, verts, faces, flat(color), parent)


def _bent(x0, width, z, bend, slant=0.0, n=9):
    """(x, z) points of a curved line: bend > 0 lifts the ends (smile), < 0 lowers them; slant raises the right end."""
    return [(x0 + width * u, z + bend * u * u + slant * u) for u in (2 * i / (n - 1) - 1 for i in range(n))]


def _faces(skull, head, hz, ink, mouth_color, tongue):
    """Eyes, brows and mouth for the four expressions; returns (expression → objects, places that stay free of fibres)."""
    tree = bvh(skull)
    black = button_material("ButtonEye", "#141210")
    ex, ez, mz = 0.082, hz + 0.028, hz - 0.092
    clear = []

    def eyes(size, name):
        out = []
        for sx in (-1, 1):
            p, n = front_point(tree, sx * ex, ez)
            v, f = ellipsoid((0, 0, 0), (size,) * 3)
            eye = mesh_object(name, v, f, flat("#000000"), head, black)
            eye.location = p + n * size * 0.55
            clear.append((p, size * 1.45))
            out.append(eye)
        return out

    def brows(name, lift, tilt):
        """tilt > 0: the inner ends are raised (worried)."""
        return [_line(tree, _bent(sx * ex, 0.034, ez + lift, -0.008, -sx * tilt), 0.0085, ink, head, name, 0.013) for sx in (-1, 1)]

    open_eyes, wide_eyes = eyes(0.027, "Eye"), eyes(0.033, "EyeWide")
    faces = {
        "neutral": open_eyes + brows("BrowCalm", 0.064, 0.0)
        + [_line(tree, _bent(0, 0.040, mz, 0.014), 0.0075, ink, head, "MouthCalm", 0.011)],
        "happy": [_line(tree, _bent(sx * ex, 0.033, ez + 0.008, -0.026), 0.0090, ink, head, "EyeHappy", 0.013) for sx in (-1, 1)]
        + brows("BrowHappy", 0.078, 0.0)
        + [_patch(tree, 0.058, lambda u: mz + 0.012 + 0.020 * u * u, lambda u: mz - 0.034 * (1 - u * u) + 0.020 * u * u + 0.012 * u * u,
                  mouth_color, head, "MouthHappy", 0.008),
           _patch(tree, 0.030, lambda u: mz - 0.012 - 0.006 * u * u, lambda u: mz - 0.033 + 0.018 * u * u, tongue, head, "Tongue", 0.011)],
        "sad": open_eyes + brows("BrowSad", 0.060, 0.024)
        + [_line(tree, _bent(0, 0.040, mz + 0.004, -0.022), 0.0080, ink, head, "MouthSad", 0.011)],
        "surprised": wide_eyes + brows("BrowUp", 0.092, 0.006)
        + [_patch(tree, 0.028, lambda u: mz - 0.004 + 0.030 * math.sqrt(max(0.0, 1 - u * u)),
                  lambda u: mz - 0.004 - 0.030 * math.sqrt(max(0.0, 1 - u * u)), mouth_color, head, "MouthOpen", 0.009)],
    }
    clear += [(front_point(tree, x, mz + dz)[0], 0.032) for x, dz in ((0, 0), (-0.034, 0.008), (0.034, 0.008), (0, -0.024))]
    clear += [(front_point(tree, sx * ex + dx, ez + 0.068)[0], 0.022) for sx in (-1, 1) for dx in (-0.024, 0, 0.024)]
    return faces, clear


def figure(name, pos=(0, 0, 0), fur="#bc8e5b", light="#e8d2a8", blush="#d96a55", dark="#4a2c22", scarf="#b8402f",
           ears="round", wool=1.0):
    """A felt animal about 1 m tall that faces the camera. `ears`: round, long or none; scarf=None leaves it off;
    `wool` scales the number of fibres (0.3 while trying things out). Returns a Figure (scripts/figure.py)."""
    n_of = lambda x: max(1, int(x * wool))                                   # noqa: E731
    root = empty(name, pos)
    body_joint = empty(name + "Body", (0, 0, 0.26), root)
    head = empty(name + "Head", (0, 0, 0.35), body_joint)                    # neck, 0.61 above the ground
    hz, hr = 0.17, (0.215, 0.185, 0.185)                                     # head centre above the neck, head radii
    muzzle_at, muzzle_r = (0, -0.135, hz - 0.082), (0.108, 0.085, 0.072)

    def head_color(p, n):
        d = np.linalg.norm((p - np.array(muzzle_at)) / np.array(muzzle_r), axis=1)
        c = mix(fur, light, (1.45 - d) * 2.2)
        for sx in (-1, 1):
            dist = np.linalg.norm(p - np.array((sx * 0.14, -0.14, hz - 0.045)), axis=1)
            c = mix(c, blush, (1 - dist / 0.075) * 0.75)
        return c

    skull = merged("Skull", [ellipsoid((0, 0, hz), hr), ellipsoid(muzzle_at, muzzle_r),
                             ellipsoid((-0.09, -0.07, hz - 0.06), (0.11, 0.10, 0.09)),
                             ellipsoid((0.09, -0.07, hz - 0.06), (0.11, 0.10, 0.09))], head_color, head)
    faces, clear = _faces(skull, head, hz, dark, "#571b16", "#d9605c")
    nose_at, _ = front_point(bvh(skull), 0, hz - 0.040)
    nose = merged("Nose", [ellipsoid(nose_at + Vector((0, -0.008, 0)), (0.030, 0.022, 0.021))], flat(dark), head, voxel=0.005, smooth=3)
    fibres(nose, n_of(900), flat(dark), length=0.010, radius=0.0004, seed=2)
    clear.append((nose_at, 0.034))

    def face_free(p, _n):
        ok = np.ones(len(p), bool)
        for c, r in clear:
            ok &= np.linalg.norm(p - np.array(c), axis=1) > r
        return ok

    on_muzzle = lambda p: np.linalg.norm((p - np.array(muzzle_at)) / np.array(muzzle_r), axis=1) < 1.3    # noqa: E731
    fibres(skull, n_of(42000), head_color, length=0.020, radius=0.00045, stray=0.04, keep=lambda p, n: face_free(p, n) & ~on_muzzle(p), seed=3)
    fibres(skull, n_of(9000), head_color, length=0.009, radius=0.0004, stray=0.01, keep=lambda p, n: face_free(p, n) & on_muzzle(p), seed=4)

    if ears != "none":
        for sx in (-1, 1):
            c = Vector((sx * 0.150, -0.02, hz + (0.175 if ears == "round" else 0.27)))
            rr = (0.072, 0.034, 0.072) if ears == "round" else (0.052, 0.032, 0.135)
            rot = Matrix.Rotation(sx * 0.35, 3, "Y")

            def ear_color(p, n, c=c, rr=rr):
                d = np.linalg.norm(((p - np.array(c)) / np.array(rr))[:, [0, 2]], axis=1)
                return mix(fur, mix(fur, blush, np.full(len(p), 0.6)), (0.78 - d) * 3 * (n[:, 1] < 0))

            ear = merged("Ear", [ellipsoid(c, rr, rot)], ear_color, head, voxel=0.007, smooth=4)
            fibres(ear, n_of(4000), ear_color, length=0.014, radius=0.0004, seed=5)

    belly_color = lambda p, n: mix(fur, light, (-n[:, 1] - 0.55) * 3 * np.clip(1.4 - np.abs(p[:, 0]) / 0.11, 0, 1))    # noqa: E731
    body = merged("Body", [ellipsoid((0, 0, 0.155), (0.175, 0.145, 0.195)), ellipsoid((0, 0, 0.30), (0.125, 0.11, 0.09))],
                  belly_color, body_joint)
    fibres(body, n_of(20000), belly_color, length=0.019, radius=0.00045, seed=6)
    if scarf:
        def ring(z, rx, ry, n=28):
            return [(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n), z) for i in range(n + 1)]

        band = merged("Scarf", [tube(ring(0.335, 0.118, 0.110), [0.036] * 29),
                                tube([(0.055, -0.135, 0.33), (0.075, -0.158, 0.25), (0.085, -0.165, 0.17)], [0.034, 0.038, 0.042])],
                      flat(scarf), body_joint, voxel=0.007, smooth=4)
        fibres(band, n_of(7000), flat(scarf), length=0.013, radius=0.0004, seed=7)

    joints = {"body": body_joint, "head": head}
    for sx, side in ((-1, "l"), (1, "r")):
        arm = empty(f"{name}Arm_{side}", (sx * 0.140, -0.01, 0.275), body_joint)
        upper = merged("Arm", [tube([(0, 0, 0), (sx * 0.055, -0.012, -0.075), (sx * 0.082, -0.028, -0.165)], [0.052, 0.050, 0.044]),
                               ellipsoid((sx * 0.086, -0.032, -0.185), (0.050, 0.050, 0.050))], flat(fur), arm, voxel=0.009)
        fibres(upper, n_of(8000), flat(fur), length=0.018, radius=0.00042, stray=0.04, seed=8)
        leg = empty(f"{name}Leg_{side}", (sx * 0.085, 0.0, 0.26), root)
        limb = merged("Leg", [tube([(0, 0, 0), (0, 0, -0.195)], [0.066, 0.052]),
                              ellipsoid((0, -0.040, -0.215), (0.072, 0.108, 0.045))], flat(fur), leg, voxel=0.009)
        fibres(limb, n_of(8000), flat(fur), length=0.018, radius=0.00042, stray=0.04, seed=9)
        joints["arm_" + side], joints["leg_" + side] = arm, leg
    return Figure(root, joints, faces, leg=0.26)


# ---------------------------------------------------------------------------- Set
MOODS = {   # ground, backdrop, sky colour and strength, sun colour and strength, sun from
    "day": ("#7f9e58", "#bcdde0", "#fff2e2", 0.9, "#ffe0c0", 6.5, (-0.55, -0.7, 0.75)),
    "evening": ("#5f6f45", "#d59a78", "#f2b58c", 0.45, "#ffb070", 4.0, (-0.8, -0.45, 0.35)),
    "night": ("#2f3f3c", "#2c3a5a", "#5a6c9c", 0.35, "#a8bcff", 1.6, (0.45, -0.6, 0.7)),
}


def stage(mood="day"):
    """Felt ground that curves up into the backdrop, with the light that suits felt: a low warm sun with a wide soft edge."""
    ground, back, sky, sky_strength, sun, sun_strength, source = MOODS[mood]
    ground_c, back_c = np.array(h.linear(ground)), np.array(h.linear(back))
    profile = [(-8, -0.01)] + [(1.3 + 1.1 * math.sin(a), 1.09 - 1.1 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)] + [(2.4, 6)]
    verts = [(x, y, z) for x in (-12, -4, 0, 4, 12) for y, z in profile]
    m = len(profile)
    faces = [(k * m + i, (k + 1) * m + i, (k + 1) * m + i + 1, k * m + i + 1) for k in range(4) for i in range(m - 1)]
    color = lambda p, n: mix(ground_c, back_c, (p[:, 2] - 0.05) * 1.6)        # noqa: E731
    mesh_object("Stage", verts, faces, color, material=felt_material("Backdrop", bump=0.15, scale=25))
    h.sky(color=sky, strength=sky_strength)
    h.sun(source=source, strength=sun_strength, color=sun, softness=14)


def tree(pos, size=1.0, leaves="#3f6b46", trunk="#7a4e33", wool=1.0):
    """A round felt tree."""
    x, y, z = pos
    lathe("Trunk", (x, y, z), [(0.085 * size, 0), (0.06 * size, 0.2 * size), (0.055 * size, 0.55 * size)], trunk)
    blobs = [((0, 0, 0.78), 0.27), ((-0.19, 0.02, 0.66), 0.18), ((0.2, -0.01, 0.68), 0.19), ((0.03, 0.0, 1.02), 0.19)]
    crown = merged("Crown", [ellipsoid((x + dx * size, y + dy * size, z + dz * size), (r * size,) * 3) for (dx, dy, dz), r in blobs],
                   flat(leaves), voxel=0.014 * size)
    fibres(crown, max(1, int(16000 * wool)), flat(leaves), length=0.028 * size, radius=0.0007, seed=10)
