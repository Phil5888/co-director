"""Drawn energy: flame aura, beams, balls of light, impact flashes, lightning. All of it is flat artwork facing the camera (-y):
hard-edged colour layers with a white core and a soft airbrushed glow outside. Colours as '#rrggbb'."""
import math
import random

import bpy
import numpy as np

from scripts import toonkit as tk

WHITE = "#ffffff"


def light():
    """Material: colour and transparency come from the drawing itself."""
    m = bpy.data.materials.get("Energy")
    if m:
        return m
    m = bpy.data.materials.new("Energy")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, mx, tr, em, at = (n.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeAttribute"))
    at.attribute_name = "Light"
    l.new(at.outputs["Color"], em.inputs["Color"])
    l.new(at.outputs["Alpha"], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    return m


def layered(cols, rows, y=0.0, closed=False, name="Energy"):
    """cols: [(centre (x, z), reach (x, z))]; rows: [(factor of the reach, colour, alpha)]. Two rows with the same factor make a hard edge."""
    vs, fs, cv = [], [], []
    k = len(rows)
    for (cx, cz), (rx, rz) in cols:
        for f, col, a in rows:
            vs.append((cx + rx * f, 0, cz + rz * f))
            cv += [*tk.hexc(col), a]
    n = len(cols)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for r in range(k - 1):
            if rows[r][0] != rows[r + 1][0]:
                fs.append((i * k + r, i * k + r + 1, j * k + r + 1, j * k + r))
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.attributes.new("Light", "FLOAT_COLOR", "POINT").data.foreach_set("color", cv)
    me.materials.append(light())
    ob = bpy.data.objects.new(name, me)
    ob.location = (0, y, 0)
    ob.visible_shadow = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ball(x, z, r, col, pale, y=0.0, spikes=0, seed=1, glow=2.4, alpha=0.6, jag=0.0):
    """Ball of light; with spikes it becomes an impact flash."""
    rng = random.Random(seed)
    cols, n = [], max(72, spikes * 8)
    reach = [rng.uniform(0.5, 1.5) for _ in range(max(1, spikes))]
    turn = rng.uniform(0, 6.28)
    for i in range(n):
        a = 2 * math.pi * i / n
        q = 1 + jag * rng.uniform(-1, 1)
        if spikes:
            u = i / n * spikes
            q *= 0.55 + reach[int(u)] * (1 - abs(2 * (u % 1) - 1)) ** 3.2
        cols.append(((x, z), (math.cos(a + turn) * r * q, math.sin(a + turn) * r * q)))
    core = 0.72
    obs = [layered(cols, [(0, WHITE, 1), (core, WHITE, 1), (core, pale, 1), (0.88, pale, 1), (0.88, col, 1), (1, col, 1)], y, True)]
    halo = [((x, z), (math.cos(2 * math.pi * i / 48) * r, math.sin(2 * math.pi * i / 48) * r)) for i in range(48)]
    obs.append(layered(halo, [(0, col, alpha), (0.7, col, alpha), (1.3, col, alpha * 0.45), (glow, col, 0)], y + 0.03, True))
    return obs


def flame_paint(col, pale):
    """Material for a flame: paints by the distance to its edge (attribute "Edge" in metres, positive inside)."""
    name = "Flame" + col
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    out, mx, tr, em, at, rng, hue, vis = (n.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeAttribute",
                                                             "ShaderNodeMapRange", "ShaderNodeValToRGB", "ShaderNodeValToRGB"))
    at.attribute_name = "Edge"
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = -0.4, 0.6
    l.new(at.outputs["Fac"], rng.inputs["Value"])
    stops = [(-0.4, col, 0), (-0.15, col, 0.16), (-0.002, col, 0.5), (0.002, col, 0.95), (0.03, col, 0.95), (0.034, WHITE, 0.95), (0.075, WHITE, 0.92), (0.08, pale, 0.7), (0.13, pale, 0.6),
             (0.136, col, 0.46), (0.3, col, 0.3), (0.6, pale, 0.14)]
    if tk.hexc(col)[0] > tk.hexc(col)[2]:                      # red needs a denser fill, otherwise it turns violet in front of the blue sky
        stops[-3:] = [(0.136, col, 0.6), (0.3, col, 0.48), (0.6, pale, 0.42)]
    for node, val in ((hue, lambda c, a: (*tk.hexc(c), 1)), (vis, lambda c, a: (a, a, a, 1))):
        l.new(rng.outputs[0], node.inputs[0])
        e = node.color_ramp.elements
        e[0].position, e[0].color = 0.0, val(*stops[0][1:])
        e[1].position, e[1].color = 1.0, val(*stops[-1][1:])
        for d, c, a in stops[1:-1]:
            e.new(d + 0.4).color = val(c, a)
    l.new(hue.outputs[0], em.inputs["Color"])
    l.new(vis.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


def flame(hull, tongues, col, pale, y=0.25, cell=0.022):
    """One flame shape melted from a convex outline (points (x, z), counter-clockwise) and tongues (base (x, z), middle, tip, width): curved, pointed licks."""
    pts = np.array([*map(tuple, hull)] + [q for g in tongues for q in g[:3]])
    lo, hi = pts.min(0) - 0.42, pts.max(0) + 0.42
    nx, nz = (int(v) + 2 for v in (hi - lo) / cell)
    X, Z = np.meshgrid(lo[0] + cell * np.arange(nx), lo[1] + cell * np.arange(nz))
    edge = np.full(X.shape, -9.0)
    inside, away = np.full(X.shape, 9.0), np.full(X.shape, 9.0)
    for a, b in zip(hull, np.roll(hull, -1, axis=0)):
        d = b - a
        ln = float(np.hypot(*d))
        inside = np.minimum(inside, (d[0] * (Z - a[1]) - d[1] * (X - a[0])) / ln)
        q = np.clip(((X - a[0]) * d[0] + (Z - a[1]) * d[1]) / ln ** 2, 0, 1)
        away = np.minimum(away, np.hypot(X - a[0] - q * d[0], Z - a[1] - q * d[1]))
    edge = np.where(inside > 0, away, -away)
    for a, b, c, w in tongues:
        a, b, c = (np.array(q, float) for q in (a, b, c))
        best = np.full(X.shape, -9.0)
        for q in np.linspace(0, 1, 64):
            p = (1 - q) ** 2 * a + 2 * q * (1 - q) * b + q * q * c
            best = np.maximum(best, w * (1 - q) ** 0.8 * (1 + 0.5 * q) - np.hypot(X - p[0], Z - p[1]))
        k = 0.07                                               # melts softly into the rest: round valleys, sharp tips
        h = np.clip(0.5 + 0.5 * (best - edge) / k, 0, 1)
        edge = edge + (best - edge) * h + k * h * (1 - h)
    vs = np.stack([X.ravel(), np.zeros(X.size), Z.ravel()], 1)
    i = (np.arange(nz - 1)[:, None] * nx + np.arange(nx - 1)[None, :]).ravel()
    near = edge.ravel()
    i = i[np.maximum.reduce([near[i], near[i + 1], near[i + nx], near[i + nx + 1]]) > -0.4]
    me = bpy.data.meshes.new("Flame")
    me.from_pydata(vs.tolist(), [], np.stack([i, i + 1, i + nx + 1, i + nx], 1).tolist())
    me.attributes.new("Edge", "FLOAT", "POINT").data.foreach_set("value", near.astype(np.float32))
    me.materials.append(flame_paint(col, pale))
    ob = bpy.data.objects.new("Flame", me)
    ob.location = (0, y, 0)
    ob.visible_shadow = False
    bpy.context.scene.collection.objects.link(ob)
    return [ob]


def onto(points, eye, y):
    """Points (x, y, z, radius) as the camera at `eye` sees them on the plane of the flame (depth y): (x, z, radius)."""
    out = []
    for px, py, pz, r in points:
        s = (y - eye[1]) / (py - eye[1])
        out.append((eye[0] + (px - eye[0]) * s, eye[2] + (pz - eye[2]) * s, r * s))
    return out


def grounded(obs, eye, y):
    """The ground would cut off everything that lies below z = 0 in the plane of the flame, and the feet would stand outside. That part is laid onto the ground
    instead, exactly along the line of sight: in the picture the flame closes below the feet."""
    for o in obs:
        for v in o.data.vertices:
            if v.co.z < 0.012 and eye[2] > 0.03:
                q = (0.012 - eye[2]) / (v.co.z - eye[2])
                v.co = (eye[0] + (v.co.x - eye[0]) * q, eye[1] + (y - eye[1]) * q - y, 0.012)
    return obs


def around(circles, pad):
    """Tight convex outline around all circles (x, z, r) with `pad` to spare, counter-clockwise."""
    P = sorted({(round(x + (r + pad) * math.cos(a), 4), round(z + (r + pad) * math.sin(a), 4)) for x, z, r in circles for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)})

    def chain(pts):
        out = []
        for q in pts:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (q[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0]) <= 1e-9:
                out.pop()
            out.append(q)
        return out[:-1]
    return np.array(chain(P) + chain(P[::-1]))


def width_at(hull, z):
    """Left and right end of the outline at height z."""
    xs = [a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(hull, np.roll(hull, -1, axis=0)) if (a[1] - z) * (b[1] - z) <= 0 and abs(a[1] - b[1]) > 1e-9]
    return min(xs), max(xs)


def aura(figure, eye, t, col, pale, y=0.75, seed=1, power=1.0, pad=0.07):
    """Flame aura that always encloses the figure: `figure` = points (x, y, z, radius) of its body in this drawing, `eye` = camera position.
    Tongues are born at the feet, lick upwards along the body and meet above the head. Redrawn every time; t = drawing number."""
    rng, body = random.Random(seed * 1000 + t), random.Random(seed)
    hull = around(onto(figure, eye, y), pad)
    lo, hi = hull[:, 1].min(), hull[:, 1].max()
    tall = hi - lo
    side = lambda q, sgn: width_at(hull, lo + tall * min(0.985, max(0.015, q)))[0 if sgn < 0 else 1]
    tongues = []
    for sgn in (-1, 1):
        for i in range(6):
            p = (i / 6 + body.uniform(-0.03, 0.03) + t * 0.085 + (0.06 if sgn > 0 else 0)) % 1.0      # way up the body
            size = body.uniform(0.6, 1.3) * rng.uniform(0.75, 1.3) * (0.45 + 0.75 * math.sin(math.pi * min(1, p * 1.25 + 0.12))) * power
            q = 0.06 + 0.76 * p
            up, out = 0.34 * size, 0.2 * size * (1 - 0.7 * p)
            x0 = side(q, sgn) - sgn * 0.06
            drift = 0.55 * (side(q + up, sgn) - side(q, sgn))                            # follows the outline inwards, but only half way: the tip stands free
            z = lo + tall * q
            tongues.append(((x0, z), (x0 + drift * 0.3 + sgn * out * 1.15, z + tall * up * 0.45), (x0 + drift + sgn * out * 0.75, z + tall * up * 1.15), 0.2 * (0.6 + 0.4 * size)))
    for i in range(3):                                         # crown
        q = (i - 1) * 0.6 + rng.uniform(-0.12, 0.12)
        a, b = width_at(hull, lo + tall * 0.86)
        x, w, z = (a + b) / 2, (b - a) / 2, lo + tall * (0.93 - 0.12 * abs(q))
        ln = tall * rng.uniform(0.2, 0.32) * power * (1 - 0.35 * abs(q))
        tongues.append(((x + q * w * 0.8, z), (x + q * w * 1.05, z + ln * 0.55), (x + q * w * 0.7 + rng.uniform(-0.08, 0.08), z + ln), 0.2))
    return grounded(flame(hull, tongues, col, pale, y), eye, y)


def comet(figure, eye, sgn, t, col, pale, y=0.6, seed=1, pad=0.08):
    """Aura of someone racing along, also fitted to the figure: the tongues stream backwards (sgn = side they stream to)."""
    rng, tongues = random.Random(seed * 1000 + t), []
    hull = around(onto(figure, eye, y), pad)
    lo, hi = hull[:, 1].min(), hull[:, 1].max()
    for i in range(9):
        v = (i / 8 * 2 - 1)
        ln = (1.5 - 0.75 * abs(v)) * rng.uniform(0.75, 1.25)
        bz = (lo + hi) / 2 + v * (hi - lo) * 0.42
        a, b = width_at(hull, bz)
        bx = (a if sgn < 0 else b) - sgn * min(0.25, (b - a) * 0.3)
        w = 0.1 * math.sin(t * 1.7 + i * 2)
        tongues.append(((bx, bz), (bx + sgn * ln * 0.5, bz + v * 0.12 + w), (bx + sgn * ln, bz - v * 0.1 - w * 0.5), 0.2))
    return grounded(flame(hull, tongues, col, pale, y), eye, y)


def beam(x0, z0, x1, z1, thick, t, col, pale, y=0.0, seed=1):
    """Energy beam from the hands (x0, z0) to its head (x1, z1). t = drawing number."""
    rng = random.Random(seed * 1000 + t)
    d = 1 if x1 > x0 else -1
    long = abs(x1 - x0)
    cols = []
    for i in range(91):
        u = i / 90
        s = u * long
        h = thick * (0.5 + 0.5 * min(1, s / 0.7)) * (1 + 0.55 * math.exp(-((long - s) / 0.4) ** 2))       # narrow at the hands, swollen head
        h *= 1 + 0.07 * math.sin(s * 9 - t * 2.4) + 0.05 * math.sin(s * 21 - t * 4.1) + rng.uniform(-0.03, 0.03)
        h *= math.sqrt(max(0.0, 1 - max(0.0, (s - long + 0.3) / 0.3) ** 2)) if long > 0.3 else 1        # round head
        cols.append(((x0 + d * s, z0 + (z1 - z0) * u), (0, h)))
    half = [(0.6, WHITE, 1), (0.6, pale, 1), (0.82, pale, 1), (0.82, col, 1), (1, col, 1)]
    rows = [(-f, c, a) for f, c, a in half[::-1]] + half
    halo = [(1, col, 0.55), (1.5, col, 0.28), (2.7, col, 0)]
    obs = [layered(cols, rows, y), layered(cols, [(-f, c, a) for f, c, a in halo[::-1]] + halo, y + 0.03)]
    for i in range(7):                                     # streaks racing through the beam
        s = ((i * 0.37 + t * 0.21) % 1.0) * long
        ln, off = rng.uniform(0.35, 0.8), rng.uniform(-0.5, 0.5) * thick
        a, b = max(0.1, s), min(long - 0.1, s + ln)
        if b - a > 0.15:
            obs.append(layered([((x0 + d * (a + (b - a) * q), z0 + (z1 - z0) * (a + (b - a) * q) / long + off), (0, 0.014 * math.sin(math.pi * q))) for q in [j / 8 for j in range(9)]],
                               [(-1, col, 0.8), (1, col, 0.8)], y - 0.02))
    return obs


def bolt(x, z, dx, dz, col, y=0.0, seed=1, width=0.014):
    """Small lightning."""
    rng = random.Random(seed)
    n, ln = 6, math.hypot(dx, dz)
    nx, nz = -dz / ln, dx / ln
    pts = []
    for i in range(n + 1):
        q = rng.uniform(-0.17, 0.17) * ln * (0 < i < n)
        pts.append((x + dx * i / n + nx * q, z + dz * i / n + nz * q))
    cols = [(p, (nx * width * (1 - 0.8 * i / n), nz * width * (1 - 0.8 * i / n))) for i, p in enumerate(pts)]
    return [layered(cols, [(-4, col, 0), (-1, col, 0.7), (-1, WHITE, 1), (1, WHITE, 1), (1, col, 0.7), (4, col, 0)], y)]


def veil(col, alpha, y, span=30):
    """Darkens or bleaches everything behind (or, with y in front of the figures, everything)."""
    return [layered([((-span, 0), (0, span)), ((span, 0), (0, span))], [(-1, col, alpha), (1, col, alpha)], y, name="Veil")]
