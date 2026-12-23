"""Voxel data model (pure Python, runs inside and outside Blender).

Coordinates: voxel (x, y, z) occupies the cube [x, x+1] x [y, y+1] x [z, z+1].
x = right (seen from the camera), y = towards the back, z = up.
Characters look towards -Y (Blender front view).
The left side of a character is at +X (Blender convention .L).
"""

from __future__ import annotations

import colorsys


def hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _hash3(x: int, y: int, z: int, seed: int = 0) -> float:
    """Deterministic pseudo random number in [0, 1) per voxel position."""
    n = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 2654435761)
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / float(0x1000000)


class VoxelPart:
    """A rigid body part: hangs on exactly one bone later."""

    def __init__(self, name: str, pivot=(0.0, 0.0, 0.0), parent: str | None = None,
                 tail=None, bone: str | None = None, material: str | None = None,
                 scale: float = 1.0):
        self.name = name
        self.material = material                      # None = default material of the character
        # HD parts in faces: scale 0.5 = half grid (0.025 m). The coordinates
        # of the part then count in half voxels: (2, 0, 12) lies at voxel (1, 0, 6).
        self.scale = float(scale)
        self.bone = bone or name                      # bone the part hangs on
        self.pivot = tuple(float(v) for v in pivot)   # joint in voxel coordinates
        self.tail = tuple(float(v) for v in tail) if tail else None
        self.parent = parent
        self.vox: dict[tuple[int, int, int], str] = {}

    # --- basic operations -------------------------------------------------
    def set(self, x, y, z, color):
        self.vox[(int(x), int(y), int(z))] = color

    def get(self, x, y, z):
        return self.vox.get((int(x), int(y), int(z)))

    def remove(self, x, y, z):
        self.vox.pop((int(x), int(y), int(z)), None)

    def box(self, x0, x1, y0, y1, z0, z1, color):
        """Box, limits inclusive."""
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    self.set(x, y, z, color)

    def cylinder(self, center, radius, start, end, color, end_radius=None, hollow=None, axis="z"):
        """Round shape along an axis: column, disc (start == end), cone (end_radius) or tube/ring (hollow = wall thickness).

        center: the two other coordinates, e.g. (x, y) for axis="z"; (y, z) for "x"; (x, z) for "y". Half values
        (10.5) give an even width. start/end: first and last layer along the axis, inclusive.
        """
        a, b = center
        r1 = radius if end_radius is None else end_radius
        for i in range(start, end + 1):
            r = radius + (r1 - radius) * ((i - start) / (end - start) if end > start else 0)
            for p in range(int(a - r) - 1, int(a + r) + 2):
                for q in range(int(b - r) - 1, int(b + r) + 2):
                    d2 = (p - a) ** 2 + (q - b) ** 2
                    if d2 > (r + 0.25) ** 2 or (hollow and r > hollow and d2 <= (r - hollow + 0.25) ** 2):
                        continue
                    self.set(*{"z": (p, q, i), "x": (i, p, q), "y": (p, i, q)}[axis], color)

    def blob(self, center, radii, color, power=3.0, keep=None, shell=None):
        """Superellipsoid: power 2 = ellipsoid, higher = more angular/blocky.

        shell: fill only a shell of this thickness (in voxels), saves voxels for large shapes.
        color may also be a function (x, y, z) -> colour name.
        """
        cx, cy, cz = center
        rx, ry, rz = radii
        if shell:
            irx, iry, irz = (max(0.01, r - shell) for r in radii)
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
                for z in range(int(cz - rz) - 1, int(cz + rz) + 2):
                    u = abs((x + 0.5 - cx) / rx)
                    v = abs((y + 0.5 - cy) / ry)
                    w = abs((z + 0.5 - cz) / rz)
                    if u ** power + v ** power + w ** power <= 1.0:
                        if shell:
                            iu = abs((x + 0.5 - cx) / irx)
                            iv = abs((y + 0.5 - cy) / iry)
                            iw = abs((z + 0.5 - cz) / irz)
                            if iu ** power + iv ** power + iw ** power < 1.0:
                                continue
                        if keep is None or keep(x, y, z):
                            self.set(x, y, z, color(x, y, z) if callable(color) else color)

    def paint(self, color, where):
        """Recolour existing voxels for which where(x, y, z, old_color) is true."""
        for (x, y, z), c in list(self.vox.items()):
            if where(x, y, z, c):
                self.vox[(x, y, z)] = color

    def front_voxel(self, x, z):
        """Front-most voxel (smallest y) in column (x, z) or None."""
        ys = [y for (vx, y, vz) in self.vox if vx == x and vz == z]
        return (x, min(ys), z) if ys else None

    def paint_front(self, x, z, color, depth=1):
        """Recolour the front-most `depth` voxels of a column."""
        ys = sorted(y for (vx, y, vz) in self.vox if vx == x and vz == z)
        for y in ys[:depth]:
            self.vox[(x, y, z)] = color

    def subtract(self, other: "VoxelPart"):
        for k in other.vox:
            self.vox.pop(k, None)

    def bounds(self):
        xs, ys, zs = zip(*self.vox) if self.vox else ((0,), (0,), (0,))
        return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


class VoxelModel:
    def __init__(self, name: str, palette: dict[str, str], voxel_size: float = 0.05,
                 origin=(0.0, 0.0, 0.0), jitter: float = 0.05, seed: int = 1,
                 saturation: float = 1.0):
        self.name = name
        self.palette = palette            # name -> hex
        self.voxel_size = voxel_size      # metres per voxel
        self.origin = tuple(origin)       # voxel coordinate that lies at world (0,0,0)
        self.jitter = jitter              # colour noise per cube
        self.seed = seed
        self.saturation = saturation      # factor on the palette saturation
        self.parts: dict[str, VoxelPart] = {}       # one bone per part
        # facial expressions: group -> list of variants (index = control value on the rig, 0 = default)
        self.variant_groups: dict[str, list[VoxelPart]] = {}
        # several groups can share one control (e.g. wing.L + wing.R -> "wings")
        self.control_of: dict[str, str] = {}
        self.no_jitter: set[str] = set()  # colours without noise (e.g. pupils)

    def add_part(self, part: VoxelPart) -> VoxelPart:
        self.parts[part.name] = part
        return part

    def add_variant(self, group: str, part: VoxelPart) -> VoxelPart:
        self.variant_groups.setdefault(group, []).append(part)
        return part

    def variant_index(self, group: str, name: str) -> int:
        names = [p.name.split("_", 1)[1] for p in self.variant_groups[group]]
        return names.index(name)

    def active_parts(self, choice: dict | None = None) -> dict[str, "VoxelPart"]:
        """All fixed parts plus the chosen variant per group (default: index 0)."""
        out = dict(self.parts)
        for g, vs in self.variant_groups.items():
            sel = (choice or {}).get(g)
            idx = self.variant_index(g, sel) if isinstance(sel, str) else (sel or 0)
            out[vs[idx].name] = vs[idx]
        return out

    def to_world(self, p):
        s = self.voxel_size
        return tuple((p[i] - self.origin[i]) * s for i in range(3))

    def voxel_rgb(self, key: str, pos) -> tuple[float, float, float]:
        """sRGB colour of a voxel including slight brightness/hue noise."""
        r, g, b = hex_to_rgb(self.palette[key])
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        s = min(1.0, s * self.saturation)
        if key in self.no_jitter or self.jitter <= 0:
            return colorsys.hls_to_rgb(h, l, s)
        n1 = _hash3(*pos, seed=self.seed) - 0.5
        n2 = _hash3(*pos, seed=self.seed + 7) - 0.5
        l = min(1.0, max(0.0, l + n1 * 2 * self.jitter))
        h = (h + n2 * self.jitter * 0.15) % 1.0
        return colorsys.hls_to_rgb(h, l, s)

    def stats(self):
        return {n: len(p.vox) for n, p in self.parts.items()}

    def check_overlaps(self):
        """Overlaps between fixed parts and between parts and each variant."""
        seen = {}
        clashes = []
        for n, p in self.parts.items():
            if p.scale != 1.0:
                continue
            for k in p.vox:
                if k in seen:
                    clashes.append((k, seen[k], n))
                seen[k] = n
        for vs in self.variant_groups.values():
            for v in vs:
                if v.scale != 1.0:
                    continue                  # HD parts are on a different grid
                for k in v.vox:
                    if k in seen:
                        clashes.append((k, seen[k], v.name))
        return clashes


def noise(x, y, z, seed=0) -> float:
    return _hash3(x, y, z, seed)
