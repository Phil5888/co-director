"""Ready-made character, stage and tree of the voxel kit, in the format that all styles share (scripts/figure.py).

figure() builds a toy animal from cubes about 1 m tall; its face sits on a grid of half cubes, so that the four expressions stay
readable. assemble() turns own parts into a figure with the same joints, expressions and walk. stage() and tree() give a plain set;
an own set calls true_colours() and sky(). Colours are written "#rrggbb". Inside Blender only.
"""
import math
import random

import bpy

from scripts import scene_helpers as h
from scripts.figure import FACES, Figure

from . import blender_io as bio
from .model import VoxelModel, VoxelPart

SIZE = 0.036                                  # metres per cube of a figure


def rounded_box(part, x0, x1, y0, y1, z0, z1, color, cut=1):
    """Box without its edges and corners (`cut` cubes), limits inclusive."""
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                dx, dy, dz = min(x - x0, x1 - x), min(y - y0, y1 - y), min(z - z0, z1 - z)
                if sum(max(0, cut - d) for d in (dx, dy, dz)) <= cut:
                    part.set(x, y, z, color)


def draw(part, rows, x, z, y, colors):
    """Draws a small picture (list of text rows, top row first) on the front: x = left edge, z = lowest row."""
    for line, row in enumerate(reversed(rows)):
        for i, mark in enumerate(row):
            if mark in colors:
                part.set(x + i, y, z + line, colors[mark])


def _face(expression):
    """Eyes, brows and mouth of one expression, on the half grid (coordinates count in half cubes)."""
    part = VoxelPart(f"face_{expression}", scale=0.5)
    colors = {"#": "eye", "o": "white", "b": "brow", "m": "mouth", "t": "tongue"}
    eyes = {"neutral": [".##.", "#o##", "####", ".##."], "sad": [".##.", "#o##", "####", ".##."],
            "happy": [".##.", "#..#", "#..#", "...."], "surprised": [".###.", "#oo##", "#oo##", "#####", ".###."]}[expression]
    brow_left = {"neutral": ["bbbb"], "happy": [".bb.", "b..b"], "sad": ["...b", ".bb.", "b..."], "surprised": [".bbb.", "b...b"]}[expression]
    brow_right = [row[::-1] for row in brow_left]
    wide = 5 if expression == "surprised" else 4
    for side, brow in ((-1, brow_left), (1, brow_right)):
        x = side * 6 - wide // 2
        draw(part, eyes, x, 43, -11, colors)
        draw(part, brow, x, 51 if expression == "surprised" else 50 if expression == "happy" else 49, -11, colors)
    mouth, z = {"neutral": (["m....m", ".mmmm."], 35), "happy": (["mmmmmmmm", "mmmmmmmm", ".mmttmm.", "..mttm.."], 34),
                "sad": ([".mmmm.", "m....m"], 36), "surprised": ([".mm.", "mmmm", "mmmm", ".mm."], 34)}[expression]
    draw(part, mouth, -len(mouth[0]) // 2, z, -15, colors)
    return part


def figure(name, pos=(0, 0, 0), fur="#c08a50", light="#ecd7ac", blush="#e08a78", dark="#3a271f", scarf="#c0402f", ears="round"):
    """A toy animal about 1 m tall, facing the camera. `ears`: round, long or none; scarf=None leaves it off.
    Returns a Figure (scripts/figure.py)."""
    palette = {"fur": fur, "light": light, "blush": blush, "dark": dark, "eye": "#1f1512", "brow": dark, "white": "#ffffff",
               "mouth": "#7a2620", "tongue": "#e0706a", "scarf": scarf or fur}
    m = VoxelModel(name, palette, voxel_size=SIZE, jitter=0.035)
    m.no_jitter = {"eye", "brow", "white", "mouth", "tongue", "blush"}

    for part_name, x0 in (("leg_l", -4), ("leg_r", 1)):
        leg = m.add_part(VoxelPart(part_name))
        leg.box(x0, x0 + 2, -2, 1, 0, 6, "fur")
        leg.box(x0, x0 + 2, -3, 1, 0, 1, "fur")                        # foot
    body = m.add_part(VoxelPart("body"))
    rounded_box(body, -4, 3, -3, 2, 7, 15, "fur")
    body.paint("light", lambda x, y, z, c: y == -3 and -3 <= x <= 2 and 8 <= z <= 13)
    if scarf:
        for x in range(-5, 5):
            for y in range(-4, 4):
                if x in (-5, 4) or y in (-4, 3):
                    body.set(x, y, 15, "scarf")
        body.box(1, 2, -4, -4, 11, 14, "scarf")
    for part_name, x0 in (("arm_l", -6), ("arm_r", 4)):
        arm = m.add_part(VoxelPart(part_name))
        arm.box(x0, x0 + 1, -2, 1, 8, 14, "fur")

    head = m.add_part(VoxelPart("head"))
    rounded_box(head, -6, 5, -5, 4, 16, 27, "fur", cut=2)
    head.box(-3, 2, -7, -6, 17, 20, "light")                           # muzzle, clear in profile
    head.box(-1, 0, -8, -8, 20, 20, "dark")                            # nose
    for side in (-1, 1):
        for x in (4, 5):                                               # cheeks
            px = x if side > 0 else -1 - x
            head.paint_front(px, 19, "blush")
        if ears != "none":
            top = 33 if ears == "long" else 29
            lo, hi = (2, 4) if ears == "long" else (3, 6)
            a, b = (lo, hi) if side > 0 else (-1 - hi, -1 - lo)
            rounded_box(head, a, b, -2, 0, 27, top, "fur")
            head.box(a + 1, b - 1, -2, -2, 27, top - 1, "blush")
    faces = {e: _face(e) for e in FACES}
    pivots = {"body": (0, 0, 7), "head": (0, 0, 16), "leg_l": (-2.5, 0, 7), "leg_r": (2.5, 0, 7), "arm_l": (-5, 0, 14.5),
              "arm_r": (5, 0, 14.5)}
    return assemble(name, m, faces, pivots, pos=pos)


def assemble(name, model, faces, pivots, pos=(0, 0, 0), parents=None, face_material=None):
    """Makes a Figure (scripts/figure.py) out of own voxel parts, for a robot, an alien, a person …

    model: VoxelModel with the parts body, head, arm_l, arm_r, leg_l, leg_r, drawn facing the camera (-y), soles at z = 0.
    faces: expression → VoxelPart (not yet added to the model) for neutral, happy, sad, surprised, drawn with draw() on a part
    with scale=0.5 (coordinates in half cubes), one half cube in front of the head: head front at y = -5 → y = -11.
    pivots: joint of each of the six parts in cubes; the legs turn around theirs, so its height is the leg length.
    parents: which part hangs on which (default: head and arms on the body). face_material: e.g. a glowing one for a screen.
    """
    for expression in FACES:
        model.add_part(faces[expression])
    col = bio.get_collection(name)
    plastic = bio.voxel_material()
    root = bpy.data.objects.new(name, None)
    root.location = pos
    col.objects.link(root)
    parents = {"head": "body", "arm_l": "body", "arm_r": "body"} if parents is None else parents
    joints = {}
    for part_name in ("body", "head", "leg_l", "leg_r", "arm_l", "arm_r"):
        up = parents.get(part_name)
        joints[part_name] = bio.build_pivot_object(
            model, part_name, model.to_world(pivots[part_name]), plastic, col,
            parent=joints[up] if up else root, parent_pivot=model.to_world(pivots[up]) if up else (0, 0, 0))
    shown = {e: [bio.build_pivot_object(model, faces[e].name, model.to_world(pivots["head"]), face_material or plastic, col,
                                        parent=joints["head"], parent_pivot=model.to_world(pivots["head"]))] for e in FACES}
    return Figure(root, joints, shown, leg=pivots["leg_l"][2] * model.voxel_size)


# ---------------------------------------------------------------------------- Set
# Light per mood: colour of the sky in the picture, ground, grass, far hills; soft light from all sides (colour, strength);
# sun or moon (colour, strength, direction). In daylight a face turned to the viewer gets the light of about 1, so that it shows its
# colour as written; evening and night tint and darken on purpose.
MOODS = {
    "day": ("#aed8fa", "#8cbc5a", "#74a84a", "#96c28a", ("#e6eeff", 0.55), ("#fff4e6", 2.6), (-0.55, -0.7, 0.75)),
    "evening": ("#f4b48a", "#8a9458", "#74804a", "#98888e", ("#e8c4cc", 0.45), ("#ffb878", 2.6), (-0.8, -0.5, 0.35)),
    "night": ("#2a3a66", "#3c5a58", "#33504e", "#35496a", ("#7488c8", 0.55), ("#a8c0ff", 1.2), (-0.5, -0.6, 0.7)),
}


def true_colours():
    """Shows colours as written ("#rrggbb"), without the film curve that darkens and greys them. stage() calls it; call it in
    a scene with its own set."""
    view = bpy.context.scene.view_settings
    view.view_transform, view.look, view.exposure = "Standard", "None", 0.0


def sky(color, light="#e6eeff", strength=0.55):
    """Sky that shows exactly `color` in the picture and gives soft light of its own colour `light` from all sides."""
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    shown = nodes["Background"]
    shown.inputs["Color"].default_value = (*h.linear(color), 1)
    shown.inputs["Strength"].default_value = 1.0
    ambient = nodes.new("ShaderNodeBackground")
    ambient.inputs["Color"].default_value = (*h.linear(light), 1)
    ambient.inputs["Strength"].default_value = strength
    path, mix = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader")
    links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(ambient.outputs["Background"], mix.inputs[1])
    links.new(shown.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], nodes["World Output"].inputs["Surface"])
    bpy.context.scene.world = world
    return world


def _build(model, part_name, collection, at=(0, 0, 0)):
    objs = bio.build_static(model, collection, bio.voxel_material("VoxelMatte", 1.0, 0.0, 0.05))
    objs[part_name].location = at
    return objs[part_name]


def stage(mood="day"):
    """Meadow of flat cubes with a few tufts, stepped hills far back, sky and one soft sun."""
    sky_color, ground, tuft, hill, ambient, sun, source = MOODS[mood]
    true_colours()
    rnd = random.Random(4)
    meadow = VoxelModel("meadow", {"ground": ground}, voxel_size=0.1, jitter=0.02)
    floor = meadow.add_part(VoxelPart("floor"))
    floor.box(-60, 59, -40, 69, -1, -1, "ground")
    _build(meadow, "floor", "Set")
    grass = VoxelModel("grass", {"tuft": tuft}, voxel_size=0.03, jitter=0.05)
    tufts = grass.add_part(VoxelPart("tufts"))
    for _ in range(90):                                                 # the walking line stays free
        x, y = rnd.randint(-90, 90), rnd.choice((rnd.randint(-30, -14), rnd.randint(14, 110)))
        for dx, height in ((-1, 0), (0, 2), (1, 1)):
            tufts.box(x + dx, x + dx, y, y, 0, height, "tuft")
    _build(grass, "tufts", "Set")
    far = VoxelModel("hills", {"hill": hill}, voxel_size=0.25, jitter=0.02)
    hills = far.add_part(VoxelPart("hills"))
    for x in range(-32, 32):
        top = max(0, int(2.2 + 1.3 * math.sin(x * 0.28) + 0.7 * math.sin(x * 0.11 + 2)))
        hills.box(x, x, 22, 23, 0, top, "hill")
    _build(far, "hills", "Set")
    sky(sky_color, *ambient)
    h.sun(source=source, strength=sun[1], color=sun[0], softness=9)


def tree(pos, size=1.0, leaves="#4f8a46", trunk="#7a4e33"):
    """A tree from cubes, about 1.2 m tall at size 1."""
    m = VoxelModel("tree", {"leaves": leaves, "trunk": trunk}, voxel_size=0.06 * size, jitter=0.05, seed=5)
    wood = m.add_part(VoxelPart("tree"))
    wood.box(-1, 0, -1, 0, 0, 9, "trunk")
    wood.blob((0, 0, 13), (6, 5, 5.5), "leaves", power=2.4)
    wood.blob((-3, -0.5, 10.5), (3.5, 3, 3), "leaves", power=2.4)
    wood.blob((3.5, 0, 11), (3.5, 3, 3), "leaves", power=2.4)
    return _build(m, "tree", "Set", at=pos)
