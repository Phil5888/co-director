"""Two ready-made builds of a figure (runs in Blender): jacket_build (tall, sleeveless jacket, wide trousers) and armour_build (short, chest
armour, boots). Both return a tk.Rig in the rest pose; cast.figure() turns one into a Figure with joints, expressions and walk.

Colours: a dict name -> "#rrggbb" or (light, shadow) pair; only what differs from JACKET / ARMOUR has to be given."""
import math

import bmesh
import numpy as np

from scripts import toonkit as tk
from scripts.animekit.body import (A45, BONES, SHX, SHZ, UPPER_CLOTH, arm_at, armholes, band, bare_arms, cloth, cuff, dense, drape, flank, folds, hands, joints, melted, seams, shell_plate, strap,
                                   proportions, torso_muscles, under_side)
from scripts.animekit.hair import HAIR
from scripts.animekit.head import CALM_FACE, PROUD_FACE, head, size
from scripts.toonkit import V, ell, stroke, tube

# light and shadow of every part; skin: light, half tone, deep; glow = brightest planes of the skin
JACKET = {"skin": ("#ffd3a2", "#e0a373", "#bf7040"), "glow": "#ffebcc", "iris": "#4f7f5c", "jacket": ("#c02a3a", "#5e0f22"), "trim": ("#f4efe6", "#a99a90"),
          "shirt": ("#2c3038", "#111319"), "trousers": ("#3f465a", "#171a28"), "shoes": ("#5b4038", "#251816"), "hair": ("#4c2a1c", "#25120c"), "sheen": ("#a06e48", "#6a412a")}
ARMOUR = {"skin": ("#e9b283", "#c0804f", "#8f4e28"), "glow": "#f6d0a4", "iris": "#6a5a9a", "suit": ("#3b4058", "#161928"), "armour": ("#3f8f7c", "#124238"), "armour_glow": "#86cbb8",
          "metal": ("#c4c8d4", "#626880"), "accent": ("#e0912a", "#7a430c"), "trim": ("#c4c8d4", "#626880"), "hair": ("#26222e", "#100e16"), "sheen": ("#6c6684", "#3c384c")}



def palette(base, colors):
    unknown = set(colors or {}) - set(base)
    if unknown:
        raise ValueError(f"unknown colour(s) {sorted(unknown)}; there are {sorted(base)}")
    return {**base, **(colors or {})}


def face_of(look, c):
    """The face in the figure's own skin and eye colours."""
    own = {look["skin"][0]: c["skin"][0]}
    return {**look, "skin": c["skin"], "shade_color": c["skin"][1], "iris": c["iris"], "marks": [(q, own.get(col, col), layer) for q, col, layer in look["marks"]]}


def jacket_build(colors=None, name="Tall", hair="short"):
    c = palette(JACKET, colors)
    size(1.27)
    rig = tk.Rig(name, joints(), BONES)
    SK, TRIM = (c["skin"][0], c["skin"][2]), c["trim"]
    skin = tk.drawn("SkinA", SK, edge=0.43, glow=c["glow"])
    drawnskin = tk.drawn("SkinAHand", SK, glow=c["glow"], by_hand=True)
    vest = tk.drawn("Vest", c["jacket"], band=TRIM, band_w=0.02, cut=True, by_hand=True)
    cream = tk.drawn("Cream", TRIM, by_hand=True)
    blue = tk.drawn("Trousers", c["trousers"], by_hand=True)
    boot = tk.drawn("BootA", c["shoes"], by_hand=True)

    # upper body in one skin: chest, neck and arms with ink along the muscles
    q, m = torso_muscles()
    P = []                                                     # neck tendons, collarbones, middle of the chest: fine strokes that end in a point
    for x in (1, -1):
        P += [([(x * 0.054, -0.02, 1.54), (x * 0.042, -0.05, 1.505), (x * 0.016, -0.07, 1.458)], [0.0008, 0.0038, 0.0008]),
              ([(x * 0.014, -0.078, 1.45), (x * 0.05, -0.075, 1.452), (x * 0.086, -0.06, 1.462)], [0.0042, 0.0036, 0.0008])]
    P.append(([(0.0, -0.09, 1.425), (0.002, -0.1, 1.375)], [0.0008, 0.0042]))
    # skin and undershirt are one surface: the shirt is part of its shape and only painted differently, so nothing can poke through at the collar
    collar = tk.poly_region([(-0.125, 1.75), (0.125, 1.75), (0.115, 1.5), (0.085, 1.425), (0.04, 1.385), (0, 1.375), (-0.04, 1.385), (-0.085, 1.425), (-0.115, 1.5)], y_max=9)
    neckskin = tk.drawn("SkinANeck", SK, inner=c["shirt"], glow=c["glow"], by_hand=True)
    shirt = cloth([(1.06, 0, 0.13, 0.12, 0.09), (1.12, 0, 0.14, 0.136, 0.1), (1.24, 0, 0.155, 0.14, 0.1), (1.32, 0, 0.165, 0.132, 0.1), (1.375, 0, 0.17, 0.105, 0.11), (1.43, 0, 0.17, 0.075, 0.12)])
    straps = [tube([(x * 0.115, 0.03, 1.49), (x * 0.19, 0.024, 1.462)], [0.082, 0.088]) for x in (1, -1)]
    body = melted(rig, "Body", [*q, *m, shirt, *straps], neckskin, UPPER_CLOTH, quiet=range(len(q + m) + 3), voxel=0.0034, smooth=8, line=0.0055,
                  region=lambda co: np.where((co[:, 1] > 0.05) & (np.abs(co[:, 0]) < 0.108), 9.0, -collar(co)))
    co = tk.coords(body)
    tk.shapes(body, co[:, [0, 2]],
              shade=[[(-0.11, 1.62), (0.11, 1.62), (0.11, 1.5), (0.066, 1.505), (0.044, 1.528), (0.012, 1.512), (-0.03, 1.536), (-0.062, 1.53), (-0.11, 1.548)],
                     [(0.11, 1.56), (0.062, 1.52), (0.06, 1.492), (0.086, 1.474), (0.2, 1.478), (0.2, 1.56)], [(0.002, 1.418), (0.014, 1.398), (0.03, 1.366), (0.0, 1.366)],
                     [(-0.09, 1.345), (-0.03, 1.33), (0.02, 1.318), (0.1, 1.335), (0.1, 1.29), (0.045, 1.24), (0.07, 1.2), (0.03, 1.15), (0.2, 1.1), (0.2, 1.36), (0.085, 1.36), (0.02, 1.336), (-0.04, 1.342)]],
              half=[[(0.048, 1.53), (0.05, 1.5), (0.02, 1.456), (0.026, 1.49), (0.02, 1.52)], [(-0.062, 1.54), (-0.056, 1.5), (-0.022, 1.458), (-0.036, 1.5), (-0.044, 1.54)],
                    [(0.016, 1.449), (0.05, 1.45), (0.12, 1.47), (0.12, 1.44), (0.074, 1.43), (0.034, 1.438)], [(-0.016, 1.449), (-0.05, 1.45), (-0.12, 1.47), (-0.12, 1.452), (-0.07, 1.441)],
                    [(0.012, 1.415), (0.046, 1.402), (0.09, 1.42), (0.1, 1.36), (0.01, 1.36)]],
              gleam=[[(-0.02, 1.437), (-0.06, 1.434), (-0.045, 1.422)], [(-0.012, 1.505), (-0.02, 1.48), (-0.006, 1.468)]])
    bare_arms(rig, "Arm", drawnskin, 1.06)
    # skin that the jacket always covers is taken away or sinks below it, so that it cannot poke through in extreme poses
    bm = bmesh.new()
    bm.from_mesh(body.data)
    k = rig.k
    opening = lambda z: float(np.interp(z, (1.165, 1.19, 1.36, 1.5, 1.65), (0.0, 0.018, 0.105, 0.142, 0.15)))
    hidden = []
    for v in bm.verts:
        x, y, z = abs(v.co.x) / k, v.co.y / k, v.co.z / k
        along = ((x - SHX) - (z - SHZ)) * A45
        past = x - opening(z)
        if z < 1.1 or (z < 1.38 and (x > 0.19 or y > 0.03)) or (z < 1.56 and past > 0.08 and along < 0.05):
            hidden.append(v)
        elif z < 1.56 and y < 0.06 and past > 0.012:
            sink = min(0.03, (past - 0.012) * 1.2)
            v.co.y += k * sink
            if z > 1.44:
                v.co.z -= k * sink * 0.7
    bmesh.ops.delete(bm, geom=hidden, context="VERTS")
    bm.to_mesh(body.data)
    bm.free()
    # no outline where the skin dips under the cloth: it would show as black crumbs along the collar
    edge = body.vertex_groups.new(name="Edge")
    for v in body.data.vertices:
        edge.add([v.index], 0.0 if abs(v.co.x) / k > opening(v.co.z / k) + 0.03 else 0.75, "REPLACE")
    body.modifiers["Outline"].vertex_group = "Edge"
    under_ink = tk.bvh_of(body)
    for pts, w in P:                                           # real strokes on the skin, finer than its mesh
        pts, w = dense([(q[0], 0, q[2]) for q in pts], w, 5)
        rig.skin(tk.decal("NeckLine", stroke([(q.x, q.z) for q in pts], w), under_ink, tk.flat("NeckInk", "#120c10"), 5, cell=0.004), UPPER_CLOTH)
    hands(rig, drawnskin, by_hand=True)
    for s, x in (("L", 1), ("R", -1)):
        w = [tube([arm_at(x, 0.455), arm_at(x, 0.5), arm_at(x, 0.545)], [0.062, 0.057, 0.052])]
        under_side(rig, melted(rig, "Wrap" + s, w, cream, "fore" + s, quiet="all", voxel=0.003, snap=True,
               paths=[([arm_at(x, 0.46 + i * 0.03, 0.05, -0.05), arm_at(x, 0.475 + i * 0.03, 0.0, -0.062), arm_at(x, 0.47 + i * 0.03, -0.05, -0.045)],
                       [0.0005, 0.004, 0.0005]) for i in range(3)]), x)

    # loose jacket without sleeves: hangs from the shoulders, stands off the body and blouses over the sash
    v = [cloth([(1.025, 0, 0.14, 0.115, 0.115), (1.045, 0, 0.19, 0.158, 0.15), (1.075, 0, 0.222, 0.188, 0.176), (1.12, 0, 0.222, 0.19, 0.18), (1.22, 0, 0.226, 0.184, 0.178),
                (1.32, 0, 0.246, 0.172, 0.17), (1.4, 0, 0.252, 0.15, 0.158), (1.46, 0, 0.215, 0.112, 0.14), (1.505, 0, 0.13, 0.07, 0.11), (1.52, 0, 0.09, 0.05, 0.09)],
               [(1.06, 0.05, 9, 0.05, 0.6), (1.2, 0.09, 5, 0.022, 2.0)])]
    for x in (1, -1):
        v.append(tube([(x * 0.125, 0.035, 1.496), (x * 0.2, 0.024, 1.472), arm_at(x, -0.055, 0.0)], [0.088, 0.1, 0.108]))
    ax = lambda z: (0, 0.0)
    f = drape(v, ax, [(((30, 1.04), (36, 1.12), (52, 1.2)), 0.05), (((-27, 1.04), (-36, 1.13), (-56, 1.19)), 0.055),      # up from the belt
                      (((98, 1.375), (66, 1.29), (36, 1.25)), 0.05), (((-98, 1.375), (-64, 1.285), (-34, 1.255)), 0.05),                                      # from the armhole
                      (((130, 1.04), (140, 1.2)), 0.05), (((-150, 1.04), (-140, 1.22)), 0.05)])
    for x in (1, -1):                                          # creases pulling towards the shoulder
        for d0, o0, d1, o1, wd in ((0.055, 0.03, -0.045, -0.01, 0.03),):
            on = [arm_at(x, d0 + (d1 - d0) * t / 8, o0 + (o1 - o0) * t / 8, -0.12) for t in range(9)]
            f["paths"].append((on, [0.009 * (1 - t / 8) ** 0.6 + 0.0004 for t in range(9)]))
            f["wedges"].append(([p + V((0, 0, -wd * 0.25)) for p in on], [wd * (1 - t / 8) ** 0.75 for t in range(9)]))
    jacket = melted(rig, "Vest", v, vest, UPPER_CLOTH, quiet="all", voxel=0.0036, smooth=4, cut=True,
           region=tk.poly_region([(-0.15, 1.65), (0.15, 1.65), (0.142, 1.5), (0.105, 1.36), (0.018, 1.19), (0.0, 1.165), (-0.018, 1.19), (-0.105, 1.36), (-0.142, 1.5)], y_max=0.075), **f)
    flank(rig, jacket, [(150, 1.6), (128, 1.45), (104, 1.39), (72, 1.33), (84, 1.27), (50, 1.2), (66, 1.14), (42, 1.075), (48, 1.0)],
          extra=[[(-90, 1.085), (-50, 1.07), (-20, 1.082), (10, 1.066), (45, 1.08), (45, 1.0), (-90, 1.0)]])

    armholes(rig, cream, 0.13, under=c["shirt"][0])

    # baggy trousers with folds, boots
    hp = [ell((0, 0, 0.945), (0.168, 0.128, 0.105))]
    flank(rig, melted(rig, "Hips", hp, blue, "hips", quiet="all", voxel=0.008), [(60, 1.1), (48, 0.95), (60, 0.8)])
    for s, x in (("L", 1), ("R", -1)):
        # wide trouser leg: pleats under the sash, falls straight, sags over the boot top
        legs = [cloth([(0.225, x * 0.124, 0.09, 0.09, 0.1), (0.25, x * 0.13, 0.135, 0.13, 0.14), (0.29, x * 0.142, 0.166, 0.162, 0.165), (0.35, x * 0.146, 0.168, 0.168, 0.165),
                       (0.45, x * 0.142, 0.15, 0.155, 0.15), (0.56, x * 0.14, 0.15, 0.158, 0.148), (0.72, x * 0.135, 0.158, 0.162, 0.155), (0.86, x * 0.118, 0.15, 0.152, 0.15),
                       (0.95, x * 0.092, 0.115, 0.128, 0.13), (0.985, x * 0.08, 0.09, 0.11, 0.115)],
                      [(0.29, 0.05, 7, 0.055, 0.7 * x), (0.56, 0.07, 4, 0.012, 1.5), (0.9, 0.08, 7, 0.022, 2.2 * x)])]
        lax = lambda z, x=x: (x * 0.13, 0.0)
        g = lambda *pts: tuple((x * a, z) for a, z in pts)
        f = drape(legs, lax, [(g((8, 0.975), (14, 0.86), (26, 0.73)), 0.06), (g((46, 0.975), (52, 0.87), (66, 0.76)), 0.055), (g((100, 0.97), (106, 0.8)), 0.055), (g((180, 0.97), (168, 0.8)), 0.06),      # from the waist
                              (g((-92, 0.8), (-52, 0.752), (-10, 0.735)), 0.06), (g((-92, 0.765), (-62, 0.68), (-36, 0.62)), 0.05),                                                              # from the crotch
                              (g((-46, 0.245), (-42, 0.33), (-26, 0.42)), 0.055), (g((14, 0.245), (18, 0.32), (10, 0.39)), 0.05), (g((62, 0.245), (58, 0.33), (42, 0.42)), 0.055),
                              (g((112, 0.245), (116, 0.36)), 0.05), (g((165, 0.245), (158, 0.35)), 0.05), (g((-128, 0.245), (-122, 0.35)), 0.05),                                                # up from the hem
                              (g((176, 0.56), (136, 0.585), (100, 0.62)), 0.045), (g((-176, 0.54), (-136, 0.51), (-104, 0.47)), 0.045)])                                                          # from the hollow of the knee
        leg = melted(rig, "Trouser" + s, legs, blue, ["hips", f"thigh{s}", f"shin{s}"], quiet="all", voxel=0.0055, smooth=2, **f)
        flank(rig, leg, [(52, 1.0), (38, 0.9), (58, 0.8), (40, 0.68), (62, 0.58), (46, 0.5), (66, 0.44), (36, 0.34), (50, 0.27), (44, 0.2)] if x > 0 else
              [(66, 1.0), (50, 0.88), (68, 0.76), (44, 0.64), (60, 0.55), (52, 0.47), (70, 0.4), (40, 0.32), (54, 0.2)], cx=x * 0.13)
        bt = [tube([(x * 0.12, 0.015, 0.09), (x * 0.12, 0.012, 0.27)], [0.066, 0.082]), ell((x * 0.128, -0.065, 0.05), (0.064, 0.148, 0.056), (0, 0, 1), (0.06 * x, -1, 0)),
              ell((x * 0.12, 0.035, 0.055), (0.056, 0.064, 0.06))]
        f = folds(bt[:1] + bt[2:], lambda z, x=x: (x * 0.12, 0.015), [((-60, 0.13), (0, 0.112), (50, 0.128)), ((70, 0.165), (20, 0.15))], w=0.005, wedge=0.014)
        flank(rig, melted(rig, "Boot" + s, bt, boot, [f"shin{s}", f"foot{s}"], quiet="all", voxel=0.005, **f), [(70, 0.3), (50, 0.17), (62, 0.1), (24, 0.05), (10, 0.0)], cx=x * 0.12)
        flank(rig, melted(rig, "Cuff" + s, [tube([(x * 0.12, 0.012, 0.215), (x * 0.12, 0.012, 0.245)], [0.095, 0.097])], cream, f"shin{s}", quiet="all"), [(60, 0.32), (46, 0.23), (56, 0.15)], cx=x * 0.12)
    sash = [tk.loft([(0.965, 0.166, -0.132, 0.126), (0.98, 0.176, -0.142, 0.136), (1.05, 0.166, -0.134, 0.13), (1.065, 0.156, -0.124, 0.12)])]
    ln = lambda z0, z1: tuple((a, z0 + (z1 - z0) * i / 6) for i, a in enumerate(range(-75, 76, 25)))
    flank(rig, melted(rig, "Sash", sash, cream, "hips", quiet="all", voxel=0.004, paths=folds(sash, ax, [ln(1.0, 1.02), ln(1.035, 1.012)[::-1]], w=0.005)["paths"]), [(62, 1.1), (50, 1.03), (66, 1.0), (52, 0.94)])
    melted(rig, "Knot", [ell((0.075, -0.15, 1.01), (0.04, 0.03, 0.036))], cream, "hips", quiet="all")
    for i, (d, ln_, bend) in enumerate((((0.45, -0.25, -1), 0.3, (0.16, 0.1, 0.02)), ((0.05, -0.3, -1), 0.24, (0.08, 0.05, 0.0)))):
        rig.skin(tk.draw(tk.make(f"SashEnd{i}", [tk.blade((0.075, -0.15, 1.01), d, ln_, 0.036, bend, 0.2)[:2]], cream, line=0.0045)), "hips")

    head(rig, drawnskin, face_of(CALM_FACE, c))
    HAIR[hair](rig, c)
    seams(rig, {p + s: q for s in "LR" for p, q in (("Arm", ("Wrap" + s,)), ("Hand", ("Wrap" + s,)), ("Boot", ("Cuff" + s,)))})
    rig.reshape(proportions(shoulders=0.03, legs=1.05, neck=0.022))
    return rig


def armour_build(colors=None, name="Short", hair="short"):
    c = palette(ARMOUR, colors)
    size(1.34)
    rig = tk.Rig(name, joints(), BONES, k=0.9)
    skin = tk.drawn("SkinB", (c["skin"][0], c["skin"][2]), glow=c["glow"], by_hand=True)
    suit = tk.drawn("Suit", c["suit"], by_hand=True)
    bone = tk.drawn("Bone", c["armour"], by_hand=True)
    pale = tk.drawn("Pale", c["metal"], by_hand=True)
    boots = tk.drawn("BootB", c["metal"], inner=c["accent"], by_hand=True)
    armour = tk.drawn("Armour", c["armour"], inner=c["metal"], glow=c["armour_glow"], by_hand=True)
    padm = tk.drawn("PadM", c["armour"], inner=c["metal"], glow=c["armour_glow"], by_hand=True)
    wine = tk.drawn("Wine", c["accent"], by_hand=True)

    nk = [tube([(0, 0.022, 1.42), (0, 0.012, 1.62)], [0.09, 0.08])]
    q, m = torso_muscles()
    m = [p for i, p in enumerate(m) if i % 8 == 2]                              # the rest is hidden by the armour
    necks = [tube([(x * 0.06, 0.012, 1.58), (x * 0.036, -0.032, 1.51), (x * 0.02, -0.04, 1.475)], [0.022, 0.019, 0.012], n=12) for x in (1, -1)]
    neck = melted(rig, "Neck", nk + necks, skin, ["chest", "neck"], quiet=[0], voxel=0.0045, line=0.0065, ink=0.0065, carve=0.018, snap=True,
           wedges=[])
    tk.shapes(neck, tk.coords(neck)[:, [0, 2]] / rig.k,
              shade=[[(-0.12, 1.65), (0.12, 1.65), (0.12, 1.46), (0.07, 1.47), (0.052, 1.515), (0.02, 1.522), (-0.012, 1.508), (-0.045, 1.53), (-0.12, 1.545)]],
              half=[[(0.12, 1.55), (0.04, 1.53), (0.045, 1.5), (0.03, 1.46), (0.12, 1.46)], [(-0.12, 1.56), (-0.07, 1.54), (-0.06, 1.5), (-0.075, 1.46), (-0.12, 1.46)]],
              gleam=[[(-0.03, 1.498), (-0.012, 1.495), (-0.02, 1.478)]])
    bare_arms(rig, "Arm", skin, 1.12)
    q = q[:3] + [tube([(0, 0.02, 1.43), (0, 0.014, 1.505)], [0.108, 0.099])]
    # the suit ends in a short cap over the shoulder, below it the arms are bare
    sl = [tube([arm_at(x, d, 0.006) for d in (-0.1, -0.055)], [0.08, 0.086]) for x in (1, -1)]
    sl += [tube([(x * 0.045, 0.034, 1.545), (x * 0.115, 0.034, 1.497), (x * 0.21, 0.026, 1.45)], [0.05, 0.058, 0.054]) for x in (1, -1)]      # neck slopes down to the shoulder
    top = melted(rig, "Body", q[:4] + sl, suit, ["hips", "spine", "chest", "neck", "clavL", "clavR", "armL", "armR"], quiet="all", voxel=0.005, smooth=3)
    flank(rig, top, [(120, 1.6), (40, 1.51), (28, 1.47), (46, 1.42), (70, 1.36), (60, 0.9)], extra=[[(-70, 1.53), (60, 1.53), (40, 1.487), (0, 1.478), (-45, 1.492)]])
    armholes(rig, wine, 0.12, under=c["suit"][1])                            # tight: sits below the shoulder guards
    hands(rig, pale, by_hand=True)
    for s, x in (("L", 1), ("R", -1)):
        gl = [tube([arm_at(x, 0.43), arm_at(x, 0.47), arm_at(x, 0.545)], [0.066, 0.061, 0.05])]
        under_side(rig, melted(rig, "Glove" + s, gl, pale, "fore" + s, quiet="all", voxel=0.005,
               paths=[([arm_at(x, 0.5 + i * 0.022, 0.05, -0.05), arm_at(x, 0.512 + i * 0.022, 0, -0.06), arm_at(x, 0.505 + i * 0.022, -0.05, -0.04)], [0.0005, 0.0042, 0.0005]) for i in range(2)]), x)
        cuff(rig, "GloveBand" + s, wine, "fore" + s, x, 0.335, 0.468, 0.09)
        # straight trousers, tucked into the boots
        legs = [cloth([(0.33, x * 0.12, 0.07, 0.068, 0.072), (0.4, x * 0.12, 0.088, 0.084, 0.09), (0.43, x * 0.122, 0.104, 0.1, 0.106), (0.462, x * 0.124, 0.12, 0.117, 0.121), (0.51, x * 0.124, 0.113, 0.114, 0.114),
                       (0.58, x * 0.122, 0.114, 0.118, 0.115), (0.74, x * 0.12, 0.13, 0.132, 0.13), (0.88, x * 0.104, 0.126, 0.128, 0.13), (0.98, x * 0.08, 0.09, 0.108, 0.112)],
                      [(0.46, 0.03, 7, 0.03, 0.9 * x), (0.54, 0.06, 4, 0.03, 1.2)])]
        g = lambda *pts: tuple((x * a, z) for a, z in pts)
        f = drape(legs, lambda z, x=x: (x * 0.12, 0.0), [(g((52, 0.97), (52, 0.86), (64, 0.74)), 0.05), (g((150, 0.96), (134, 0.78)), 0.05),
                                                         (g((-92, 0.85), (-52, 0.795), (-8, 0.775)), 0.055), (g((-92, 0.81), (-64, 0.71), (-40, 0.65)), 0.045),
                                                         (g((-50, 0.43), (-44, 0.49), (-24, 0.545)), 0.045), (g((28, 0.43), (34, 0.49), (22, 0.55)), 0.045), (g((88, 0.43), (82, 0.53)), 0.045), (g((176, 0.43), (166, 0.52)), 0.045),
                                                         (g((176, 0.6), (134, 0.625), (100, 0.655)), 0.04), (g((-176, 0.585), (-134, 0.56), (-104, 0.525)), 0.04)])
        leg = melted(rig, "Leg" + s, legs, suit, ["hips", f"thigh{s}", f"shin{s}"], quiet="all", voxel=0.0055, smooth=2, **f)
        flank(rig, leg, [(60, 1.0), (40, 0.88), (56, 0.8), (34, 0.68), (58, 0.6), (44, 0.53), (62, 0.47), (38, 0.41), (50, 0.3)] if x > 0 else
              [(50, 1.0), (62, 0.9), (42, 0.78), (60, 0.67), (48, 0.57), (66, 0.5), (40, 0.43), (52, 0.3)], cx=x * 0.12)
        bt = [tube([(x * 0.12, 0.018, 0.09), (x * 0.12, 0.022, 0.25), (x * 0.12, 0.022, 0.385)], [0.066, 0.086, 0.118]), ell((x * 0.12, 0.035, 0.055), (0.056, 0.064, 0.06)),
              ell((x * 0.127, -0.055, 0.05), (0.064, 0.138, 0.058), (0, 0, 1), (0.06 * x, -1, 0))]
        f = folds(bt[:2], lambda z, x=x: (x * 0.12, 0.018), [((-60, 0.15), (0, 0.13), (50, 0.145)), ((75, 0.19), (20, 0.17)), ((-70, 0.2), (-25, 0.185))], w=0.005, wedge=0.014)
        shoe = melted(rig, "Boot" + s, bt, boots, [f"shin{s}", f"foot{s}"], quiet="all", voxel=0.006, region=lambda co: co[:, 1] + 0.105 + 0.25 * np.abs(co[:, 2] - 0.04), **f)
        top = rig.skin(band("BootTop" + s, pale, lambda d, a, b, x=x: V((x * 0.12 + a, 0.018 + b, d)), 0.432, 0.36, 0.123, 0.9), f"shin{s}")
        flank(rig, top, [(50, 0.45), (42, 0.35)], cx=x * 0.12, cy=0.018)
        flank(rig, shoe, [(52, 0.42), (40, 0.3), (58, 0.22), (46, 0.13), (30, 0.07), (12, 0.03), (8, 0.0)], cx=x * 0.12)

    # chest armour: a hard shell of two domed breast plates with a middle seam and a trimmed upper edge; ribs below, flared lower edge. The straps are parts of their own in another colour,
    # otherwise plate and straps read as an apron
    ch = [cloth([(1.03, 0, 0.196, 0.158, 0.155), (1.05, 0, 0.198, 0.16, 0.157), (1.1, 0, 0.176, 0.146, 0.145), (1.18, 0, 0.188, 0.16, 0.155), (1.25, 0, 0.215, 0.178, 0.168),
                 (1.36, 0, 0.24, 0.19, 0.172), (1.415, 0, 0.232, 0.176, 0.164), (1.445, 0, 0.212, 0.152, 0.15)], power=2.7)]
    ch += [ell((x * 0.098, -0.105, 1.325), (0.108, 0.108, 0.098)) for x in (1, -1)]
    ch += [tube([(x * 0.15, -0.128, 1.39), (x * 0.152, -0.122, 1.44), (x * 0.154, -0.092, 1.492)], [0.062, 0.057, 0.046], n=20) for x in (1, -1)]      # the plate rises to the shoulders: a straight upper edge reads as a bib
    ax = lambda z: (0, 0.0)
    ring = lambda z, bow=0.0: tuple((a, z - bow * math.cos(math.radians(a))) for a in range(-180, 181, 20))
    rib = [(tk.on_surface(ch, ax, ring(z, 0.012)), [0.008] * 19) for z in (1.145, 1.1)]
    rib.append((tk.on_surface(ch, ax, [(0, 1.402 - 0.0157 * i) for i in range(11)]), [0.006] * 11))                                             # middle seam
    neckline = [(0, 1.405), (14, 1.406), (25, 1.412), (33, 1.424), (38, 1.442), (41, 1.462), (44, 1.482)]                                          # rim along the neckline
    rib.append((tk.on_surface(ch, ax, [(-a, z) for a, z in neckline[:0:-1]] + neckline), [0.0055] * 13))
    under = [(0, 1.245), (8, 1.232), (18, 1.225), (30, 1.226), (44, 1.236), (58, 1.256), (72, 1.284), (86, 1.318), (98, 1.35)]                    # lower edge of the breast plates
    for x in (1, -1):
        rib.append((tk.on_surface(ch, ax, [(x * a, z) for a, z in under]), [0.007, 0.008, 0.0085, 0.0085, 0.008, 0.0075, 0.0065, 0.0055, 0.0045]))
    shade = [(tk.on_surface(ch, ax, [(x * a, z - 0.012) for a, z in under[:7]]), [0.016, 0.026, 0.03, 0.03, 0.026, 0.018, 0.006]) for x in (1, -1)]
    def shell_trim(co):
        """Leather and trim on the shell: ribs, a side piece between front and back plate, the edge of the neckline (keeps plate and collar apart in profile)."""
        deg = np.abs(np.degrees(np.arctan2(co[:, 0], -co[:, 1])))
        edge = np.interp(deg, [a for a, _z in neckline] + [62], [z for _a, z in neckline] + [1.57])
        return np.min([np.abs(co[:, 2] - 1.122) - 0.058, np.maximum((np.abs(deg - 104) - 8) * 0.0035, 1.18 - co[:, 2]), edge - co[:, 2]], axis=0)
    shell = melted(rig, "Armour", ch, armour, ["hips", "spine", "chest"], quiet="all", voxel=0.0032, smooth=4, line=0.0065, ink=0.005, snap=True, paths=rib, wedges=shade,
           region=shell_trim)
    flank(rig, shell, [(140, 1.6), (112, 1.45), (84, 1.41), (68, 1.37), (62, 1.32), (70, 1.27), (84, 1.236), (56, 1.232), (62, 1.18), (48, 1.12), (62, 1.063), (52, 1.0)])
    co = tk.coords(shell) / rig.k
    tk.shapes(shell, np.stack([0.0026 * np.degrees(np.arctan2(co[:, 0], -co[:, 1])), co[:, 2]], 1), gleam=[[(0.0026 * a, z) for a, z in q] for q in (
        [(-52, 1.42), (-36, 1.405), (-14, 1.392), (-14, 1.382), (-34, 1.384), (-50, 1.355), (-60, 1.31), (-64, 1.35)], [(8, 1.392), (30, 1.4), (26, 1.386), (9, 1.38)], [(-54, 1.292), (-58, 1.276), (-48, 1.262), (-47, 1.274)])])
    for s, x in (("L", 1), ("R", -1)):
        band_ = strap("Strap" + s, pale, [(x * 0.146, -0.1, 1.45), (x * 0.146, -0.1, 1.49), (x * 0.146, -0.072, 1.528), (x * 0.142, 0.0, 1.556), (x * 0.142, 0.085, 1.53), (x * 0.14, 0.128, 1.455), (x * 0.138, 0.11, 1.4)],
                      0.074, lines=(0.4, 0.72), tilt=0.35)
        rig.skin(band_, ["spine", "chest"])
    flank(rig, melted(rig, "Belt", [tk.loft([(0.965, 0.155, -0.12, 0.122), (0.98, 0.166, -0.13, 0.13), (1.02, 0.163, -0.127, 0.128), (1.035, 0.15, -0.115, 0.116)])], bone, "hips", quiet="all",
           voxel=0.006), [(56, 1.1), (46, 1.0), (58, 0.9)])
    # two hard, overlapping guards on each shoulder
    for s, x in (("L", 1), ("R", -1)):
        under_side(rig, rig.skin(shell_plate("PadLow" + s, wine, (x * 0.318, 0.012, 1.42), (0.12, 0.142, 0.082), (x * 0.9, 0, 1), rim=0.016), "arm" + s), x)
        guard = under_side(rig, rig.skin(shell_plate("Pad" + s, padm, (x * 0.288, 0.012, 1.478), (0.15, 0.176, 0.108), (x * 0.55, 0, 1)), "clav" + s), x)
        for bone_ in ("clav" + s, "arm" + s):                  # turns half with the arm, otherwise a raised arm comes out through the plate
            (guard.vertex_groups.get(bone_) or guard.vertex_groups.new(name=bone_)).add(range(len(guard.data.vertices)), 0.5, "REPLACE")

    head(rig, skin, face_of(PROUD_FACE, c))
    HAIR[hair](rig, c)
    seams(rig, {"GloveL": ("GloveBandL",), "GloveR": ("GloveBandR",), "LegL": ("Belt",), "LegR": ("Belt",)})
    seams(rig, {"Neck": ("Body",)}, 0.0065)
    rig.reshape(proportions(shoulders=0.034, legs=1.13, neck=0.03))
    return rig
