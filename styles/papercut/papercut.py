"""Paper-cut kit: flat sheets of paper with joints (runs in Blender).

The picture plane is x (right) / z (up); the camera looks towards +y. Sheets lie one behind the other in y.
Outlines are lists of points (x, z) in metres, clockwise or not; (x, z, 0) marks a sharp corner, all others are rounded.
"""
import math
import random

import bpy

THICKNESS = 0.0015        # half the paper thickness
GAP = 0.008               # distance between two layers of one figure (gives the small cast shadow)


def paper(name, color, grain=0.12):
    """Matt paper with a fine fibre grain; color = linear (r, g, b)."""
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
