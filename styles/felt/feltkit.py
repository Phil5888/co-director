"""Needle-felt style kit (runs in Blender): soft merged shapes, real wool fibres, felt spines, felt material.

Every part is a mesh with a colour attribute "col" plus an optional hair-curves object with real fibres, parented to the mesh.
Colours come from a function color(points, normals) -> (n, 3) array, so mesh and fibres always match.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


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
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = roughness
    return m


# ---------------------------------------------------------------------------- Meshes
def flat(rgb):
    return lambda p, n: np.tile(np.array(rgb, float), (len(p), 1))


def mix(a, b, t):
    t = np.clip(t, 0, 1)[:, None]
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
