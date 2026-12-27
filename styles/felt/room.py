"""Felt interior (runs in Blender): a room with light, furniture and a few things for the table.

    room.room("day", window=(-0.7, 1.05))                      # back wall, side walls, floor, light; the camera looks in from the front (-y)
    room.table((0, 0, 0))                                      # top at 0.36 m, right for characters of 0.5 to 1 m
    pie = room.cake((0.1, 0, 0.36))
    berry = room.cherry(); berry.parent, berry.location = pie, (0, 0, pie["top"])
Everything returns an empty at its foot (cherry: at its middle) that can be moved, turned, scaled and keyed. Own things: build them around (0, 0, 0) with
parent=fk.empty(name, pos), because fk.lathe and fk.soft_box write their place into the mesh. Characters: cast.py.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

from scripts import feltkit as fk
from scripts import scene_helpers as h

CREAM, SPONGE, WOOD, PALE = "#fbf1de", "#d9a25c", "#c98d52", "#f3ead6"
# sky colour and strength, sun colour and strength, sun from, view through the window and its glow, glow of the hill, exposure
MOODS = {
    "day": ("#fff1dd", 0.62, "#ffe2c2", 6.4, (-0.55, -0.75, 0.75), "#cfe6ee", 0.75, 0.35, 0.35),
    "evening": ("#ffdcc0", 0.50, "#ffc490", 5.0, (-0.75, -0.65, 0.45), "#f0a878", 0.70, 0.15, 0.45),
    "night": ("#8f9cc4", 0.34, "#b8c6ff", 1.5, (-0.45, -0.70, 0.75), "#26345a", 0.55, 0.04, 0.45),
}


def _wool(o, count, color, length=0.014, lift=0.4, radius=0.0005, seed=1):
    return fk.fibres(o, count, color if callable(color) else fk.flat(color), length=length, lift=lift, radius=radius, seed=seed)


def _knob(at, parent, color="#e8c27a"):
    fk.mesh_object("Knob", *fk.ellipsoid(at, (0.016,) * 3, seg=16, rings=10), fk.flat(color), parent)


# ---------------------------------------------------------------------------- Room
def room(mood="day", width=5.2, back=1.5, front=-1.8, height=2.5, wall="#9cc0b4", panel="#ece0c6", floor="#b98a5c", window=(-0.7, 1.05), curtains="#ecc062"):
    """Floor of felt boards, back wall with panelling, side walls, and the light: "day", "evening" or "night" (add an h.lamp for a lit room at night).
    `back` and `front` = y of the back wall and of the front edge of the floor. window = (x, z) of its middle, or None. The front is open."""
    sky, sky_strength, sun, sun_strength, source, view, view_glow, hill_glow, exposure = MOODS[mood]
    g, rng = fk.empty("Room", (0, 0, 0)), np.random.default_rng(4)
    boards = max(1, round(width / 0.24))
    step, deep = width / boards, back - front
    for i in range(boards):
        tone = rng.uniform(0.88, 1.08)
        fk.soft_box("Board", (-width / 2 + (i + 0.5) * step, (back + front) / 2, -0.02), (step - 0.006, deep, 0.04), tuple(min(1, c * tone) for c in h.linear(floor)),
                    bevel=0.008, parent=g)
    fk.soft_box("UnderFloor", (0, (back + front) / 2, -0.06), (width, deep, 0.03), "#5a3d28", bevel=0.005, parent=g)          # dark gaps between the boards
    fk.soft_box("Wall", (0, back + 0.05, height / 2), (width + 0.2, 0.10, height), wall, bevel=0.01, parent=g)
    for sx in (-1, 1):
        fk.soft_box("SideWall", (sx * (width / 2 + 0.05), (back + front) / 2, height / 2), (0.10, deep, height), wall, bevel=0.01, parent=g)
    fk.soft_box("Panel", (0, back - 0.02, 0.28), (width, 0.04, 0.56), panel, bevel=0.01, parent=g)
    fk.soft_box("Rail", (0, back - 0.03, 0.58), (width, 0.05, 0.04), WOOD, bevel=0.012, parent=g)
    if window:
        _window(window, back, view, view_glow, hill_glow, curtains, g)
    h.sky(color=sky, strength=sky_strength)
    h.sun(source=source, strength=sun_strength, color=sun, softness=22)
    scene = bpy.context.scene
    scene.view_settings.exposure = exposure                  # felt swallows light: cream and white need this to look white
    scene.eevee.taa_render_samples = 32                      # half the time of 64, no visible difference in felt
    return g


def _window(at, y, view, view_glow, hill_glow, curtains, g, w=0.66, high=0.62):
    x, z = at
    pane = [(x + sx * w / 2, y - 0.002, z + sz * high / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    fk.mesh_object("View", pane, [(0, 1, 2, 3)], fk.flat("#ffffff"), g, h.material("View", view, view_glow))
    hill = [(x - w / 2 + w * i / 24, y - 0.004, z - high / 2 + high * k * (0.22 + 0.16 * math.sin(i / 24 * 3.6))) for i in range(25) for k in (0, 1)]
    fk.mesh_object("Hill", hill, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(24)], fk.flat("#ffffff"), g, h.material("Hill", "#8fae6a", hill_glow))
    for cx, cz, sx, sz in ((x, z - high / 2, w + 0.08, 0.05), (x, z + high / 2, w + 0.08, 0.05), (x - w / 2, z, 0.05, high), (x + w / 2, z, 0.05, high),
                           (x, z, 0.026, high), (x, z + 0.05, w, 0.026)):
        fk.soft_box("Frame", (cx, y - 0.025, cz), (sx, 0.05, sz), "#f6efdf", bevel=0.010, parent=g)
    if not curtains:
        return
    n, m = 40, 7
    for side in (-1, 1):
        verts = [(x + side * w / 2 + (i / n - 0.5) * 0.24 * (0.80 + 0.20 * j / 6), y - 0.072 + 0.016 * math.sin(i / n * 10 * math.pi), z - 0.34 + 0.71 * j / 6)
                 for i in range(n + 1) for j in range(m)]
        fk.mesh_object("Curtain", verts, [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)], fk.flat(curtains), g)
    fk.mesh_object("Rod", *fk.tube([(x - 0.52, y - 0.075, z + 0.38), (x + 0.52, y - 0.075, z + 0.38)], [0.012] * 2, seg=12), fk.flat("#9a6238"), g)


def bunting(start, end, sag=0.12, flags=11, colors=("#ecc062", "#f6efdf", "#6f93b5", "#7d9b5a")):
    """A string of small felt flags between two points, flat against a wall behind it."""
    g, a, b = fk.empty("Bunting", start), Vector((0, 0, 0)), Vector(end) - Vector(start)
    line = [a.lerp(b, u) - Vector((0, 0, sag * 4 * u * (1 - u))) for u in (i / (2 * flags + 2) for i in range(2 * flags + 3))]
    fk.mesh_object("String", *fk.tube(line, [0.005] * len(line), seg=6), fk.flat("#f6efdf"), g)
    for i in range(flags):
        p, color = line[2 * i + 2], colors[i % len(colors)]
        o = fk.mesh_object("Flag", [p + Vector(d) for d in ((-0.07, -0.008, 0), (0.07, -0.008, 0), (0, -0.014, -0.15))], [(0, 1, 2)], fk.flat(color), g)
        o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.008
        _wool(o, 900, color, length=0.012)
    return g


# ---------------------------------------------------------------------------- Furniture
def _doors(g, width, y, low, high, color):
    count = max(1, round(width / 0.46))
    for i in range(count):
        x, w = -width / 2 + width * (i + 0.5) / count, width / count - 0.04
        fk.soft_box("Door", (x, y, (low + high) / 2), (w, 0.022, high - low), color, bevel=0.010, parent=g)
        _knob((x + w * 0.36, y - 0.022, low + (high - low) * 0.6), g)


def table(pos=(0, 0, 0), size=(1.5, 0.5, 0.36), wood=WOOD, body="#7fa3b0", doors="#93b7c3", runner=None):
    """A table, top at size[2]. With `body` it is closed like a kitchen counter, so that somebody can hide behind it; body=None gives four legs.
    runner = colour of a cloth over the middle that hangs down in front."""
    w, d, top = size
    g = fk.empty("Table", pos)
    fk.soft_box("TableTop", (0, 0, top - 0.022), (w, d, 0.044), wood, bevel=0.016, parent=g)
    if body:
        fk.soft_box("TableBody", (0, 0.01, (top - 0.044) / 2), (w - 0.12, d - 0.10, top - 0.044), body, bevel=0.012, parent=g)
        _doors(g, w - 0.12, 0.01 - (d - 0.10) / 2 - 0.005, 0.03, top - 0.08, doors)
    else:
        for sx in (-1, 1):
            for sy in (-1, 1):
                fk.lathe("TableLeg", (sx * (w / 2 - 0.07), sy * (d / 2 - 0.07), 0), [(0.022, 0), (0.030, top * 0.5), (0.034, top - 0.04)], wood, seg=20, parent=g)
    if runner:
        n, wide, m = 60, w * 0.42, 6
        verts = []
        for i in range(n + 1):
            drop = 0.10 + 0.022 * abs(math.sin(math.pi * 5 * i / n))
            verts += [(-wide / 2 + wide * i / n, y - d / 2, z + top) for y, z in ((d - 0.03, 0.003), (0.15, 0.003), (-0.005, 0.003), (-0.024, -0.004), (-0.027, -0.02), (-0.027, -drop))]
        o = fk.mesh_object("Runner", verts, [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)], fk.flat(runner), g)
        o.modifiers.new("Thick", "SOLIDIFY").thickness = 0.006
        _wool(o, 7000, runner, length=0.012)
    return g


def cupboard(pos=(0, 1.32, 0), size=(2.0, 0.36, 0.47), body="#7fa3b0", doors="#93b7c3", wood=WOOD):
    """A low cupboard for the back wall, top at size[2]."""
    w, d, top = size
    g = fk.empty("Cupboard", pos)
    fk.soft_box("CupboardBody", (0, 0.01, (top - 0.03) / 2), (w, d - 0.02, top - 0.03), body, bevel=0.012, parent=g)
    fk.soft_box("CupboardTop", (0, 0, top - 0.017), (w + 0.08, d + 0.03, 0.034), wood, bevel=0.012, parent=g)
    _doors(g, w - 0.08, -d / 2 + 0.01, 0.05, top - 0.08, doors)
    return g


def shelf(pos=(0.3, 1.41, 0.98), width=0.9, wood=WOOD):
    """A board on the wall; things stand on it at the height of `pos`."""
    g = fk.empty("Shelf", pos)
    fk.soft_box("ShelfBoard", (0, 0, -0.016), (width, 0.18, 0.032), wood, bevel=0.010, parent=g)
    for sx in (-1, 1):
        fk.soft_box("Bracket", (sx * width * 0.36, 0.04, -0.066), (0.03, 0.10, 0.07), wood, bevel=0.010, parent=g)
    return g


def oven(pos=(1.4, 1.29, 0), body="#e9dcc0", door_open=False, watts=5):
    """An oven with a stovepipe, plate at 0.76 m; door_open lets the warm glow out. Returns the empty."""
    g = fk.empty("Oven", pos)
    fk.soft_box("OvenFoot", (0, 0, 0.11), (0.74, 0.40, 0.22), body, bevel=0.016, parent=g)
    fk.soft_box("OvenTop", (0, 0, 0.675), (0.74, 0.40, 0.17), body, bevel=0.016, parent=g)
    for sx in (-1, 1):
        fk.soft_box("OvenSide", (sx * 0.32, 0, 0.40), (0.10, 0.40, 0.42), body, bevel=0.016, parent=g)
        for x in (0.10, 0.22):
            dial = fk.lathe("Dial", (0, 0, 0), [(0.026, 0), (0.026, 0.016), (0.018, 0.022), (0.002, 0.023)], "#6f93b5", parent=g)
            dial.location, dial.rotation_euler = (sx * x, -0.198, 0.68), (math.pi / 2, 0, 0)
    fk.soft_box("OvenGlow", (0, 0.17, 0.40), (0.60, 0.04, 0.40), "#3a2a24", parent=g, material=h.material("Embers", "#b4531a", 0.45))
    if door_open:
        fk.soft_box("OvenDoor", (0, -0.34, 0.215), (0.54, 0.30, 0.024), "#d8c8a6", bevel=0.010, parent=g)
        h.lamp((0, -0.09, 0.46), watts=watts, color="#ffab5e", size=0.22).parent = g
    else:
        fk.soft_box("OvenDoor", (0, -0.195, 0.405), (0.56, 0.024, 0.39), "#d8c8a6", bevel=0.010, parent=g)
        fk.soft_box("OvenPane", (0, -0.206, 0.39), (0.34, 0.012, 0.18), "#3a2a24", bevel=0.005, parent=g, material=h.material("Pane", "#8a4320", 0.25))
        fk.mesh_object("OvenHandle", *fk.tube([(-0.18, -0.225, 0.525), (0.18, -0.225, 0.525)], [0.012] * 2, seg=12), fk.flat("#8a959a"), g)
    fk.soft_box("Stovepipe", (0.18, 0.05, 1.6), (0.13, 0.13, 1.7), "#8a959a", bevel=0.03, parent=g)
    return g


# ---------------------------------------------------------------------------- Things
def jar(pos, radius=0.055, height=0.13, color="#e2b24c", lid=WOOD):
    g, r = fk.empty("Jar", pos), radius
    o = fk.lathe("JarBody", (0, 0, 0), [(r * 0.85, 0), (r, height * 0.1), (r, height * 0.75), (r * 0.75, height * 0.92), (r * 0.72, height)], color, parent=g)
    _wool(o, 1500, color, length=0.010)
    fk.lathe("JarLid", (0, 0, height), [(r * 0.85, 0), (r * 0.88, 0.012), (r * 0.8, 0.024), (0.002, 0.028)], lid, parent=g)
    return g


def bowl(pos, radius=0.108, color="#efe3c8"):
    """A bowl; its inside begins at about a third of its height (0.74 x radius)."""
    g, r = fk.empty("Bowl", pos), radius
    fk.lathe("BowlBody", (0, 0, 0), [(r * a, r * b) for a, b in ((0.42, 0), (0.51, 0.07), (0.79, 0.32), (0.97, 0.69), (1.0, 0.74), (0.91, 0.72), (0.65, 0.42), (0.02, 0.28))], color, parent=g)
    return g


def plate(pos, radius=0.16, color="#8fb7c6"):
    """A plate; things stand on it 0.013 m above `pos`."""
    g, r = fk.empty("Plate", pos), radius
    fk.lathe("PlateBody", (0, 0, 0), [(r * 0.55, 0), (r * 0.6, 0.006), (r * 0.95, 0.012), (r, 0.018), (r * 0.94, 0.019), (r * 0.5, 0.013), (0.002, 0.013)], color, parent=g)
    return g


def cherry(pos=(0, 0, 0), radius=0.034, color="#c4121d"):
    """A cherry with its stalk; `pos` = its middle."""
    g, r = fk.empty("Cherry", pos), radius
    o = fk.mesh_object("CherryBody", *fk.ellipsoid((0, 0, 0), (r, r, r * 0.94), seg=28, rings=16), fk.flat(color), g)
    _wool(o, 1100, color, length=0.010, radius=0.0004, seed=5)
    stalk = [(0, 0, r * 0.8), (r * 0.12, 0, r * 1.5), (r * 0.4, 0, r * 2.2), (r * 0.9, 0, r * 2.7)]
    fk.mesh_object("CherryStalk", *fk.tube(stalk, [r * 0.12, r * 0.11, r * 0.11, r * 0.15], seg=8), fk.flat("#5d7a34"), g)
    return g


def cake(pos, radius=0.15, height=0.13, icing=CREAM, sponge=SPONGE, dots="#fff8ea", blobs=9):
    """A cake of two layers with icing and a ring of cream; icing=None: plain, fresh from the oven. The empty's value ["top"] is the height at which
    a cherry (radius 0.034) sits in the middle."""
    g, r, z = fk.empty("Cake", pos), radius, height
    if icing is None:
        crust = lambda p, _n: fk.mix("#f3d9a0", "#dba765", (p[:, 2] / z - 0.6) * 3)                                        # noqa: E731
        o = fk.lathe("Sponge", (0, 0, 0), [(r * a, z * b) for a, b in ((0.90, 0), (0.98, 0.15), (1, 0.7), (0.93, 0.92), (0.6, 1.04), (0.01, 1.08))], crust, parent=g)
        _wool(o, 5000, crust)
        g["top"] = z * 1.08 + 0.03
        return g
    drip = lambda a, i: (0, -z * 0.16 * max(0.0, math.sin(a * 9) + 0.4 * math.sin(a * 5 + 1)) if i < 2 else 0)              # noqa: E731
    for label, profile, color, count, wave in (
            ("Sponge", ((0.96, 0), (1, 0.05), (1, 0.32), (0.97, 0.36)), sponge, 5000, None),
            ("Filling", ((0.95, 0.33), (1.03, 0.37), (1.03, 0.45), (0.95, 0.49)), icing, 2500, None),
            ("Sponge", ((0.97, 0.46), (1, 0.50), (1, 0.80), (0.97, 0.84)), sponge, 5000, None),
            ("Icing", ((1.01, 0.80), (1.05, 0.80), (1.06, 0.92), (1.0, 1.0), (0.6, 1.02), (0.01, 1.02)), icing, 9000, drip)):
        o = fk.lathe(label, (0, 0, 0), [(r * a, z * b) for a, b in profile], color, seg=96, parent=g, wave=wave)
        _wool(o, int(count * r / 0.15), color, seed=3)
    b, shapes = r * 0.17, []
    for i in range(blobs):
        a = 2 * math.pi * (i + 0.5) / blobs
        x, y, up = r * 0.80 * math.cos(a), r * 0.80 * math.sin(a), z * 1.02 + b * 0.5
        shapes += [fk.ellipsoid((x, y, up), (b, b, b * 0.85), seg=16, rings=10), fk.ellipsoid((x, y, up + b * 0.8), (b * 0.5, b * 0.5, b * 0.7), seg=12, rings=8)]
    shapes.append(fk.ellipsoid((0, 0, z * 1.02 + b * 0.15), (b * 1.7, b * 1.7, b * 0.6), seg=20, rings=10))
    _wool(fk.mesh_object("Cream", *fk.joined(shapes), fk.flat(dots), g), int(6000 * r / 0.15), dots, length=0.009, radius=0.0004)
    g["top"] = z * 1.02 + b * 0.7 + 0.026
    return g
