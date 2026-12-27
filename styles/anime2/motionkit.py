"""Movement in the anime manner: figures and effects in held drawings (a new one every two frames), cameras smooth.
All times are frames counted from the start of a shot."""
import math
import random

import bpy

from scripts import renderkit as rk
from scripts import scene_helpers as h
from scripts.toonkit import V

STEP = 2
EASE = {"smooth": lambda u: u * u * (3 - 2 * u), "hit": lambda u: u ** 3, "snap": lambda u: 1 - (1 - u) ** 3, "line": lambda u: u}


def lerp(a, b, u):
    return a + (b - a) * u


def ramp(t, a, b, x=0.0, y=1.0, ease="smooth"):
    """Value going from x to y between frames a and b."""
    return x + (y - x) * EASE[ease](min(1.0, max(0.0, (t - a) / (b - a))))


def hold(owner):
    """All keys stepped (drawing stays until the next one)."""
    for fc in h.iter_fcurves(owner):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def shape(obs, name, ranges, first=0.55):
    """Shape key `name` is on in these frame ranges; the first drawing (two frames) is only part of the way there."""
    keys = {1: 0.0}
    for a, b in sorted(ranges):
        keys.update({a: first, a + 2: 1.0})
        keys.setdefault(b + 1, 0.0)
    for o in obs:
        block = o.data.shape_keys.key_blocks[name]
        for f, v in sorted(keys.items()):
            block.value = v
            block.keyframe_insert("value", frame=f)
        for fc in h.iter_fcurves(o.data.shape_keys):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def visible(obs, ranges):
    """Objects are visible only in these frame ranges [(first, last), ...]."""
    keys = {1: False}
    for a, b in sorted(ranges):
        keys[a] = True
        keys[b + 1] = False
    for a, _b in ranges:                       # a range that follows directly on another one stays visible
        keys[a] = True
    for o in obs if isinstance(obs, (list, tuple)) else [obs]:
        for f, on in sorted(keys.items()):
            o.hide_render = o.hide_viewport = not on
            o.keyframe_insert("hide_render", frame=f)
            o.keyframe_insert("hide_viewport", frame=f)


def act(rig, span, keys, tremble=None):
    """keys: (frame, pose, root, turn[, ease towards this key]). tremble(t) -> amplitude in metres. Returns the drawings {t: (pose, root, turn)}."""
    first, last = span
    ks = [(q[0], rig.full(q[1]), V(q[2]), q[3], q[4] if len(q) > 4 else "smooth") for q in keys]
    rng = random.Random(first)
    out = {}
    for t in range(0, last - first + 1, STEP):
        a = max([q for q in ks if q[0] <= t] or ks[:1], key=lambda q: q[0])
        b = min([q for q in ks if q[0] > t] or [a], key=lambda q: q[0])
        u = EASE[b[4]]((t - a[0]) / (b[0] - a[0])) if b[0] > a[0] and t >= a[0] else 0.0
        dirs = {n: V(d).lerp(V(b[1]["dirs"][n]), u) for n, d in a[1]["dirs"].items()}
        twist = {n: lerp(a[1]["twist"].get(n, 0), b[1]["twist"].get(n, 0), u) for n in {*a[1]["twist"], *b[1]["twist"]}}
        root, turn = a[2].lerp(b[2], u), lerp(a[3], b[3], u)
        if tremble:
            q = tremble(t)
            root = root + V((rng.uniform(-q, q), 0, rng.uniform(-q, q) * 0.6))
        rig.pose(dirs, root=root, turn=turn, twist=twist, frame=first + t, stepped=False)
        out[t] = (dict(dirs=dirs, twist=twist), root, turn)
    return out


def drive(obs, span, fn):
    """fn(t, i) -> dict(loc=offset, rot=(x, y, z), scale=number or (x, y, z)); applied to every object i, one drawing every two frames."""
    first, last = span
    for i, o in enumerate(obs if isinstance(obs, (list, tuple)) else [obs]):
        home, rot, size = o.location.copy(), V(o.rotation_euler), o.scale.copy()
        for t in range(0, last - first + 1, STEP):
            q = fn(t, i)
            s = q.get("scale", 1)
            s = V((s, s, s)) if isinstance(s, (int, float)) else V(s)
            o.location = home + V(q.get("loc", (0, 0, 0)))
            o.rotation_euler = rot + V(q.get("rot", (0, 0, 0)))
            o.scale = [max(1e-4, x * y) for x, y in zip(size, s)]
            for path in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(path, frame=first + t)
        hold(o)


def flip(span, make, start=0, stop=None):
    """Flip book: make(t) builds the drawing for frame t; each one is visible for two frames."""
    first, last = span
    stop = last - first if stop is None else stop
    for t in range(start, stop + 1, STEP):
        obs = make(t)
        visible(obs, [(first + t, min(first + t + STEP - 1, last))])


def sway(ob, anchor, free, direction, amount, waves=1.3, speed=0.75):
    """Hair and cloth ends wave: the further from the anchor (beyond `free`), the more. amount(frame) -> metres at the tip."""
    me = ob.data
    dist = [max(0.0, (v.co - V(anchor)).length - free) for v in me.vertices]
    top = max(dist) or 1.0
    ob.shape_key_add(name="Basis")
    keys = []
    for name, fn in (("SwayA", math.sin), ("SwayB", math.cos)):
        kb = ob.shape_key_add(name=name)
        kb.slider_min, kb.slider_max = -1.0, 1.0
        for v, d in zip(me.vertices, dist):
            kb.data[v.index].co = v.co + V(direction) * (d / top) ** 1.4 * fn(d / top * waves * math.pi)
        keys.append(kb)
    for f in range(1, bpy.context.scene.frame_end + 1, STEP):
        for kb, fn in zip(keys, (math.cos, math.sin)):
            kb.value = amount(f) * fn(-speed * (f - 1) / STEP)
            kb.keyframe_insert("value", frame=f)
    hold(me.shape_keys)


def fade(mat, a, b, first, last):
    """Flat colour goes from a to b ("#rrggbb") between two frames."""
    a, b = h.linear(a), h.linear(b)
    em = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
    for f in range(first, last + 1, STEP):
        u = ramp(f, first, last)
        em.inputs["Color"].default_value = (*[lerp(x, y, u) for x, y in zip(a, b)], 1)
        em.inputs["Color"].keyframe_insert("default_value", frame=f)


def camera(cam, span, keys, shakes=(), tele=1.0):
    """keys: (frame, position, target[, ease]). shakes: (frame, strength in metres, length in frames).
    tele: stands this many times further away with a longer lens, same framing, flatter space."""
    cam.data.lens *= tele
    first, last = span
    rng = random.Random(first * 7)
    off = V((0, 0, 0))
    for t in range(0, last - first + 1):
        a = max([q for q in keys if q[0] <= t], key=lambda q: q[0])
        b = min([q for q in keys if q[0] > t] or [a], key=lambda q: q[0])
        u = EASE[b[3] if len(b) > 3 else "smooth"]((t - a[0]) / (b[0] - a[0])) if b[0] > a[0] else 0.0
        if t % STEP == 0:
            q = sum(s * (1 - (t - f) / n) for f, s, n in shakes if f <= t < f + n)
            off = V((rng.uniform(-q, q), 0, rng.uniform(-q, q)))
        at, eye = V(a[2]).lerp(V(b[2]), u), V(a[1]).lerp(V(b[1]), u)
        cam.location = V((at.x + (eye.x - at.x) * tele, at.y + (eye.y - at.y) * tele, eye.z)) + off
        rk.look_at(cam, at + off)
        cam.keyframe_insert("location", frame=first + t)
        cam.keyframe_insert("rotation_euler", frame=first + t)
