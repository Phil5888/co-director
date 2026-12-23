"""Example scene S00 (trial run for build.py; not needed for the film and may be deleted).

Shows the two things every scene needs: SHOTS and build(). A table and a ball that hops, plus light, sky and text, built with plain
bpy and the helpers from scripts/scene_helpers.py. With the voxel style this file is replaced by the voxel example.
Trial run:  cd ~/repos/<FILM> && ./film stills S00
"""
import bpy

from scripts import scene_helpers as h

SHOTS = [
    {"id": "S00-01", "dur": 1.0, "cam": (0.9, -1.8, 0.9), "target": (0, 0, 0.35), "lens": 35},
    {"id": "S00-02", "dur": 1.0, "cam": (0.45, -1.7, 0.75), "target": (0, 0, 0.35), "lens": 45},
]


def build():
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.05))
    table = bpy.context.object
    table.scale = (1.0, 1.0, 0.1)
    table.data.materials.append(h.material("Wood", (0.32, 0.17, 0.07)))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.15, location=(-0.2, 0, 0.15))
    ball = bpy.context.object
    ball.data.materials.append(h.material("Red", (0.6, 0.05, 0.03)))

    h.sky()
    h.sun(source=(0.4, -0.6, 0.7))

    h.hop(ball, h.frame_at(1.1), h.frame_at(1.7), (0.25, -0.1, 0.15), height=0.4)
    h.title_text("Trial run", (0.0, -0.45, 0.6), h.frame_at(1.4), size=0.1, color=(0.02, 0.02, 0.02), view_from=(0.45, -1.7, 0.75))
