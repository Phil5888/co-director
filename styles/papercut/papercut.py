"""Paper-cut kit: flat sheets of paper with joints (runs in Blender).

The picture plane is x (right) / z (up); the camera looks towards +y. Sheets lie one behind the other in y.
Outlines are lists of points (x, z) in metres, clockwise or not; (x, z, 0) marks a sharp corner, all others are rounded.
Colours are written "#rrggbb" as they look on screen. The kit's characters share the format of all styles (scripts/figure.py):
figure() below, stage() and tree() for the set.
"""
import math
import random

import bpy

from scripts import scene_helpers as h
from scripts.figure import Figure

THICKNESS = 0.0015        # half the paper thickness
GAP = 0.008               # distance between two layers of one figure (gives the small cast shadow)


def paper(name, color, grain=0.12):
    """Matt paper with a fine fibre grain."""
    color = h.linear(color)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 45.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    lo, hi = 1 - grain, 1 + grain
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.7
    ramp.color_ramp.elements[0].color = (*[c * lo for c in color], 1)
    ramp.color_ramp.elements[1].color = (*[c * hi for c in color], 1)
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def rounded(points, steps=8):
    """Closed Catmull-Rom curve through the points; corners marked with a third value 0 stay sharp."""
    n, out = len(points), []
    for i in range(n):
        p0, p1, p2, p3 = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        if len(p1) > 2:
            p0 = p1
        if len(p2) > 2:
            p3 = p2
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    return out


def sheet(name, outline, mat, layer=0, pivot=(0, 0), holes=(), parent=None):
    """One sheet of paper that turns around `pivot`. `layer`: higher = closer to the camera. `holes` = cut-outs."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", THICKNESS
    for pts in (outline, *holes):
        line = rounded(pts)
        sp = cu.splines.new("POLY")
        sp.points.add(len(line) - 1)
        for p, (x, z) in zip(sp.points, line):
            p.co = (x - pivot[0], z - pivot[1], 0, 1)
        sp.use_cyclic_u = True
    cu.materials.append(mat)
    # the drawing (x, y) is stood upright once in the mesh, so that joints turn around the y axis only
    tmp = bpy.data.objects.new(name, cu)
    me = bpy.data.meshes.new_from_object(tmp)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    for v in me.vertices:
        v.co = (v.co.x, -v.co.z, v.co.y)
    ob = bpy.data.objects.new(name, me)
    ob["pivot"], ob["layer"] = pivot, layer
    if parent:
        q = parent["pivot"]
        ob.parent = parent
        ob.location = (pivot[0] - q[0], -(layer - parent["layer"]) * GAP, pivot[1] - q[1])
    else:
        ob.location = (pivot[0], -layer * GAP, pivot[1])
    bpy.context.scene.collection.objects.link(ob)
    return ob


def turn(ob, degrees):
    """Turns a sheet in the picture plane; positive = clockwise as seen by the camera."""
    ob.rotation_euler = (0, math.radians(degrees), 0)


def _fade_material(name, color, strength, shape):
    """Glowing material that fades out: shape 'disc' = from the centre outwards, 'fog' = from bottom to top."""
    color = h.linear(color)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    out, mix, clear, emit = (new(f"ShaderNode{k}") for k in ("OutputMaterial", "MixShader", "BsdfTransparent", "Emission"))
    emit.inputs["Color"].default_value = (*color, 1)
    uv, ramp = new("ShaderNodeTexCoord"), new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR" if shape == "disc" else "EASE"
    if shape == "disc":
        ln = new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        link(uv.outputs["UV"], ln.inputs[0])
        link(ln.outputs["Value"], ramp.inputs["Fac"])
    else:
        sep = new("ShaderNodeSeparateXYZ")
        link(uv.outputs["UV"], sep.inputs[0])
        link(sep.outputs["Y"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color = (strength,) * 3 + (1,)
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    if shape == "disc":                          # bright centre, long soft edge, exactly zero at the rim
        ramp.color_ramp.elements[1].position = .98
        for t in (.08, .17, .27, .38, .50, .63, .76, .88):
            ramp.color_ramp.elements.new(t).color = (strength * (1 - t / .98) ** 2.2,) * 3 + (1,)
    gain = new("ShaderNodeMath")                     # overall strength, can be animated (see gain_key)
    gain.name, gain.operation, gain.use_clamp = "Gain", "MULTIPLY", True
    gain.inputs[1].default_value = 1.0
    link(ramp.outputs["Color"], gain.inputs[0])
    if shape == "fog":                               # drifting patches
        pos, move, noise = new("ShaderNodeTexCoord"), new("ShaderNodeMapping"), new("ShaderNodeTexNoise")
        move.name = "Drift"
        move.inputs["Scale"].default_value = (.16, 1, .45)
        noise.inputs["Scale"].default_value = 1.0
        noise.inputs["Detail"].default_value = 2.0
        patch, mul = new("ShaderNodeMapRange"), new("ShaderNodeMath")
        patch.inputs["From Min"].default_value, patch.inputs["From Max"].default_value = .32, .68
        patch.inputs["To Min"].default_value, patch.inputs["To Max"].default_value = .45, 1.45
        mul.operation = "MULTIPLY"
        link(pos.outputs["Object"], move.inputs["Vector"])
        link(move.outputs[0], noise.inputs["Vector"])
        link(noise.outputs[0], patch.inputs["Value"])
        link(gain.outputs[0], mul.inputs[0])
        link(patch.outputs[0], mul.inputs[1])
        link(mul.outputs[0], mix.inputs["Fac"])
    else:
        link(gain.outputs[0], mix.inputs["Fac"])
    link(clear.outputs[0], mix.inputs[1])
    link(emit.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs["Surface"])
    return m


def _plane(name, center, width, height, mat, lo, hi):
    me = bpy.data.meshes.new(name)
    w, t = width / 2, height / 2
    me.from_pydata([(-w, 0, -t), (w, 0, -t), (w, 0, t), (-w, 0, t)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for loop, co in zip(uv.data, ((lo, lo), (hi, lo), (hi, hi), (lo, hi))):
        loop.uv = co
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = center
    ob.visible_shadow = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


def glow(name, center, radius, color, strength=0.8):
    """Soft round shine (moon, firefly, window)."""
    return _plane(name, center, 2 * radius, 2 * radius, _fade_material(name, color, strength, "disc"), -1, 1)


def fog(name, center, width, height, color, strength=0.5):
    """Bank of fog, dense at the bottom, clear at the top."""
    return _plane(name, center, width, height, _fade_material(name, color, strength, "fog"), 0, 1)


def gain_key(ob, frame, value):
    """Animates the strength of a glow or fog bank (1 = as built)."""
    sock = ob.data.materials[0].node_tree.nodes["Gain"].inputs[1]
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=frame)


def drift(ob, first, last, metres):
    """Lets the patches of a fog bank drift to the right (negative: left)."""
    sock = ob.data.materials[0].node_tree.nodes["Drift"].inputs["Location"]
    for f, v in ((first, 0), (last, -metres * .16)):
        sock.default_value = (v, 0, 0)
        sock.keyframe_insert("default_value", frame=f)


def grass(name, x, y, z, width, mat, seed, height=.35, per_metre=9):
    """Tufts of paper grass: one sheet of many pointed blades."""
    r = random.Random(seed)
    verts, faces = [], []
    for _ in range(int(width * per_metre / 5)):
        cx, big = r.uniform(-width / 2, width / 2), r.uniform(.45, 1)
        for _ in range(5):
            bx, lean, hh, w = cx + r.uniform(-.10, .10), r.uniform(-.5, .5), height * big * r.uniform(.5, 1), r.uniform(.012, .024)
            i = len(verts)
            verts += [(bx - w, 0, -.3), (bx + w, 0, -.3), (bx + w * .7 + lean * hh * .35, 0, hh * .55), (bx + lean * hh, 0, hh),
                      (bx - w * .7 + lean * hh * .35, 0, hh * .55)]
            faces.append((i, i + 1, i + 2, i + 3, i + 4))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = (x, y, z)
    ob.visible_shadow = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------------------- Character
def disc(x, z, rx, rz=None, n=10):
    """Outline of a circle or ellipse around (x, z)."""
    rz = rx if rz is None else rz
    return [(x + rx * math.cos(2 * math.pi * i / n), z + rz * math.sin(2 * math.pi * i / n)) for i in range(n)]


def stroke(points, width):
    """Outline of a drawn line (brow, mouth) along (x, z) points, pointed at both ends."""
    ends = [(*points[0], 0), *points[1:-1], (*points[-1], 0)]
    mid = rounded(ends, steps=4)[:4 * (len(points) - 1) + 1]     # the line as a smooth curve, without the way back
    n = len(mid) - 1
    side = [[(x, z + sign * width / 2 * min(1.0, 3.0 * min(i, n - i) / n + .15)) for i, (x, z) in enumerate(mid)]
            for sign in (1, -1)]
    return [(*mid[0], 0)] + side[0][1:-1] + [(*mid[-1], 0)] + side[1][1:-1][::-1]


def figure(name, pos=(0, 0, 0), fur="#c4925c", light="#ecd9b0", blush="#d9745c", dark="#38231b", scarf="#b8402f",
           ears="round"):
    """A paper animal about 1 m tall, seen from the side, facing right. `ears`: round, long or none; scarf=None leaves it off.
    Returns a Figure (scripts/figure.py)."""
    far = tuple(a * 0.62 + b * 0.38 for a, b in zip(h.linear(fur), h.linear(dark)))
    near = tuple(a * 0.86 + b * 0.14 for a, b in zip(h.linear(fur), h.linear(dark)))
    mats = {key: paper(f"{name}_{key}", color) for key, color in
            (("fur", fur), ("near", near), ("far", far), ("light", light), ("blush", blush), ("dark", dark),
             ("white", "#fdf8ee"), ("mouth", "#6b201a"), ("tongue", "#d9605c"))}
    if scarf:
        mats["scarf"] = paper(f"{name}_scarf", scarf)

    root = bpy.data.objects.new(name, None)
    root.location = pos
    root["pivot"], root["layer"] = (0.0, 0.0), 0
    bpy.context.scene.collection.objects.link(root)

    def part(title, outline, color, layer, pivot, parent):
        return sheet(name + title, outline, mats[color], layer=layer, pivot=pivot, parent=parent)

    def leg(title, color, layer):
        return part(title, [(-.050, .31), (.050, .31), (.042, .07), (.115, .045), (.112, 0, 0), (-.052, 0, 0), (-.046, .07)],
                    color, layer, (0, .28), root)

    def arm(title, color, layer):
        return part(title, [(-.045, .50), (0, .555), (.048, .50), (.055, .36), (.078, .29), (.040, .255), (.002, .29), (-.032, .37)],
                    color, layer, (0, .50), body)

    leg_far, leg_near = leg("LegFar", "far", -2), leg("LegNear", "near", 2)
    body = part("Body", [(-.13, .52), (-.04, .63), (.09, .60), (.145, .46), (.135, .30), (.02, .21), (-.11, .235), (-.165, .38)],
                "fur", 0, (0, .28), root)
    part("Belly", [(.03, .55), (.115, .49), (.128, .34), (.05, .255), (-.01, .34), (-.005, .47)], "light", 1, (.05, .40), body)
    arm_far, arm_near = arm("ArmFar", "far", -1), arm("ArmNear", "near", 9)    # 9: a raised arm stays in front of head and face

    head = part("Head", [(-.175, .80), (-.14, .93), (-.02, .995), (.12, .96), (.19, .865), (.25, .815), (.275, .755), (.235, .69),
                         (.14, .635), (.01, .61), (-.12, .655)], "fur", 4, (0, .60), body)
    part("Muzzle", [(.10, .775), (.19, .815), (.262, .79), (.272, .745), (.232, .69), (.135, .640), (.072, .70)], "light", 5, (.17, .72), head)
    part("Nose", disc(.262, .792, .032, .026), "dark", 6, (.262, .792), head)
    part("Cheek", disc(.052, .735, .044, .032), "blush", 6, (.052, .735), head)
    if ears != "none":
        outer, inner = (disc(-.075, .985, .078), disc(-.072, .98, .042)) if ears == "round" \
            else (disc(-.085, 1.07, .050, .135), disc(-.083, 1.065, .024, .095))
        part("Ear", outer, "near", 5, (-.075, .93), head)
        part("EarInner", inner, "blush", 6, (-.075, .93), head)
    if scarf:
        part("Scarf", [(-.105, .665), (.02, .65), (.125, .66), (.135, .59), (.02, .575), (-.115, .595)], "scarf", 6, (0, .61), body)
        part("ScarfEnd", [(.055, .60), (.125, .605), (.165, .455), (.098, .44)], "scarf", 7, (.09, .60), body)

    def face(title, outline, color, layer=7):
        return part(title, outline, color, layer, (.12, .80), head)

    ex, ez = .112, .848
    eye = [face("Eye", disc(ex, ez, .028, .032), "dark"), face("Glint", disc(ex + .010, ez + .012, .009), "white", 8)]
    wide = [face("EyeWide", disc(ex, ez, .038, .043), "dark"), face("GlintWide", disc(ex + .013, ez + .016, .012), "white", 8)]

    def brow(title, points):
        return face(title, stroke(points, .018), "dark")

    faces = {
        "neutral": eye + [brow("BrowCalm", [(.070, .912), (.095, .919), (.122, .919), (.148, .912)]),
                          face("MouthCalm", stroke([(.150, .703), (.170, .692), (.198, .690), (.228, .706)], .016), "dark")],
        "happy": [face("EyeHappy", stroke([(.078, .846), (.093, .862), (.112, .868), (.132, .862), (.148, .848)], .022), "dark"),
                  brow("BrowHappy", [(.070, .938), (.095, .950), (.122, .951), (.148, .940)]),
                  face("MouthHappy", [(.130, .718, 0), (.185, .712), (.245, .728, 0), (.215, .668), (.165, .660)], "mouth"),
                  face("Tongue", disc(.190, .676, .028, .014), "tongue", 8)],
        "sad": eye + [brow("BrowSad", [(.062, .896), (.090, .903), (.122, .918), (.152, .942)]),
                      face("MouthSad", stroke([(.150, .682), (.170, .695), (.192, .699), (.214, .695), (.234, .680)], .016), "dark")],
        "surprised": wide + [brow("BrowUp", [(.070, .950), (.095, .965), (.122, .967), (.148, .954)]),
                             face("MouthOpen", disc(.200, .690, .030, .036), "mouth")],
    }
    joints = {"body": body, "head": head, "arm_l": arm_far, "arm_r": arm_near, "leg_l": leg_far, "leg_r": leg_near}
    return Figure(root, joints, faces, leg=0.28, side_view=True)


# ---------------------------------------------------------------------------- Set
EYE = (-3.7, 1.05)        # depth and height of the test scene's camera
MOODS = {   # sky, far hill, ground, sun or moon, its shine, sky light, its strength, lamp strength
    "day": ("#bfe3ee", "#a3c795", "#7fae5e", "#ffe9a8", "#fff6d8", "#fff8ee", 0.55, 1.9),
    "evening": ("#f0b48a", "#a0768a", "#665a72", "#ffd9a0", "#ffc890", "#ffd8ba", 0.55, 1.6),
    "night": ("#34486e", "#263656", "#1b2842", "#eef0dc", "#9cb8d8", "#b8c8ff", 0.6, 1.3),
}


def _far(ob, was, now):
    """Moves a backdrop from depth `was` to `now` and enlarges it, so that the camera of the test scene sees the same picture."""
    k = (now - EYE[0]) / (was - EYE[0])
    x, _, z = ob.location
    ob.location = (x * k, now, EYE[1] + (z - EYE[1]) * k)
    ob.scale = (k, 1, k)
    return ob


def stage(mood="day"):
    """Layers of paper: sky with sun or moon, a far hill, the ground (top edge at height 0) with grass; soft light from the
    front left, so that every layer drops a small shadow on the one behind."""
    sky, far, ground, disc_color, shine, light, sky_strength, sun_strength = MOODS[mood]
    # The backdrops stand far back: with this sun a shadow lands 0.75 m lower per metre of depth, so the shadows of figures
    # and trees fall behind the ground instead of showing on hill and sky as grey second shapes.
    _far(sheet("Sky", [(-11, -3, 0), (11, -3, 0), (11, 7, 0), (-11, 7, 0)], paper("Sky", sky, grain=.05)), 2.4, 5.2)
    _far(glow("Shine", (-.75, 2.3, 1.2), 0.7, shine), 2.3, 5.1)
    sun_disc = _far(sheet("Sun", disc(-.75, 1.2, .17, n=12), paper("Sun", disc_color, grain=.03)), 2.2, 5.0)
    sun_disc.visible_shadow = False                                   # otherwise a grey second sun appears on the sky
    _far(sheet("FarHill", [(-9, -3, 0), (-9, .36), (-2.7, .72), (-.4, .24), (2.0, .66), (9, .40), (9, -3, 0)],
               paper("Far", far)), 1.5, 4.0)
    near = paper("Ground", ground)
    sheet("Ground", [(-7, -2, 0), (-7, .0), (-2.5, .02), (0, -.005), (2.5, .02), (7, .0), (7, -2, 0)], near).location.y = .07
    blade = paper("Grass", tuple(c * .8 for c in h.linear(ground)))
    r = random.Random(3)
    for x in (-1.55, -.55, .28, 1.02, 1.6):
        s = r.uniform(.8, 1.15)
        sheet("Tuft", [(x + dx * s, dz * s - .015, *corner) for dx, dz, *corner in
                       ((-.11, 0, 0), (-.10, .10, 0), (-.045, .045), (0, .15, 0), (.045, .045), (.11, .09, 0), (.11, 0, 0))],
              blade).location.y = .05
    scene = bpy.context.scene
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = "Standard"         # flat paper keeps the colours as written
    scene.view_settings.look = "None"
    h.sky(color=light, strength=sky_strength)
    h.sun(source=(-0.5, -0.8, 0.6), strength=sun_strength, color=light, softness=9)


def tree(pos, size=1.0, leaves="#4f7d4c", trunk="#7a4e33"):
    """A round paper tree, three layers of leaves."""
    x, y, z = pos
    s = size
    lighter = tuple(min(1.0, c * 1.35) for c in h.linear(leaves))
    wood = paper("Trunk", trunk)
    sheet("Trunk", [(x - .08 * s, z - .1, 0), (x + .08 * s, z - .1, 0), (x + .05 * s, z + .6 * s, 0), (x - .05 * s, z + .6 * s, 0)],
          wood).location.y = y + .02
    for dx, dz, r, mat, depth in ((-.17, .68, .21, paper("LeavesBack", leaves), .012), (.18, .70, .22, paper("LeavesMid", leaves), .0),
                                  (.01, .92, .26, paper("LeavesFront", lighter), -.012)):
        sheet("Crown", disc(x + dx * s, z + dz * s, r * s, n=9), mat).location.y = y + depth
