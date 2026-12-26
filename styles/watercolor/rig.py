"""Posable picture-book figures (runs in Blender): soft fused shapes on a skeleton, painted with scripts/watercolor.py.

A figure faces -y, stands on z = 0, units are metres. Build in the resting shape, then pose() / place().
Shapes: ("b", centre, half axes[, rotation]) = ellipsoid, ("t", points, radii) = round stroke.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from scripts import watercolor as w


class Figure:
    def __init__(self, name, bones, at=(0, 0, 0), turn=0.0, scale=1.0, line=0.005):
        """bones: [(name, head, tail, parent or None), ...]"""
        self.name, self.line = name, line
        arm = bpy.data.armatures.new(name)
        self.rig = bpy.data.objects.new(name, arm)
        bpy.context.scene.collection.objects.link(self.rig)
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")
        for n, head, tail, parent in bones:
            b = arm.edit_bones.new(n)
            b.head, b.tail = head, tail
            if parent:
                b.parent = arm.edit_bones[parent]
        bpy.ops.object.mode_set(mode="OBJECT")
        self.bones = {n: (np.array(h, float), np.array(t, float)) for n, h, t, _ in bones}
        for pb in self.rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
        self.rig.location, self.rig.rotation_euler, self.rig.scale = at, (0, 0, math.radians(turn)), (scale,) * 3
        self.trees = {}
        self.extras = {}             # interchangeable parts, e.g. mouths: name -> [objects]

    # ---------------------------------------------------------------- building
    def _skin(self, obj, bones, sharp=6, regions=None):
        """Weights from the distance to the bones. regions = [(bones, surface tree)]: every bone moves only its own region."""
        n = len(obj.data.vertices)
        co = np.empty(n * 3)
        obj.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        if isinstance(bones, str):
            bones = [bones]
        dist = []
        for b in bones:
            a, e = self.bones[b]
            t = np.clip(((co - a) @ (e - a)) / ((e - a) @ (e - a)), 0, 1)
            dist.append(np.linalg.norm(co - (a + t[:, None] * (e - a)), axis=1))
        k = (1 / (np.array(dist) + 0.004)) ** sharp
        if regions:
            total = np.zeros_like(k)
            for names, tree in regions:
                near = np.array([1 / (tree.find_nearest(Vector(c))[3] + 0.010) ** 3 for c in co])
                own = k * np.array([b in names for b in bones])[:, None]
                total += own / (own.sum(axis=0) + 1e-30) * near
            k = total
        k /= k.sum(axis=0)
        for b, row in zip(bones, k):
            vg = obj.vertex_groups.new(name=b)
            for i in np.nonzero(row > 0.01)[0]:
                vg.add([int(i)], float(row[i]), "REPLACE")
        obj.parent = self.rig
        mod = obj.modifiers.new("Rig", "ARMATURE")
        mod.object = self.rig

    def fused(self, name, shapes, mat, bones=None, voxel=0.008, smooth=6, line=1.0, mask=None, blush=None, sharp=6):
        """Melts the shapes into one soft body with a single contour. mask/blush: function(x, y, z) -> 0…1 for the paint.
        shapes may be a dict {("bone", ...): [shapes]}: then a limb only pulls its own part along."""
        vs, fs, regions = [], [], []
        groups = shapes if isinstance(shapes, dict) else {None: shapes}
        if isinstance(shapes, dict):
            bones = list(dict.fromkeys(b for names in shapes for b in names))
        def add(o):
            base, mw = len(vs), Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)
            vs.extend(mw @ v.co for v in o.data.vertices)
            fs.extend(tuple(base + i for i in p.vertices) for p in o.data.polygons)
            bpy.data.objects.remove(o)
        for names, group in groups.items():
            v0, f0 = len(vs), len(fs)
            for s in group:
                if s[0] == "b":
                    add(w.blob("tmp", s[1], s[2], mat, rot=s[3] if len(s) > 3 else (0, 0, 0), line=0, seg=24, rings=16))
                else:
                    add(w.tube("tmp", s[1], s[2], mat, line=0))
                    for p, r in ((s[1][0], s[2][0]), (s[1][-1], s[2][-1])):
                        add(w.blob("tmp", p, (r, r, r), mat, line=0, seg=14, rings=10))
            if names:
                regions.append((names, BVHTree.FromPolygons(vs[v0:], [tuple(i - v0 for i in q) for q in fs[f0:]])))
        raw = w.mesh("raw", vs, fs, mat)
        rm = raw.modifiers.new("r", "REMESH")
        rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", voxel, True
        sm = raw.modifiers.new("s", "SMOOTH")
        sm.factor, sm.iterations = 0.5, smooth
        me = bpy.data.meshes.new_from_object(raw.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        verts, faces = [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
        bpy.data.objects.remove(raw)
        o = w.mesh(f"{self.name}_{name}", verts, faces, mat)
        for attr, fn in (("mask", mask), ("blush", blush)):
            if fn:
                o.data.attributes.new(attr, "FLOAT", "POINT").data.foreach_set("value", [float(fn(*v)) for v in verts])
        self.trees[name] = BVHTree.FromPolygons(verts, faces)
        self._skin(o, bones, sharp, regions)
        if line:
            w.outline(o, self.line * line, seed=len(name))
        return o

    def rigid(self, obj, bone):
        """Hangs a finished object (built in resting coordinates) on one bone."""
        me, mw = obj.data, Matrix.LocRotScale(obj.location, obj.rotation_euler, obj.scale)
        me.transform(mw)
        obj.location, obj.rotation_euler, obj.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
        outl = obj.modifiers.get("Ink")
        self._skin(obj, [bone])
        if outl:                                             # bend first, then draw the line
            obj.modifiers.move(len(obj.modifiers) - 1, 0)
        return obj

    def surface(self, part, x, z, lift=0.0):
        """Point on the front of a part."""
        hit = self.trees[part].ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))
        if hit[0] is None:
            raise ValueError(f"{self.name}: no surface of {part} at x={x}, z={z}")
        return hit[0] + hit[1] * lift

    def ink(self, part, points, width, bone, color=w.INK):
        """Pen stroke on the front of a part, points as (x, z), thin at both ends."""
        pts = [self.surface(part, x, z, 0.0005) for x, z in points]
        rad = [width * (0.35 if i in (0, len(pts) - 1) else 1.0) for i in range(len(pts))]
        return self.rigid(w.tube("Ink", pts, rad, w.flat("Pen", color), line=0, seg=8), bone)

    def fur(self, part, spots, length, width, bones, color=w.INK):
        """Short pen strokes on the coat. spots: [(point near the surface, direction), ...]"""
        mat = w.flat("Fur", color)
        for p, d in spots:
            hit = self.trees[part].find_nearest(Vector(p))
            t = Vector(d) - hit[1] * Vector(d).dot(hit[1])
            if t.length < 1e-4:
                continue
            t = t.normalized() * length
            q = [hit[0] + hit[1] * 0.001, self.trees[part].find_nearest(hit[0] + t * 0.5)[0] + hit[1] * 0.002,
                 self.trees[part].find_nearest(hit[0] + t)[0] + hit[1] * 0.001]
            o = w.tube("FurStroke", q, [width * 0.5, width, width * 0.2], mat, line=0, seg=6)
            self._skin(o, bones)

    def warp(self, fn):
        """Last building step: changes proportions of the finished figure, fn(Vector) -> Vector (before the first pose)."""
        for o in bpy.data.objects:
            if o.parent == self.rig and o.type == "MESH":
                for v in o.data.vertices:
                    v.co = fn(v.co)
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")
        for b in self.rig.data.edit_bones:
            b.head, b.tail = fn(b.head.copy()), fn(b.tail.copy())
        bpy.ops.object.mode_set(mode="OBJECT")

    # ---------------------------------------------------------------- posing
    def pose(self, angles, frame=None):
        """angles: {bone: (x, y, z) in degrees around the figure's own axes (x right, y back, z up)}; frame = set a key."""
        for n, a in angles.items():
            pb = self.rig.pose.bones[n]
            rest = pb.bone.matrix_local.to_3x3()
            q = Euler([math.radians(v) for v in a[:3]], a[3] if len(a) > 3 else "XYZ").to_matrix()     # a[3] = order, "YXZ" turns around y first
            pb.rotation_quaternion = (rest.inverted() @ q @ rest).to_quaternion()
            if frame is not None:
                pb.keyframe_insert("rotation_quaternion", frame=frame)

    def place(self, frame, at, turn=0.0, angles=None, lean=(0, 0), eyes=1.0, show=()):
        """Complete posture from `frame` on (held until the next one). lean = tilt of the whole figure around x and y in degrees;
        eyes = 1 open … 0.1 closed; show = names of the interchangeable parts (self.extras) that are visible."""
        self.rig.location = at
        self.rig.rotation_euler = (math.radians(lean[0]), math.radians(lean[1]), math.radians(turn))
        self.rig.keyframe_insert("location", frame=frame)
        self.rig.keyframe_insert("rotation_euler", frame=frame)
        self.pose({**{b: (0, 0, 0) for b in self.bones}, **(angles or {})}, frame)
        for n in ("eyeL", "eyeR"):
            pb = self.rig.pose.bones[n]
            pb.scale = (1, eyes, 1)
            pb.keyframe_insert("scale", frame=frame)
        for name, objs in self.extras.items():
            for o in objs:
                o.hide_render = o.hide_viewport = name not in show
                o.keyframe_insert("hide_render", frame=frame)
                o.keyframe_insert("hide_viewport", frame=frame)
        bpy.context.view_layer.update()

    def world(self, bone, point):
        """Where a point of the resting shape is in the current posture."""
        pb = self.rig.pose.bones[bone]
        return self.rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ Vector(point)
