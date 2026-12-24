"""Fur-animal style kit (runs in Blender): smooth body, bones, fur, eyes, ears, whiskers.

How it works: the body is made of softly merged spheres, ellipsoids and cones (distance field -> mesh with OpenVDB, which ships with
Blender). Every basic shape belongs to one bone; the skin weights follow from that. The fur is made of polylines with the same weights, which
a Geometry Nodes modifier turns into hair curves after deformation. So the fur stays on the body in every movement, without flicker.
Animal coordinates in metres: x = forward, y = to the animal's left, z = up.
"""
import hashlib
import inspect
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree


# ---------------------------------------------------------------- Basic shapes
class Cone:
    """Rounded cone from a (radius ra) to b (radius rb)."""

    def __init__(self, bone, a, b, grain, rb, k=0.015):
        self.bone, self.k = bone, k
        self.a, self.b = np.array(a, "f4"), np.array(b, "f4")
        self.grain, self.rb = grain, rb

    def distance(self, p):
        ab = self.b - self.a
        t = np.clip(((p - self.a) @ ab) / float(ab @ ab), 0, 1)
        return np.linalg.norm(p - self.a - t[..., None] * ab, axis=-1) - (self.grain + (self.rb - self.grain) * t)


class Ellipsoid:
    """Ellipsoid with semi-axes r."""

    def __init__(self, bone, center, r, k=0.015):
        self.bone, self.k = bone, k
        self.m = np.array(center, "f4")
        self.r = np.array(r if hasattr(r, "__len__") else (r, r, r), "f4")

    def distance(self, p):
        q = (p - self.m) / self.r
        k0 = np.linalg.norm(q, axis=-1)
        k1 = np.linalg.norm(q / self.r, axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def _field(shapes, cuts, p):
    d = None
    for f in shapes:
        e = f.distance(p)
        if d is None:
            d = e
        else:
            h = np.maximum(f.k - np.abs(d - e), 0) / f.k
            d = np.minimum(d, e) - h * h * f.k * 0.25
    for f in cuts:
        e = -f.distance(p)
        h = np.maximum(f.k - np.abs(d - e), 0) / f.k
        d = np.maximum(d, e) + h * h * f.k * 0.25
    return d


def front_edge(shapes, y, z, x_start):
    """x of the surface at (y, z), seen from the front (cuts ignored)."""
    x = np.arange(x_start, x_start - 0.15, -0.0001)
    d = _field(shapes, [], np.stack([x, np.full_like(x, y), np.full_like(x, z)], 1).astype("f4"))
    return float(x[np.argmax(d < 0)])


def body_mesh(shapes, cuts, step):
    """Mesh of the merged shapes: (points, quads)."""
    import openvdb
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for f in shapes:
        if isinstance(f, Ellipsoid):
            lo, hi = np.minimum(lo, f.m - f.r), np.maximum(hi, f.m + f.r)
        else:
            r = max(f.grain, f.rb)
            lo = np.minimum(lo, np.minimum(f.a, f.b) - r)
            hi = np.maximum(hi, np.maximum(f.a, f.b) + r)
    lo, hi = lo - 5 * step, hi + 5 * step
    n = np.ceil((hi - lo) / step).astype(int)
    axes = [(lo[i] + step * np.arange(n[i])).astype("f4") for i in range(3)]
    field = np.empty(n, "f4")
    for i in range(0, n[0], 16):                               # in slices, saves memory
        g = np.stack(np.meshgrid(axes[0][i:i + 16], axes[1], axes[2], indexing="ij"), -1)
        field[i:i + 16] = _field(shapes, cuts, g)
    grid = openvdb.FloatGrid(10.0)
    grid.copyFromArray(field / step)
    pts, quads = grid.convertToQuads(0.0)
    pts = np.asarray(pts, "f4") * step + lo.astype("f4")
    quads = np.asarray(quads, "i4")
    a, b, c = pts[quads[:, 0]], pts[quads[:, 1]], pts[quads[:, 2]]
    m = (a + c) / 2
    nq = np.cross(b - a, c - b)
    nq /= np.maximum(np.linalg.norm(nq, axis=1, keepdims=True), 1e-12)
    outer = _field(shapes, cuts, m + nq * step * 0.5) - _field(shapes, cuts, m - nq * step * 0.5)
    if np.median(outer) < 0:
        quads = quads[:, ::-1]
    return pts, quads


_SOURCE = "".join(inspect.getsource(x) for x in (Cone, Ellipsoid, _field, body_mesh))      # computation changed -> compute again


def weighted_mesh(shapes, cuts, step, softness):
    """Like body_mesh + weights, but cached under cache/furkit/; a changed shape is computed again."""
    text = repr([step, softness] + [(type(f).__name__, sorted((k, np.round(np.asarray(v, "f8"), 7).tolist() if k != "bone" else v)
                                                              for k, v in vars(f).items())) for f in shapes + ["|"] + cuts if f != "|"]
                + [len(cuts), _SOURCE])
    path = os.path.join(os.getcwd(), "cache", "furkit", hashlib.sha1(text.encode()).hexdigest() + ".npz")
    if os.path.exists(path):
        d = np.load(path)
        return d["pts"], d["quads"], [str(n) for n in d["names"]], d["w"]
    pts, quads = body_mesh(shapes, cuts, step)
    names, w = weights(shapes, pts, softness)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.npz"
    np.savez(tmp, pts=pts, quads=quads, names=np.array(names), w=w)
    os.replace(tmp, path)
    return pts, quads, names, w


def weights(shapes, p, softness):
    """Weight per bone and point: (names, matrix)."""
    names = sorted({f.bone for f in shapes})
    d = np.stack([np.min([f.distance(p) for f in shapes if f.bone == n], axis=0) for n in names], 1)
    w = np.exp(-(d - d.min(1, keepdims=True)) / softness)
    w[w < 0.04] = 0
    return names, w / w.sum(1, keepdims=True)


# ---------------------------------------------------------------- Material
def make_material(name, color=(0.5, 0.5, 0.5), roughness=0.5, attribute=None, **values):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = roughness
    for k, v in values.items():
        b.inputs[k.replace("_", " ")].default_value = v
    if attribute:
        a = m.node_tree.nodes.new("ShaderNodeAttribute")
        a.attribute_name = attribute
        m.node_tree.links.new(a.outputs["Color"], b.inputs["Base Color"])
    return m


def _hair_object(strands, material, col):
    """Real hair object that shows the (deformed) polylines of `strands` as hair curves. The polylines themselves do not render."""
    g = bpy.data.node_groups.new("HairCurves_" + strands.name, "GeometryNodeTree")
    g.is_modifier = True
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, l = g.nodes, g.links
    aus = n.new("NodeGroupOutput")
    source, m2c, rad, thickness, mat = (n.new(x) for x in ("GeometryNodeObjectInfo", "GeometryNodeMeshToCurve", "GeometryNodeSetCurveRadius",
                                                      "GeometryNodeInputNamedAttribute", "GeometryNodeSetMaterial"))
    source.transform_space = "RELATIVE"
    source.inputs["Object"].default_value = strands
    thickness.data_type = "FLOAT"
    thickness.inputs["Name"].default_value = "hair_radius"
    mat.inputs["Material"].default_value = material
    l.new(source.outputs["Geometry"], m2c.inputs[0])
    l.new(m2c.outputs[0], rad.inputs[0])
    l.new(thickness.outputs["Attribute"], rad.inputs["Radius"])
    l.new(rad.outputs[0], mat.inputs[0])
    l.new(mat.outputs[0], aus.inputs[0])
    data = bpy.data.hair_curves.new(strands.name + "Hair")
    data.materials.append(material)
    o = bpy.data.objects.new(data.name, data)
    col.objects.link(o)
    o.modifiers.new("Hair", "NODES").node_group = g
    strands.hide_render = True
    strands.display_type = "BOUNDS"
    return o


# ---------------------------------------------------------------- Animal
class Animal:
    def __init__(self, name, seed=1):
        self.name = name
        self.rng = np.random.default_rng(seed)
        self.bones = {}
        self.col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.col)
        self.rig = None

    # ------------------------------------------------ Bones
    def skeleton(self, bones):
        """bones: {name: (head, tail, parent bone or None)}"""
        arm = bpy.data.armatures.new(self.name + "Rig")
        rig = bpy.data.objects.new(self.name, arm)
        self.col.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        for n, (a, b, parent_name) in bones.items():
            e = arm.edit_bones.new(n)
            e.head, e.tail = a, b
            if parent_name:
                e.parent = arm.edit_bones[parent_name]
        bpy.ops.object.mode_set(mode="OBJECT")
        rig.hide_render = True
        self.rig, self.bones = rig, bones
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
        return rig

    def turn(self, bone, axis, degrees):
        """Turns a bone additionally around an animal axis ('x','y','z' in rest pose). +y = nose down, +z = to the left."""
        pb = self.rig.pose.bones[bone]
        rest = pb.bone.matrix_local.to_quaternion()
        q = Quaternion({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis], math.radians(degrees))
        pb.rotation_quaternion = (rest.inverted() @ q @ rest) @ pb.rotation_quaternion
        return pb

    def set_lids(self, upper, lower=10, left=0, right=0, slant=0):
        """Poses the eyelids: 0 = wide open, 90 = closed (degrees). Needs the bones lidL, lidR (upper) and ulidL, ulidR (lower), each from
        the eye centre along the gaze, and lids made with lid() on them; in rest pose a lid edge lies across the middle of the eye.
        left/right = extra per side; slant > 0 = lower towards the middle (cheeky), < 0 = sad."""
        for side, extra in (("L", left), ("R", right)):
            for prefix, degrees in (("lid", upper + extra), ("ulid", -lower)):
                pb = self.rig.pose.bones[prefix + side]
                gaze = (pb.bone.tail_local - pb.bone.head_local).normalized()
                across = Vector((0, 0, 1)).cross(gaze).normalized()
                rest = pb.bone.matrix_local.to_quaternion()
                roll = Quaternion(gaze, math.radians(slant * (1 if side == "L" else -1) * (1 if prefix == "lid" else 0.4)))
                open_by = degrees - 52 if prefix == "lid" else degrees + 50
                pb.rotation_quaternion = rest.inverted() @ roll @ Quaternion(across, math.radians(open_by)) @ rest

    # ------------------------------------------------ Meshes
    def _object(self, name, pts, faces, edges=(), materials=(), smooth=True):
        me = bpy.data.meshes.new(f"{self.name}_{name}")
        if len(faces):
            me.from_pydata(np.asarray(pts).tolist(), [], np.asarray(faces).tolist())
        else:                                                    # polylines: written directly, much faster with many hairs
            me.vertices.add(len(pts))
            me.vertices.foreach_set("co", np.asarray(pts, "f4").ravel())
            me.edges.add(len(edges))
            me.edges.foreach_set("vertices", np.asarray(edges, "i4").ravel())
            me.update()
        for s in materials:
            me.materials.append(s)
        if smooth and len(faces):
            me.shade_smooth()
        o = bpy.data.objects.new(me.name, me)
        self.col.objects.link(o)
        o.parent = self.rig
        return o

    def _bind(self, o, names, w):
        for j, n in enumerate(names):
            vg = o.vertex_groups.new(name=n)
            column = np.round(w[:, j], 2)
            order = np.argsort(column, kind="stable")
            values, start = np.unique(column[order], return_index=True)
            for value, idx in zip(values, np.split(order, start[1:])):
                if value > 0:
                    vg.add(idx.tolist(), float(value), "REPLACE")
        mod = o.modifiers.new("Rig", "ARMATURE")
        mod.object = self.rig

    @staticmethod
    def _color(me, name, rgb):
        a = me.attributes.new(name, "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.concatenate([rgb, np.ones((len(rgb), 1))], 1).astype("f4").ravel())

    def body(self, shapes, cuts, step, color, softness):
        self.shapes, self.cuts, self.softness = shapes, cuts, softness
        pts, quads, names, w = weighted_mesh(shapes, cuts, step, softness)
        self.pts, self.quads, self.names, self.w = pts, quads, names, w
        o = self._object("Skin", pts, quads, materials=[make_material(self.name + "Skin", roughness=0.9, attribute="coat")])
        self._color(o.data, "coat", color(pts) * 0.92)
        self._bind(o, names, w)
        nrm = np.empty(len(pts) * 3, "f4")
        o.data.vertices.foreach_get("normal", nrm)
        self.nrm = nrm.reshape(-1, 3)
        return o

    def fur(self, count, length, color, flow, hair_radius, density=None, lift=0.35, clump=0.35, frizz=0.12, strand_size=28, name="Fur",
             mesh=None, bone=None):
        """Hair on the body (or on `mesh` = (points, quads, normals) attached to one bone).

        length(p), color(p, rng), flow(p, n), density(p): functions over points in rest pose.
        """
        pts, quads, nrm = mesh or (self.pts, self.quads, self.nrm)
        z = self.rng
        a, b, c, d = (pts[quads[:, i]] for i in range(4))
        area = np.linalg.norm(np.cross(c - a, d - b), axis=1) / 2
        if density:
            area = area * density((a + c) / 2)
        pick = z.choice(len(quads), count, p=area / area.sum())
        u, v = z.random((count, 1)), z.random((count, 1))
        blend = [(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v]
        p = sum(blend[i] * pts[quads[pick, i]] for i in range(4))
        n = sum(blend[i] * nrm[quads[pick, i]] for i in range(4))
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        l = length(p)
        keep = l > 1e-5
        p, n, l = p[keep], n[keep], l[keep]
        corners, share = quads[pick[keep]], np.concatenate(blend, 1)[keep]
        l = l * z.uniform(0.7, 1.15, len(l))
        s = flow(p, n)
        s = s - n * (s * n).sum(1, keepdims=True)
        s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-6)
        s = s + z.normal(0, frizz, s.shape)
        tip = p + l[:, None] * (n * lift + s * (1 - lift * 0.5))
        if clump:                                                     # pull the tips together into strands
            centers = z.choice(len(p), max(1, len(p) // strand_size), replace=False)
            tree = KDTree(len(centers))
            for i, q in enumerate(p[centers]):
                tree.insert(q, i)
            tree.balance()
            hits = [tree.find(q) for q in p]
            near = centers[np.array([t[1] for t in hits])]
            far = np.array([t[2] for t in hits])
            pull = (clump * np.clip(1.2 - far / np.maximum(l, 1e-5), 0, 1))[:, None]
            tip = tip * (1 - pull) + tip[near] * pull
        k1 = p + l[:, None] * (n * lift * 0.75 + s * 0.22)
        k2 = (k1 + tip) / 2 + n * l[:, None] * lift * 0.12
        m = len(p)
        all_pts = np.stack([p - n * l[:, None] * 0.05, k1, k2, tip], 1).reshape(-1, 3)
        i = np.arange(m)[:, None] * 4
        edges = np.stack([i + [0, 1], i + [1, 2], i + [2, 3]], 1).reshape(-1, 2)
        o = self._object(name, all_pts, [], edges, [self._fur_material()])
        f = color(p, z)
        ramp = np.tile([0.50, 0.80, 1.0, 1.10], (m, 1))
        kind = z.random(m)
        ramp[kind < 0.16, 2:] = [0.80, 0.55]                    # dark guard hairs
        ramp[kind > 0.86, 2:] = [1.15, 1.45]                    # light tips
        self._color(o.data, "coat", np.clip((f[:, None, :] * ramp[:, :, None]).reshape(-1, 3), 0, 1))
        r = hair_radius * z.uniform(0.75, 1.25, m)
        at = o.data.attributes.new("hair_radius", "FLOAT", "POINT")
        at.data.foreach_set("value", (r[:, None] * np.array([1, 0.95, 0.7, 0.12])).astype("f4").ravel())
        if bone:
            names, w = [bone], np.ones((m, 1))
        else:
            names, w = self.names, (self.w[corners] * share[:, :, None]).sum(1)
        self._bind(o, names, np.repeat(w, 4, 0))
        _hair_object(o, self._fur_material(), self.col)
        return o

    def _fur_material(self):
        n = self.name + "Fur"
        return bpy.data.materials.get(n) or make_material(n, roughness=0.42, attribute="coat", Specular_IOR_Level=0.45)

    # ------------------------------------------------ Single parts
    def sphere(self, name, center, r, bone, material, gaze=(1, 0, 0), segments=32, stretch=(1, 1, 1)):
        """Sphere whose pole (+Z of the sphere) points along `gaze` (for eyes: iris at the pole)."""
        rot = Vector(gaze).to_track_quat("Z", "Y").to_matrix()
        pts, fl = [], []
        for i in range(segments + 1):
            for j in range(segments * 2):
                t, f = math.pi * i / segments, math.pi * j / segments
                q = rot @ Vector((math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t)))
                pts.append([center[k] + r * stretch[k] * q[k] for k in range(3)])
        for i in range(segments):
            for j in range(segments * 2):
                j2 = (j + 1) % (segments * 2)
                fl.append((i * segments * 2 + j, (i + 1) * segments * 2 + j, (i + 1) * segments * 2 + j2, i * segments * 2 + j2))
        o = self._object(name, pts, fl, materials=[material])
        pole = np.array([[math.pi * i / segments] * (segments * 2) for i in range(segments + 1)], "f4").ravel()
        o.data.attributes.new("pole", "FLOAT", "POINT").data.foreach_set("value", pole)
        angle = np.array([[math.pi * j / segments for j in range(segments * 2)] for _ in range(segments + 1)], "f4").ravel()
        o.data.attributes.new("side", "FLOAT", "POINT").data.foreach_set("value", np.sin(pole) * np.cos(angle))
        radial = np.stack([np.cos(angle), np.sin(angle), pole * 0.35], 1)
        o.data.attributes.new("fiber", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", radial.astype("f4").ravel())
        self._bind(o, [bone], np.ones((len(pts), 1)))
        return o

    def lid(self, name, center, r, bone, material, gaze, upper=True, thickness=0.0012, width=1.0, hair=None, overhang=0):
        """Eyelid: spherical cap above (or below) the eye. Open in rest pose; turning around the cross axis closes it."""
        forward = Vector(gaze).normalized()
        across = Vector((0, 0, 1)).cross(forward).normalized()
        up = forward.cross(across)
        pts, fl, nu, nv = [], [], 28, 12
        for shell in (r + thickness, r + thickness * 0.2):
            for i in range(nv + 1):
                for j in range(nu + 1):
                    a = math.radians(-100 + 200 * j / nu) * width
                    e = math.radians(-overhang + (90 + overhang) * i / nv)          # overhang: degrees by which the rim reaches over the lid edge
                    v = forward * (math.cos(e) * math.cos(a)) + across * (math.cos(e) * math.sin(a)) + up * (math.sin(e) * (1 if upper else -1))
                    pts.append(Vector(center) + v * shell)
        m = (nv + 1) * (nu + 1)
        for i in range(nv):
            for j in range(nu):
                q = i * (nu + 1) + j
                f = (q, q + 1, q + nu + 2, q + nu + 1)
                fl += [f, tuple(x + m for x in reversed(f))]
        for j in range(nu):
            fl.append((j + m, j + 1 + m, j + 1, j))
        o = self._object(name, pts, fl, materials=[material])
        self._bind(o, [bone], np.ones((len(pts), 1)))
        if hair:                                                 # (count, length, color function, radius): short fur on the lid
            count, l, color, hair_radius = hair
            outer = np.array(pts[:m])
            nrm = outer - np.array(center)
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
            hair_quads = np.array([(i * (nu + 1) + j, i * (nu + 1) + j + 1, (i + 1) * (nu + 1) + j + 1, (i + 1) * (nu + 1) + j)
                           for i in range(nv) for j in range(nu)])
            direction = np.array(up) * (1 if upper else -1) - np.array(forward) * 0.4
            self.fur(count, lambda p: np.full(len(p), l), color, lambda p, n: np.tile(direction, (len(p), 1)), hair_radius, lift=0.22,
                      clump=0.1, name=name + "Fur", mesh=(outer, hair_quads, nrm), bone=bone)
        return o

    def ear(self, name, base, up, front, height, width, outline, curvature, bone, inner, outer_color, hair_length, hair_radius, count,
            notch=None, thickness=0.0016, rim=True, tuft=0, rim_tint=(0.34, 0.25, 0.18), tuft_color=(0.70, 0.57, 0.43)):
        """Curved ear. outline(v) = half width (0..1) at height v (0..1); notch = (v, depth, half height) on the outer rim."""
        up = Vector(up).normalized()
        across = up.cross(Vector(front)).normalized()
        front = across.cross(up).normalized()
        nu, nv = 24, 28
        def point(u, v, offset):
            b = outline(v) * width
            if notch and u > 0:
                b *= 1 - notch[1] * max(0, 1 - abs(v - notch[0]) / notch[2])
            depth = -curvature * width * (1 - u * u) * (1 - 0.65 * v)
            return Vector(base) + up * (v * height) + across * (u * b) + front * (depth + offset)
        grid = lambda off: np.array([point(-1 + 2 * j / nu, i / nv, off * (1 - (2 * j / nu - 1) ** 6)) for i in range(nv + 1) for j in range(nu + 1)])
        forward, back = grid(thickness / 2), grid(-thickness / 2)
        q = np.array([(i * (nu + 1) + j, i * (nu + 1) + j + 1, (i + 1) * (nu + 1) + j + 1, (i + 1) * (nu + 1) + j)
                      for i in range(nv) for j in range(nu)])
        n0 = np.cross(forward[q[0, 1]] - forward[q[0, 0]], forward[q[0, 3]] - forward[q[0, 0]])
        hair_quads = q if n0 @ np.array(front) > 0 else q[:, ::-1]
        o = self._object(name, np.concatenate([forward, back]), np.concatenate([hair_quads, hair_quads[:, ::-1] + len(forward)]), materials=[inner])
        self._bind(o, [bone], np.ones((2 * len(forward), 1)))
        # fur: dense outside, inside only at the rim
        back_normals = np.tile(-np.array(front), (len(back), 1))
        h = np.array(up)
        self.fur(count, lambda p: np.full(len(p), hair_length), outer_color, lambda p, n: np.tile(h, (len(p), 1)), hair_radius,
                  lift=0.25, clump=0.2, name=name + "Fur", mesh=(back, hair_quads[:, ::-1], back_normals), bone=bone)
        if not rim:
            return o
        at_rim = lambda p: np.clip(np.abs(((p - np.array(base)) @ np.array(across)) / width) /
                                 np.maximum([outline(min(1, max(0, v))) for v in ((p - np.array(base)) @ h) / height], 0.05) - 0.62, 0, 1)
        light_color = lambda p, z: np.clip(outer_color(p, z) * 0.6 + np.array(rim_tint), 0, 1)
        self.fur(count // 7, lambda p: np.full(len(p), hair_length * 1.2), light_color, lambda p, n: np.tile(h, (len(p), 1)), hair_radius,
                  density=at_rim, lift=0.35, clump=0.2, name=name + "Rim", mesh=(forward, hair_quads, -back_normals), bone=bone)
        if tuft:                                             # long light hairs from the inner ear rim into the hollow
            side = -1 if (np.array(across)[1] * base[1]) > 0 else 1
            def low_inside(p):
                q = p - np.array(base)
                return ((q @ np.array(across)) * side / width > 0.25) * ((q @ h) / height < 0.42) * ((q @ h) / height > 0.08) * 1.0
            direction = h * 0.9 - np.array(across) * side * 0.55
            self.fur(tuft, lambda p: np.full(len(p), hair_length * 3.6), lambda p, z: np.array(tuft_color) * z.uniform(0.7, 1.15, (len(p), 1)),
                      lambda p, n: np.tile(direction, (len(p), 1)), hair_radius, density=low_inside, lift=0.45, clump=0.3, frizz=0.2,
                      name=name + "Tuft", mesh=(forward, hair_quads, -back_normals), bone=bone)
        return o

    def front_point(self, y, z, x_start, distance=0.0):
        """Point on the body surface, seen from the front (+x), `distance` in front of it."""
        x = np.arange(x_start, x_start - 0.12, -0.0002)
        d = _field(self.shapes, self.cuts, np.stack([x, np.full_like(x, y), np.full_like(x, z)], 1).astype("f4"))
        return Vector((float(x[np.argmax(d < distance)]), y, z))

    def stroke(self, name, runs, hair_radius, bone, material):
        """Lines through given points (e.g. the mouth line), thinner at the ends."""
        pts, edges, rad = [], [], []
        for run in runs:
            for i, q in enumerate(run):
                pts.append(q)
                rad.append(hair_radius * (0.35 + 0.65 * math.sin(math.pi * min(1, 0.25 + 0.75 * i / (len(run) - 1)))))
                if i:
                    edges.append((len(pts) - 2, len(pts) - 1))
        o = self._object(name, pts, [], edges, [material])
        o.data.attributes.new("hair_radius", "FLOAT", "POINT").data.foreach_set("value", rad)
        self._bind(o, [bone], np.ones((len(pts), 1)))
        _hair_object(o, material, self.col)
        return o

    def strands(self, name, curves, hair_radius, bone, material):
        """Whiskers and the like: curves = list of (start, direction, length, sag)."""
        pts, edges, rad = [], [], []
        for a, r, l, sag in curves:
            r = Vector(r).normalized()
            for i in range(9):
                t = i / 8
                pts.append(Vector(a) + r * l * t + Vector((0, 0, -sag * l * t * t)))
                rad.append(hair_radius * (1 - t) ** 0.7 + hair_radius * 0.08)
                if i:
                    edges.append((len(pts) - 2, len(pts) - 1))
        o = self._object(name, pts, [], edges, [material])
        o.data.attributes.new("hair_radius", "FLOAT", "POINT").data.foreach_set("value", rad)
        self._bind(o, [bone], np.ones((len(pts), 1)))
        _hair_object(o, material, self.col)
        return o


def eye_material(name, iris_inner, iris_outer, pupil=0.45, slit=1.0, iris=0.95, sclera=(0.02, 0.015, 0.01)):
    """Glossy eye: pupil and iris around the pole of the sphere. Radii in radians; slit > 1 makes the pupil narrow."""
    m = make_material(name, roughness=0.03, Coat_Weight=1.0, Coat_Roughness=0.02)
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    pol, side = t.nodes.new("ShaderNodeAttribute"), t.nodes.new("ShaderNodeAttribute")
    pol.attribute_name, side.attribute_name = "pole", "side"
    # distance with a stretched cross axis: sqrt(pole² + (slit²-1)·side²)
    f = t.nodes.new("ShaderNodeMath"); f.operation = "MULTIPLY"
    f.inputs[1].default_value = math.sqrt(max(0, slit ** 2 - 1))
    t.links.new(side.outputs["Fac"], f.inputs[0])
    q = t.nodes.new("ShaderNodeCombineXYZ")
    t.links.new(pol.outputs["Fac"], q.inputs[0]); t.links.new(f.outputs[0], q.inputs[1])
    l = t.nodes.new("ShaderNodeVectorMath"); l.operation = "LENGTH"
    t.links.new(q.outputs[0], l.inputs[0])
    color = t.nodes.new("ShaderNodeValToRGB")
    r = color.color_ramp
    r.elements[0].position, r.elements[0].color = pupil / 1.6, (*iris_inner, 1)
    r.elements[1].position, r.elements[1].color = iris * 0.92 / 1.6, (*iris_outer, 1)
    e = r.elements.new(iris / 1.6); e.color = (*sclera, 1)
    d = t.nodes.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = 1.6
    t.links.new(pol.outputs["Fac"], d.inputs[0]); t.links.new(d.outputs[0], color.inputs[0])
    open_map = t.nodes.new("ShaderNodeMapRange")
    open_map.inputs["From Min"].default_value, open_map.inputs["From Max"].default_value = pupil, pupil + 0.05
    t.links.new(l.outputs["Value"], open_map.inputs["Value"])
    mix_node = t.nodes.new("ShaderNodeMix"); mix_node.data_type = "RGBA"
    color_inputs = [s for s in mix_node.inputs if s.type == "RGBA"]
    color_inputs[0].default_value = (0.002, 0.002, 0.002, 1)
    r.elements.new(iris * 0.74 / 1.6).color = tuple(0.5 * (x + y) for x, y in zip(iris_inner, iris_outer)) + (1,)
    fiber_attr, grain, strength, mult = (t.nodes.new("ShaderNode" + x) for x in ("Attribute", "TexNoise", "MapRange", "VectorMath"))
    fiber_attr.attribute_name = "fiber"
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 9.0, 5.0
    strength.inputs["From Min"].default_value, strength.inputs["From Max"].default_value = 0.35, 0.65
    strength.inputs["To Min"].default_value, strength.inputs["To Max"].default_value = 0.45, 1.25
    mult.operation = "MULTIPLY"
    t.links.new(fiber_attr.outputs["Vector"], grain.inputs["Vector"]); t.links.new(grain.outputs[0], strength.inputs["Value"])
    t.links.new(color.outputs["Color"], mult.inputs[0]); t.links.new(strength.outputs["Result"], mult.inputs[1])
    t.links.new(mult.outputs["Vector"], color_inputs[1])
    t.links.new(open_map.outputs["Result"], mix_node.inputs[0])
    t.links.new([s for s in mix_node.outputs if s.type == "RGBA"][0], b.inputs["Base Color"])
    return m


def noise(p, scale, seed=0):
    """Soft noise -1..1 from layered sine waves (fast, no extra packages)."""
    r = np.random.default_rng(seed)
    s = np.zeros(len(p))
    for _ in range(7):
        k = r.normal(0, 1, 3) * scale
        s += np.sin(p @ k + r.uniform(0, 6.28))
    return s / 3.5


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
