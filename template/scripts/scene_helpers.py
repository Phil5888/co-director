"""Film-free helpers for light and sky, movement, bursts and text in the picture (run in Blender, independent of the style).

In a scene file:   from scripts import scene_helpers as h
Example with all helpers: scripts/scenes/final/s00.py. Character animation does not belong here (it is film-specific).
Times are frames: h.frame_at(1.5) = frame at second 1.5. Frame 1 is the start of the scene.

Blender 5: `action.fcurves` no longer exists; always get curves through h.iter_fcurves(obj).
"""
import random

import bpy
from mathutils import Vector

FPS = 24


def linear(color):
    """A colour as written everywhere in the style kits: "#rrggbb" as it looks on screen. Returns the linear (r, g, b) Blender
    computes with; a tuple is taken to be linear already."""
    if not isinstance(color, str):
        return tuple(color)
    c = color.lstrip("#")
    if len(c) != 6:
        raise ValueError(f"colour must look like #rrggbb, not {color!r}")
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)))


def frame_at(second, fps=FPS):
    return 1 + round(second * fps)


def iter_fcurves(obj):
    """All F-curves of an object (Blender 4 and 5)."""
    ad = obj.animation_data
    action = ad.action if ad else None
    if action is None:
        return []
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    return [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


def _linear(obj):
    for fc in iter_fcurves(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def sky(color=(0.7, 0.8, 0.95), strength=0.6):
    """Background and soft light from all sides. Day: default; evening: (0.9, 0.55, 0.35), 0.4; night: (0.05, 0.08, 0.2), 0.5."""
    w = bpy.data.worlds.new("Sky")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*linear(color), 1)
    bg.inputs["Strength"].default_value = strength
    bpy.context.scene.world = w
    return w


def _light(kind, name, strength, color):
    data = bpy.data.lights.new(name, kind)
    data.energy = strength
    data.color = linear(color)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def sun(source=(0.4, -0.6, 0.7), strength=3.0, color=(1.0, 0.95, 0.85), softness=10.0):
    """Sun or moon. `source` = direction the light comes from (x right, -y from the front, z up); `softness` in degrees (shadow edge)."""
    obj = _light("SUN", "Sun", strength, color)
    obj.rotation_euler = Vector(source).to_track_quat("Z", "Y").to_euler()
    obj.data.angle = softness * 3.14159 / 180
    return obj


def lamp(pos, watts=20.0, color=(1.0, 0.75, 0.45), size=0.3):
    """Soft round lamp at a place (room light, lantern); larger = softer shadows."""
    obj = _light("POINT", "Lamp", watts, color)
    obj.location = pos
    obj.data.shadow_soft_size = size
    return obj


def path_keys(obj, points):
    """Path from key points: [(frame, (x, y, z)), (frame, (x, y, z), (rx, ry, rz)), …], rotation in radians, eased."""
    for p in points:
        obj.location = p[1]
        obj.keyframe_insert("location", frame=p[0])
        if len(p) > 2:
            obj.rotation_euler = p[2]
            obj.keyframe_insert("rotation_euler", frame=p[0])


def hop(obj, start, end, to, height=0.3, spin=(0, 0, 0), source=None):
    """Jump in an arc from `source` (default: current position) to `to`; `height` above the straight line, `spin` is added."""
    a, b = Vector(source if source is not None else obj.location), Vector(to)
    r = Vector(obj.rotation_euler)
    n = max(1, end - start)
    for f in range(start, end + 1):
        t = (f - start) / n
        obj.location = a.lerp(b, t) + Vector((0, 0, height * 4 * t * (1 - t)))
        obj.rotation_euler = tuple(r + Vector(spin) * t)
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)
    _linear(obj)


def material(name, color, glow=0.0):
    """Simple material; color = (r, g, b) from 0 to 1."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    color = linear(color)
    b.inputs["Base Color"].default_value = (*color, 1)
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = glow
    return m


def burst(origin, start, color, count=40, size=0.03, speed=(2.0, 3.0), spread=0.5, floor=0.0,
          duration=None, gravity=6.0, glow=0.3, seed=1, fps=FPS, name="Burst"):
    """Burst of small cubes: they fly up one after another from frame `start`, fall and vanish at the floor."""
    rng = random.Random(seed)
    mat = material(name, color, glow)
    parts = []
    for i in range(count):
        bpy.ops.mesh.primitive_cube_add(size=size * rng.uniform(0.7, 1.3))
        d = bpy.context.object
        d.name = f"{name}{i:02d}"
        d.data.materials.append(mat)
        f0 = start + int(i * 0.5)
        v = Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), rng.uniform(*speed)))
        d.scale = (0, 0, 0)
        d.keyframe_insert("scale", frame=1)
        d.keyframe_insert("scale", frame=f0 - 1)
        f, t = f0, 0.0
        while True:
            z = origin[2] + v.z * t - 0.5 * gravity * t * t
            if z < floor or (duration and f > start + duration):
                break
            d.location = (origin[0] + v.x * t, origin[1] + v.y * t, z)
            d.scale = (1, 1, 1)
            d.keyframe_insert("location", frame=f)
            d.keyframe_insert("scale", frame=f)
            f, t = f + 2, t + 2 / fps
        d.scale = (0, 0, 0)
        d.keyframe_insert("scale", frame=f)
        _linear(d)
        parts.append(d)
    return parts


def title_text(text, pos, first, last=None, size=0.15, color=(1, 1, 1), view_from=None, glow=0.0):
    """Text in space, visible from frame `first` to `last` (default: end of the scene). `view_from` = camera position it faces
    (default: the camera looks towards the back, +y)."""
    bpy.ops.object.text_add(location=pos)
    t = bpy.context.object
    t.data.body = text
    t.data.size = size
    t.data.align_x = t.data.align_y = "CENTER"
    direction = Vector(view_from) - Vector(pos) if view_from else Vector((0, -1, 0))
    t.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    t.data.materials.append(material("Text", color, glow))
    for frame, hidden in ((1, first > 1), (first, False)) + (((last + 1, True),) if last else ()):
        t.hide_render = t.hide_viewport = hidden
        t.keyframe_insert("hide_render", frame=frame)
        t.keyframe_insert("hide_viewport", frame=frame)
    return t
