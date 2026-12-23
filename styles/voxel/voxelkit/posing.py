"""Poses without Blender: computes bones and rig object the way Blender does.

For previews of poses and for movement cycles that need ground contact. No bpy.

Rules as in Blender:
- Every bone has rest axes X, Y, Z (Y = head → tip, Z from `bone_roll_up`), like `build_armature`.
- Pose rotation: Euler XYZ in degrees, local (matrix Rz · Ry · Rx); pose location: local in metres.
- Children inherit the pose of their parents. Parts without parent hang on the unmoved bone `root`.
- Rig object: location in metres, Euler XYZ in degrees (world).

Pose as dict:
    {"obj": {"loc": (x, y, z), "rot": (rx, ry, rz)},
     "bones": {"leg.L": {"rot": (20, 0, 0)}, "body": {"rot": (5, 0, 0), "loc": (0, 0.02, 0)}}}
"""

import math


def _norm(v):
    l = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / l for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def mat_mul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def mat_vec(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


def transpose(m):
    return tuple(tuple(m[j][i] for j in range(3)) for i in range(3))


def euler_xyz(deg):
    """Rotation matrix like Blender's Euler 'XYZ' (first X, then Y, then Z)."""
    x, y, z = (math.radians(a) for a in deg)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    rz = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    return mat_mul(rz, mat_mul(ry, rx))


IDENT = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


class Skeleton:
    """Rest position of all bones of a character (from the VoxelModel)."""

    def __init__(self, model, roll_up=None):
        self.model = model
        s = model.voxel_size
        roll_up = roll_up or {}
        # root as in build_armature: head at the origin, tip +Y, roll up
        self.bones = {"root": (None, (0.0, 0.0, 0.0), self._axes((0, 0, 0), (0, 4 * s, 0), (0, 0, 1)))}
        pending = dict(model.parts)
        while pending:
            done = False
            for name, part in list(pending.items()):
                parent = part.parent or "root"
                if parent not in self.bones:
                    continue
                head = model.to_world(part.pivot)
                tail = model.to_world(part.tail) if part.tail else (head[0], head[1], head[2] + 4 * s)
                up = roll_up.get(name, (0, 0, 1))
                self.bones[name] = (parent, head, self._axes(head, tail, up))
                del pending[name]
                done = True
            if not done:
                raise ValueError(f"Unknown parents: {[p.parent for p in pending.values()]}")

    @staticmethod
    def _axes(head, tail, up):
        y = _norm(tuple(tail[i] - head[i] for i in range(3)))
        if abs(_dot(_norm(up), y)) > 0.99:
            up = (0, -1, 0)
        z = _norm(tuple(up[i] - _dot(up, y) * y[i] for i in range(3)))
        x = _cross(y, z)
        return tuple((x[i], y[i], z[i]) for i in range(3))     # columns X, Y, Z

    def head(self, bone):
        return self.bones[bone][1]

    def transforms(self, pose):
        """{bone: (M, t)}: rest-position world point p → M·p + t (without rig object)."""
        bp = (pose or {}).get("bones", {})
        out = {}

        def get(name):
            if name in out:
                return out[name]
            parent, h, b = self.bones[name]
            pm, pt = get(parent) if parent else (IDENT, (0.0, 0.0, 0.0))
            p = bp.get(name, {})
            r = euler_xyz(p.get("rot", (0, 0, 0)))
            loc = p.get("loc", (0, 0, 0))
            m = mat_mul(b, mat_mul(r, transpose(b)))                  # rotation around the pivot h
            mh = mat_vec(m, h)
            bl = mat_vec(b, loc)
            t = tuple(h[i] - mh[i] + bl[i] for i in range(3))
            # chain with the parents
            out[name] = (mat_mul(pm, m), tuple(mat_vec(pm, t)[i] + pt[i] for i in range(3)))
            return out[name]

        for name in self.bones:
            get(name)
        return out

    def point_fn(self, pose):
        """Function f(bone, point) → world point including the rig object."""
        tr = self.transforms(pose)
        obj = (pose or {}).get("obj", {})
        om = euler_xyz(obj.get("rot", (0, 0, 0)))
        ol = obj.get("loc", (0, 0, 0))

        def f(bone, p):
            m, t = tr[bone]
            q = tuple(mat_vec(m, p)[i] + t[i] for i in range(3))
            q = mat_vec(om, q)
            return tuple(q[i] + ol[i] for i in range(3))
        return f


def posed_meshes(model, meshes, choice, skeleton, pose):
    """Put meshes from mesher.build_model_meshes into the pose (for previews)."""
    parts = model.active_parts(choice)
    f = skeleton.point_fn(pose)
    return {name: ([f(parts[name].bone, v) for v in verts], polys, cols)
            for name, (verts, polys, cols) in meshes.items()}


def part_corners(model, part_name):
    """Corners of all voxels of a part in world metres (rest position), for contact calculations."""
    part = model.parts[part_name]
    pts = set()
    for (x, y, z) in part.vox:
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    pts.add((x + dx, y + dy, z + dz))
    return [model.to_world(p) for p in pts]
