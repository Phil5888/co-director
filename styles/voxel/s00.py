"""Example scene S00 (trial run for the voxel kit and build.py; not needed for the film and may be deleted).

Shows the two things every scene needs: SHOTS and build(). A table made of blocks, on it a round bottle whose cork jumps off as a
movable part, plus light, sky, burst and text (helpers from scripts/scene_helpers.py). No bpy code of its own.
Trial run:  cd ~/repos/<FILM> && ./film stills S00
"""
from scripts import scene_helpers as h
from scripts.voxelkit import blender_io as bio
from scripts.voxelkit.model import VoxelModel, VoxelPart

SHOTS = [
    {"id": "S00-01", "dur": 1.0, "cam": (0.9, -1.8, 0.9), "target": (0, 0, 0.35), "lens": 35},
    {"id": "S00-02", "dur": 1.0, "cam": (0.45, -1.7, 0.75), "target": (0, 0, 0.35), "lens": 45},
]


def build():
    palette = {"wood": "#9a6b3f", "glass": "#3f9a4a", "yellow": "#f2d437", "wall": "#8fb4d9", "cork": "#c9ccd2"}
    m = VoxelModel("example", palette, voxel_size=0.05, origin=(10, 10, 0))
    table = m.add_part(VoxelPart("table"))
    table.box(0, 19, 0, 19, 0, 1, "wood")                  # top 1.0 m x 1.0 m
    for x, y in ((0, 0), (18, 0), (0, 18), (18, 18)):
        table.box(x, x + 1, y, y + 1, -14, -1, "wood")      # legs
    bottle = m.add_part(VoxelPart("bottle"))
    bottle.cylinder((10, 10), 2, 2, 9, "glass")             # round body
    bottle.cylinder((10, 10), 2, 4, 6, "yellow")            # label
    bottle.cylinder((10, 10), 2, 10, 11, "glass", end_radius=0.5)   # shoulder (cone)
    bottle.cylinder((10, 10), 0.5, 12, 13, "glass")         # neck
    cork = m.add_part(VoxelPart("cork"))
    cork.cylinder((10, 10), 1, 14, 14, "cork")              # disc: jumps off
    wall = m.add_part(VoxelPart("wall"))
    wall.box(-10, 30, 24, 25, -14, 30, "wall")              # not in the colour of the burst

    plastic = bio.voxel_material()
    bio.build_static(m, "Example", plastic, skip_parts=("cork",))
    lid = bio.build_movable(m, "cork", "Example", plastic)

    h.sky()
    h.sun(source=(0.4, -0.6, 0.7))

    h.hop(lid, h.frame_at(1.1), h.frame_at(1.7), (0.3, -0.25, 0.1), height=0.35, spin=(6.28318, 0, 0))
    h.burst((0.02, 0.02, 0.72), h.frame_at(1.1), (1.0, 0.6, 0.0), count=25, size=0.03, speed=(0.8, 1.4), spread=0.25, floor=0.1)
    h.title_text("Trial run", (0.2, -0.45, 0.3), h.frame_at(1.4), size=0.08, color=(0.02, 0.02, 0.02), view_from=(0.45, -1.7, 0.75))
