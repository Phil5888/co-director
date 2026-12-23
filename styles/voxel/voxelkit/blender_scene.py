"""Voxel stage helpers for checking a character (inside Blender only). Camera and render set-up: scripts/renderkit.py."""

from __future__ import annotations

import bpy

from . import blender_io as bio
from ..renderkit import (add_camera, look_at, reset_scene, set_still_output, set_video_output,  # noqa: F401
                         setup_render)


def neutral_stage(target=(0, 0, 0.55), cam_loc=(2.1, -3.3, 1.25), lens=50, cam_target=(0, 0, 0.52)):
    """Neutral stage to check a character: floor, three area lights (aimed at target), camera."""
    scene = bpy.context.scene
    col = bio.get_collection("Stage")

    me = bpy.data.meshes.new("Ground")
    r = 6.0
    me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("Ground", me)
    col.objects.link(ground)
    gm, bsdf = bio.new_principled_material("GroundMat")
    bsdf.inputs["Base Color"].default_value = (0.32, 0.29, 0.25, 1)
    bsdf.inputs["Roughness"].default_value = 0.85
    me.materials.append(gm)

    def area(name, loc, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size, ld.color = energy, size, color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        look_at(lo, target)
        return lo

    area("Key", (-2.2, -2.6, 3.0), 320, 2.0, (1.0, 0.95, 0.88))
    area("Fill", (2.8, -1.8, 1.4), 120, 3.0, (0.85, 0.9, 1.0))
    area("Rim", (0.8, 3.0, 2.6), 300, 1.5, (1.0, 0.97, 0.92))

    scene.world = bio.new_world("World", (0.55, 0.6, 0.68), 0.35)

    cd = bpy.data.cameras.new("Camera")
    cd.lens = lens
    cam = bpy.data.objects.new("Camera", cd)
    cam.location = cam_loc
    col.objects.link(cam)
    look_at(cam, cam_target)
    scene.camera = cam
    return cam


def box_object(name, lo, hi, color=(0.25, 0.18, 0.12), collection=None):
    """Simple box (e.g. a branch to hang from on the stage)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    obj = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(obj)
    mat, bsdf = bio.new_principled_material(f"{name}Mat")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    me.materials.append(mat)
    return obj
