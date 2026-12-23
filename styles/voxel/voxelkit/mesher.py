"""Builds a mesh with bevelled cube edges from a VoxelPart (pure Python).

Every visible cube face becomes a "tile":
  * an inner flat face (inset by `bevel`)
  * 4 border strips:
      - outer edge (neighbouring face visible too): half a 45° bevel
      - between two voxels of the same plane: V groove (the toy look)
  * corner triangles that connect the strips

Result: verts, polys, poly_colors (sRGB) in world coordinates.
"""

from __future__ import annotations

DIRS = [
    (0, (1, 0, 0)), (0, (-1, 0, 0)),
    (1, (0, 1, 0)), (1, (0, -1, 0)),
    (2, (0, 0, 1)), (2, (0, 0, -1)),
]


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _unit(axis, sign=1):
    v = [0, 0, 0]
    v[axis] = sign
    return tuple(v)


def _newell(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[(i + 1) % len(pts)]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    return (nx, ny, nz)


def _shade(rgb, f):
    return (rgb[0] * f, rgb[1] * f, rgb[2] * f)


def build_part_mesh(model, part, bevel=0.08, groove=0.06, groove_shade=0.82,
                    chamfer_shade=0.95):
    """bevel/groove in voxel units (0.08 = 8 % of the edge length)."""
    vox = part.vox
    verts: list[tuple[float, float, float]] = []
    vindex: dict[tuple, int] = {}
    polys: list[tuple[int, ...]] = []
    colors: list[tuple[float, float, float]] = []

    sc = getattr(part, "scale", 1.0)        # HD parts: half grid

    def vid(p):
        w = model.to_world((p[0] * sc, p[1] * sc, p[2] * sc))
        key = (round(w[0], 6), round(w[1], 6), round(w[2], 6))
        i = vindex.get(key)
        if i is None:
            i = len(verts)
            vindex[key] = i
            verts.append(w)
        return i

    def emit(pts, n, rgb):
        nn = _newell(pts)
        if nn[0] * n[0] + nn[1] * n[1] + nn[2] * n[2] < 0:
            pts = list(reversed(pts))
        idx = tuple(vid(p) for p in pts)
        if len(set(idx)) < 3:
            return
        polys.append(idx)
        colors.append(rgb)

    for pos, key in vox.items():
        rgb = model.voxel_rgb(key, pos)
        x, y, z = pos
        for axis, n in DIRS:
            if (x + n[0], y + n[1], z + n[2]) in vox:
                continue
            sign = n[axis]
            t1, t2 = [a for a in range(3) if a != axis]
            base = [float(x), float(y), float(z)]
            if sign > 0:
                base[axis] += 1.0
            base = tuple(base)

            def corner(u, v):
                return _add(_add(base, _unit(t1, u)), _unit(t2, v))

            def inner(u, v):
                uu = bevel if u == 0 else 1 - bevel
                vv = bevel if v == 0 else 1 - bevel
                return _add(_add(base, _scale(_unit(t1), uu)), _scale(_unit(t2), vv))

            # inner face
            emit([inner(0, 0), inner(1, 0), inner(1, 1), inner(0, 1)], n, rgb)

            # borders: (axis of the side, sign of the side, corners of the edge)
            edges = {
                ("u", 0): ((0, 0), (0, 1), _unit(t1, -1)),
                ("u", 1): ((1, 0), (1, 1), _unit(t1, 1)),
                ("v", 0): ((0, 0), (1, 0), _unit(t2, -1)),
                ("v", 1): ((0, 1), (1, 1), _unit(t2, 1)),
            }
            offs = {}
            kinds = {}
            for ek, (c1, c2, m) in edges.items():
                side_visible = (x + m[0], y + m[1], z + m[2]) not in vox
                if side_visible:
                    off = _scale(_add(n, m), -bevel / 2.0)
                    kinds[ek] = "chamfer"
                    col = _shade(rgb, chamfer_shade)
                elif (x + m[0] + n[0], y + m[1] + n[1], z + m[2] + n[2]) in vox:
                    # re-entrant edge: the strip runs into the inner edge
                    off = (0.0, 0.0, 0.0)
                    kinds[ek] = "concave"
                    col = _shade(rgb, groove_shade)
                else:
                    off = _scale(n, -groove)
                    kinds[ek] = "groove"
                    col = _shade(rgb, groove_shade)
                offs[ek] = off
                p1 = _add(corner(*c1), off)
                p2 = _add(corner(*c2), off)
                emit([inner(*c1), inner(*c2), p2, p1], n, col)

            # corners
            for u in (0, 1):
                for v in (0, 1):
                    eu, ev = ("u", u), ("v", v)
                    c = corner(u, v)
                    pu = _add(c, offs[eu])
                    pv = _add(c, offs[ev])
                    both = kinds[eu] == "chamfer" and kinds[ev] == "chamfer"
                    col = _shade(rgb, chamfer_shade if both else groove_shade)
                    emit([inner(u, v), pu, pv], n, col)
                    if ({kinds[eu], kinds[ev]} == {"chamfer", "groove"}
                            and sum(edges[eu if kinds[eu] == "groove" else ev][2]) > 0):
                        # close the hole where bevel and groove meet at a voxel border
                        # (only from the voxel on the negative side, otherwise a double face)
                        ce, ge = (eu, ev) if kinds[eu] == "chamfer" else (ev, eu)
                        mc, mg = edges[ce][2], edges[ge][2]
                        hole = [_add(c, offs[ge]), _add(c, offs[ce]), _add(c, _scale(mc, -groove))]
                        emit(hole, mg, _shade(rgb, groove_shade))
                    if both:
                        m1 = edges[eu][2]
                        m2 = edges[ev][2]
                        q = _add(c, _scale(_add(_add(n, m1), m2), -bevel / 3.0))
                        emit([pu, pv, q], n, col)

    return verts, polys, colors


def build_flat_mesh(model, part, skip_normals=(), shade=None):
    """Fast variant without bevels: one face per visible cube side.

    skip_normals: e.g. {(0, 0, -1)} to leave out undersides in the ground.
    shade: optional function (normal) -> brightness factor (painted shading).
    """
    vox = part.vox
    verts, vindex, polys, colors = [], {}, [], []
    s = model.voxel_size
    ox, oy, oz = model.origin
    skip = set(tuple(n) for n in skip_normals)

    def vid(x, y, z):
        key = (x, y, z)
        i = vindex.get(key)
        if i is None:
            i = len(verts)
            vindex[key] = i
            verts.append(((x - ox) * s, (y - oy) * s, (z - oz) * s))
        return i

    # corners per direction, counter-clockwise seen from outside
    quads = {
        (1, 0, 0):  ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
        (-1, 0, 0): ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
        (0, 1, 0):  ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
        (0, -1, 0): ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
        (0, 0, 1):  ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
        (0, 0, -1): ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)),
    }
    dirs = [d for d in quads if d not in skip]
    for (x, y, z), key in vox.items():
        rgb = None
        for d in dirs:
            if (x + d[0], y + d[1], z + d[2]) in vox:
                continue
            if rgb is None:
                rgb = model.voxel_rgb(key, (x, y, z))
            c = rgb if shade is None else _shade(rgb, shade(d))
            polys.append(tuple(vid(x + a, y + b, z + cc) for a, b, cc in quads[d]))
            colors.append(c)
    return verts, polys, colors


def build_model_meshes(model, choice=None, **kw):
    """Meshes of all fixed parts plus the chosen expression variants (default: index 0)."""
    parts = model.active_parts(choice)
    return {name: build_part_mesh(model, part, **kw) for name, part in parts.items()}
