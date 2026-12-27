"""Watercolour picture-book kit (runs in Blender): a ready character, a set with light and a tree, in the format all styles share.

figure(name, pos, ...) returns a Figure (scripts/figure.py) with joints, four expressions, turn and walk; stage(mood) and tree(pos) give
a plain set. The paint is scripts/watercolor.py, the skeleton scripts/rig.py. Colours are "#rrggbb" as on screen; a part may also get a pair
(colour, shade), otherwise the shade is mixed. Render with EEVEE and --res 100: the paper grain depends on the resolution.
Test scene: scripts/scenes/final/s00.py.
"""
import math
import random

import bpy
from mathutils import Vector, noise

from scripts import scene_helpers as h
from scripts import watercolor as w
from scripts.figure import Figure as SharedFigure
from scripts.rig import Figure as Rig

BROW, LIP = "#6b4632", "#8a4a3c"


def clamp(v):
    return max(0.0, min(1.0, v))


def both(fn):
    """Left and right version of a list of shapes: fn(side) with side -1 / 1."""
    return fn(-1) + fn(1)


def pair(color):
    """(colour, shade); a single "#rrggbb" gets a cooler, darker shade as in the other paints."""
    if not isinstance(color, str):
        return color
    return color, w.between({"tint": color}, {"tint": "#7a6480"}, .28)["tint"]


# ------------------------------------------------------------------ character
def _expressions(f, eyes, brows):
    """Eyes, brows and mouths of the four expressions; f.faces: expression -> objects. The rig's own `extras` stay switchable by name."""
    ink = lambda pts, width, color: f.ink("Head", pts, width, "head", color)       # noqa: E731
    wide = []
    for s in (-1, 1):
        p = f.surface("Head", .062 * s, .899)
        wide += [f.rigid(w.blob("EyeWide", p, (.0160, .0065, .0230), w.flat("EyeInk", "#33231b"), line=0, seg=18, rings=12), "head"),
                 f.rigid(w.blob("GlintWide", p + Vector((.0045, -.0062, .0085)), (.0048, .002, .0060), w.flat("Glint", "#ffffff"), line=0, seg=10, rings=8), "head")]
    f.extras["eyes_happy"] = [ink([(.044 * s, .888), (.053 * s, .901), (.063 * s, .905), (.073 * s, .901), (.082 * s, .888)], .0048, "#33231b") for s in (-1, 1)]
    f.extras["eyes_closed"] = [ink([(.042 * s, .899), (.051 * s, .889), (.063 * s, .885), (.075 * s, .889), (.084 * s, .899)], .0046, "#33231b") for s in (-1, 1)]
    f.extras["eyes_wide"] = wide
    f.extras["brows_up"] = [ink([(.031 * s, .950), (.050 * s, .9585), (.070 * s, .948)], .0034, BROW) for s in (-1, 1)]
    f.extras["brows_sad"] = [ink([(.040 * s, .954), (.062 * s, .945), (.085 * s, .930)], .0036, BROW) for s in (-1, 1)]
    f.extras["frown"] = [ink([(-.028, .797), (-.015, .807), (0, .810), (.015, .807), (.028, .797)], .0036, LIP)]
    for name, objs in f.extras.items():
        for o in objs:
            o.hide_render = o.hide_viewport = name != "smile"
    x = f.extras
    f.faces = {"neutral": eyes + brows + x["smile"], "happy": x["eyes_happy"] + x["brows_up"] + x["laugh"],
               "sad": eyes + x["brows_sad"] + x["frown"], "surprised": x["eyes_wide"] + x["brows_up"] + x["oh"], "asleep": x["eyes_closed"] + brows + x["smile"]}


def child(name="Child", at=(0, 0, 0), turn=0.0, hairdo="braids", outfit="dungarees", skin=("#e2b48c", "#d39a78"), blush="#e58f7c",
          hair=("#6b4430", "#8a6650"), top=("#fbf0d9", "#d8c2a8"), trousers=("#7391bd", "#7480ab"), shoes=("#d9a65a", "#b98658"), cuffs=None):
    """The child as a rig (scripts/rig.py), about 1 m tall. hairdo: braids or curls; outfit: dungarees or jumper."""
    braids = hairdo == "braids"
    bones = [("hips", (0, 0, .40), (0, 0, .50), None), ("spine", (0, 0, .50), (0, 0, .67), "hips"),
             ("head", (0, 0, .70), (0, 0, 1.02), "spine")]
    for s, n in ((-1, "R"), (1, "L")):
        bones += [(f"arm{n}", (.095 * s, 0, .645), (.200 * s, 0, .565), "spine"), (f"fore{n}", (.200 * s, 0, .565), (.295 * s, -.012, .490), f"arm{n}"),
                  (f"hand{n}", (.295 * s, -.012, .490), (.340 * s, -.020, .452), f"fore{n}"),
                  (f"leg{n}", (.06 * s, 0, .39), (.066 * s, -.005, .22), "hips"), (f"shin{n}", (.066 * s, -.005, .22), (.068 * s, .005, .055), f"leg{n}"),
                  (f"foot{n}", (.068 * s, .005, .055), (.075 * s, -.09, .025), f"shin{n}"),
                  (f"eye{n}", (.066 * s, -.15, .885), (.066 * s, -.15, .915), "head")]
        if braids:
            bones += [(f"braid{n}", (.165 * s, .03, .86), (.215 * s, .03, .76), "head"), (f"braidtip{n}", (.215 * s, .03, .76), (.225 * s, .02, .66), f"braid{n}")]
    f = Rig(name, bones, at, turn)
    skin_mat = w.wash("Skin", *pair(skin), 3, bloom=.35, blush=blush)
    top_mat, trousers_mat = w.wash("Top", *pair(top), 6), w.wash("Trousers", *pair(trousers), 6)
    shoe, hair_mat = w.wash("Shoe", *pair(shoes), 8), w.wash("Hair", *pair(hair), 8, bloom=.4, paper=.25)

    f.fused("Head", [("b", (0, 0, .885), (.158, .15, .155)), ("b", (0, -.035, .825), (.115, .105, .085)), ("t", [(0, .01, .66), (0, .005, .78)], [.042, .045]),
                     ("b", (0, -.152, .858), (.017, .017, .015))]
            + both(lambda s: [("b", (.092 * s, -.06, .84), (.058, .06, .05)), ("b", (.156 * s, .01, .872), (.022, .03, .038))][:1 if braids else 2]),        # braids: the ears are under the hair
            skin_mat, ["head"], voxel=.006, smooth=5,
            blush=lambda x, y, z: clamp(1.25 - math.dist((abs(x), z), (.093, .838)) / .036) if y < -.03 else 0.0)
    eyes, brows = [], []
    for s, n in ((-1, "R"), (1, "L")):
        p = f.surface("Head", .062 * s, .897)
        eyes += [f.rigid(w.blob("Eye", p, (.0125, .006, .0185), w.flat("EyeInk", "#33231b"), line=0, seg=18, rings=12), f"eye{n}"),
                 f.rigid(w.blob("Glint", p + Vector((.004, -.0058, .0065)), (.0036, .002, .0045), w.flat("Glint", "#ffffff"), line=0, seg=10, rings=8), f"eye{n}")]
        brows.append(f.ink("Head", [(.044 * s, .938), (.064 * s, .946), (.084 * s, .937)], .0032, "head", BROW))
        f.rigid(w.blob("Hand", (.318 * s, -.016, .471), (.026, .024, .036), skin_mat, rot=(0, -.90 * s, 0), line=f.line * .8, seg=20, rings=14), f"hand{n}")
        f.rigid(w.blob("Thumb", (.303 * s, -.041, .470), (.0115, .013, .021), skin_mat, rot=(.3, -.35 * s, 0), line=f.line * .6, seg=14, rings=10), f"hand{n}")
    f.ink("Head", [(-.012, .853), (-.004, .8465), (.008, .848), (.013, .856)], .0026, "head", "#a8644c")
    f.extras["smile"] = [f.ink("Head", [(-.038, .812), (-.02, .799), (0, .795), (.02, .799), (.038, .812)], .0034, "head", "#8a4a3c")]
    mouth = w.wash("Mouth", "#a8574c", "#8a4a48", 8)
    f.extras["oh"] = [f.rigid(w.blob("MouthOh", f.surface("Head", 0, .803), (.0135, .006, .0175), mouth, line=.003, seg=18, rings=12), "head")]
    f.extras["laugh"] = [f.rigid(w.blob("MouthLaugh", f.surface("Head", 0, .803), (.027, .0045, .016), mouth, line=.0022, taper=-.5, seg=24, rings=14), "head")]
    _expressions(f, eyes, brows)

    leg = lambda s, r0, r1, low: [("t", [(.055 * s, 0, .41), (.066 * s, -.005, .22), (.068 * s, .003, low)], [r0, r1, r1 * 1.05])]
    legs = lambda *a: {("legL", "shinL"): leg(1, *a), ("legR", "shinR"): leg(-1, *a)}
    sleeve = lambda s: [("t", [(.085 * s, 0, .645), (.140 * s, 0, .611), (.200 * s, 0, .565), (.284 * s, -.010, .499)], [.043, .043, .040, .036])]
    sleeves = {("armL", "foreL"): sleeve(1), ("armR", "foreR"): sleeve(-1)}
    if outfit == "jumper":
        f.fused("Trousers", {("hips",): [("b", (0, 0, .42), (.108, .09, .075))], **legs(.057, .047, .085)}, trousers_mat)
        f.fused("Top", {("hips", "spine"): [("b", (0, 0, .50), (.128, .106, .10)), ("b", (0, 0, .59), (.108, .088, .11)), ("t", [(-.03, 0, .685), (.03, 0, .685)], [.046, .046])], **sleeves}, top_mat)
        for s, n in ((-1, "R"), (1, "L")):
            f.rigid(w.blob("Cuff", (.281 * s, -.010, .501), (.039, .037, .016), w.wash("Cuff", *pair(cuffs or top), 6), rot=(0, -.90 * s, 0), line=f.line * .8, seg=20, rings=12), f"fore{n}")
    else:
        f.fused("Shirt", {("hips", "spine"): [("b", (0, 0, .59), (.102, .083, .105)), ("t", [(-.03, 0, .685), (.03, 0, .685)], [.045, .045])], **sleeves}, top_mat)
        f.fused("Trousers", {("hips", "spine"): [("b", (0, 0, .44), (.116, .096, .09)), ("b", (0, -.030, .53), (.092, .066, .11))]
                + both(lambda s: [("t", [(.058 * s, -.082, .62), (.066 * s, -.05, .688), (.064 * s, .03, .69), (.05 * s, .085, .60), (.03 * s, .085, .50)], [.0135] * 5)])
                , **legs(.058, .050, .10)}, trousers_mat, voxel=.006, smooth=4)
        for s in (-1, 1):
            f.rigid(w.blob("Button", f.surface("Trousers", .055 * s, .618), (.011, .005, .011), w.wash("Button", "#f0cf7a", "#c99c5c", 9), line=f.line * .6, seg=14, rings=8), "spine")
        f.ink("Trousers", [(-.042, .575), (-.038, .535), (0, .524), (.038, .535), (.042, .575)], .0026, "spine")
    for s, n in ((-1, "R"), (1, "L")):
        f.fused(f"Shoe{n}", [("b", (.07 * s, .0, .035), (.040, .048, .035)), ("b", (.076 * s, -.055, .030), (.043, .058, .030))], shoe, [f"foot{n}"], voxel=.006, smooth=4)

    rng = random.Random(3)
    if not braids:                                               # short curls
        lumps = [("b", (0, .028, .925), (.160, .148, .140))]
        for i in range(70):
            a, e = i * 2.39996, rng.uniform(-.25, 1.45)
            v = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
            q = Vector((0, .022, .925)) + Vector((v.x * .160, v.y * .150, v.z * .150))
            if q.y < -.055 and q.z < .985:
                continue
            r = rng.uniform(.030, .043)
            lumps.append(("b", tuple(q), (r, r, r)))
        for x, z in ((-.085, .995), (-.04, 1.0), (.01, 1.008), (.055, .998), (.095, .988)):
            lumps.append(("b", (x, -.112, z), (.034, .030, .030)))
        f.fused("Hair", lumps, hair_mat, ["head"], voxel=.007, smooth=2)
        for i in range(16):                                      # small pen curls
            a, e = i * 2.1, .35 + (i % 4) * .25
            c = Vector((math.cos(a) * math.cos(e) * .19, -abs(math.sin(a)) * math.cos(e) * .18, .93 + math.sin(e) * .165))
            f.fur("Hair", [(c, (math.cos(a * 3), 0, math.sin(a * 3)))], .028, .0016, ["head"])
    else:                                                        # parted hair with two plaits
        f.fused("Hair", [("b", (0, .030, .918), (.166, .150, .148)), ("b", (0, .070, .850), (.138, .098, .105)), ("b", (0, .075, .785), (.095, .060, .055))]
                + both(lambda s: [("t", [(.012 * s, -.112, 1.012), (.075 * s, -.122, .990), (.13 * s, -.085, .945), (.158 * s, -.02, .89)], [.028, .032, .032, .026]),
                                  ("b", (.158 * s, .03, .868), (.030, .036, .034))]),
                hair_mat, ["head"], voxel=.006, smooth=4)
        for s, n in ((-1, "R"), (1, "L")):
            pts = [(.185 * s, .032, .835), (.203 * s, .032, .797), (.214 * s, .031, .760), (.220 * s, .028, .724), (.223 * s, .025, .692)]
            f.fused(f"Braid{n}", [("b", p, (r, r * .85, .027)) for p, r in zip(pts, (.032, .034, .032, .029, .024))], hair_mat, [f"braid{n}", f"braidtip{n}"], voxel=.005, smooth=1)
            f.rigid(w.blob("Tie", (.224 * s, .023, .668), (.020, .018, .011), top_mat, line=f.line * .7, seg=16, rings=10), f"braidtip{n}")
            f.fused(f"Tuft{n}", [("t", [(.224 * s, .022, .66), (.228 * s, .018, .625)], [.017, .007])], hair_mat, [f"braidtip{n}"], voxel=.005, smooth=1)
        f.fur("Hair", [((.05 * s * k, -.10 + .03 * k, 1.03), (.8 * s, .1, -.5)) for s in (-1, 1) for k in (.6, 1.2, 1.9)], .06, .0016, ["head"])
    # child's proportions: short legs, big head
    def grow(v):
        z = v.z if v.z < .07 else .07 + (v.z - .07) * .74 if v.z < .40 else v.z - .0858
        k = 1.13 if v.z > .72 else 1 + .13 * max(0, (v.z - .69) / .03)
        return Vector((v.x * k, v.y * k, .6142 + (z - .6142) * k if v.z > .70 else z)) if v.z > .69 and abs(v.x) < .30 else Vector((v.x, v.y, z))
    f.warp(grow)
    return f


class Joint:
    """One joint of the shared format, driving bones of the rig. Rotation and location count in the figure's own axes, from the standing pose."""
    def __init__(self, rig, side="", kind=""):
        self.rig, self.side, self.kind = rig, side, kind
        self.rotation_euler, self.location = [0.0, 0.0, 0.0], (0.0, 0.0, 0.0)
        if kind == "leg":
            hip, knee, ankle = (Vector(rig.rig.data.bones[b + side].head_local) for b in ("leg", "shin", "foot"))
            self.thigh, self.shin = (knee - hip).length, (ankle - knee).length

    def angles(self):
        x, y, z = (math.degrees(a) for a in self.rotation_euler)
        s = 1 if self.side == "L" else -1
        if self.kind == "arm":                               # hangs beside the body, the elbow a little bent
            return {f"arm{self.side}": (x, y + 34 * s, z, "YXZ"), f"fore{self.side}": (-6 + min(0, x) * .25, 0, -10 * s)}
        if self.kind == "leg":                               # lifting the foot bends the knee; the sole stays level
            a, b = self.thigh, self.shin
            d = min(a + b, max(abs(a - b) + 1e-4, a + b - self.location[2]))
            hip = math.degrees(math.acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d)))))
            knee = 180 - math.degrees(math.acos(max(-1, min(1, (a * a + b * b - d * d) / (2 * a * b)))))
            return {f"leg{self.side}": (x - hip, y, z), f"shin{self.side}": (knee, 0, 0),
                    f"foot{self.side}": (max(-35, min(35, -(x - hip + knee))), 0, 0)}
        return {self.kind: (x, y, z)}

    def keyframe_insert(self, _path, frame, index=-1):        # a bone is always keyed whole
        self.rig.pose(self.angles(), frame)


class Figure(SharedFigure):
    """Shared format on a soft skinned body. `rig` gives access to every bone (rig.pose, rig.place, rig.world)."""
    def __init__(self, rig):
        self.rig = rig
        joints = {"body": Joint(rig, kind="spine"), "head": Joint(rig, kind="head")}
        for side, n in (("l", "R"), ("r", "L")):             # l/r as seen by the camera, the bones count from the figure
            joints["arm_" + side], joints["leg_" + side] = Joint(rig, n, "arm"), Joint(rig, n, "leg")
        super().__init__(rig.rig, joints, rig.faces, leg=joints["leg_l"].thigh + joints["leg_l"].shin)
        self.pose(1, **{n: 0 for n in joints})

    def walk(self, start, end, to, swing=28.0, lift=0.04):
        super().walk(start, end, to, swing, lift)
        if "braidL" in self.rig.bones:                       # the braids swing a little behind the steps
            for f in range(start, end + 1):
                k = min(1, (f - start) / 4, (end - f) / 4)
                a = math.sin((f - start) * .9 - .8)
                self.rig.pose({f"{b}{n}": (k * (10 + 8 * a) * c, 0, 0) for n in "LR" for b, c in (("braid", 1), ("braidtip", .6))}, f)


def figure(name, pos=(0, 0, 0), **look):
    """A picture-book child about 1 m tall that faces the camera; `look` = the options of child(). Returns a Figure."""
    return Figure(child(name, pos, 0.0, **look))


# ------------------------------------------------------------------ set
MOODS = {"day": {}, "evening": w.EVENING,
         "night": dict(sky_top="#4a5a7e", sky_low="#94a0ba", cloud="#66738f", hill="#55677c", water="#5f7390", ground="#74887c", tint="#aebce0", sky_white=0.1)}


def stage(mood="day"):
    """Meadow with grass and flowers, washed hills, wet sky, soft light and the paper finish. Call it first in build(): it clears the paint
    values of an earlier scene. For light per shot call w.variants_by_shot() afterwards."""
    w.reset()
    h.sky("#ffffff", 0.45)
    h.sun(source=(0.45, -0.65, 0.75), strength=3.0, color="#ffffff", softness=8)
    n, m, verts, faces = 120, 60, [], []
    for j in range(m + 1):
        for i in range(n + 1):
            x, y = -45 + 90 * i / n, -6 + 53 * (j / m) ** 2
            verts.append((x, y, -.01 + max(0, y - 8) / 30 * 1.2 * (noise.noise((x * .07, y * .07, 5)) + .25)))
            if i and j:
                a = j * (n + 1) + i
                faces.append((a - n - 2, a - n - 1, a, a - 1))
    w.mesh("Meadow", verts, faces, w.wash("Meadow", "#b7bf84", "#9fae7c", .45, param="ground", bloom=.5))
    w.backdrop(90, -75, 75, -6, 62)
    w.hills("HillFar", 70, -62, 62, -1, 11, w.layer_material("HillFar", "hill", .45), 3, .6)
    w.hills("HillMid", 60, -55, 55, -1, 7, w.layer_material("HillMid", "hill", .2), 11)
    w.hills("HillNear", 50, -48, 48, -1, 3.4, w.layer_material("HillNear", "hill"), 23, 2.0)
    rng = random.Random(6)
    blade = [w.wash("Grass1", "#9fae6c", "#879a6c", 3), w.wash("Grass2", "#8aa274", "#738c74", 3)]
    petals = [w.wash("Flower1", "#fbf3df", "#e0cdb8", 8), w.wash("Flower2", "#f0cf72", "#d5a860", 8), w.wash("Flower3", "#b7a6cf", "#9488b5", 8)]
    for i in range(330):                                                 # the walking line (y around 0) stays free
        x, y = rng.uniform(-5, 5), rng.choice((rng.uniform(-1.3, -.35), .45 + 9 * rng.random() ** 1.5))
        k = rng.uniform(.04, .10)
        w.tube("Grass", [(x, y, -.01), (x + .01, y, k * .7), (x + rng.uniform(-.05, .05), y, k + .04)], [.006, .0045, .0015], rng.choice(blade), 0, seg=5)
    for i in range(45):
        x, y, z = rng.uniform(-5, 5), rng.uniform(.9, 7), rng.uniform(.07, .13)
        w.tube("Stem", [(x, y, -.02), (x + .008, y, z * .5), (x, y, z)], [.004, .004, .003], blade[0], 0, seg=5)
        w.blob("Flower", (x, y, z), (.026, .023, .021), rng.choice(petals), line=.0025, seg=12, rings=8)
    if mood == "night":
        w.blob("Moon", (13, 85, 26), (2.6, .1, 2.6), w.flat("Moon", w.PAPER), line=0)
    w.paper_finish()
    w.variants_by_shot([{"dur": 1.0, "style": MOODS[mood]}])


def tree(pos, size=1.0, leaves=("#9db878", "#7f9f7c"), leaves2=("#8fb07a", "#76987c"), trunk=("#a58468", "#86696a")):
    """A tree with a crown of soft tufts, about 1.5 m tall at size 1."""
    x, y, z = pos
    k = .42 * size
    w.tube("Trunk", [(x - .10 * k, y, z - .05 * k), (x, y, z + .5 * k), (x + .05 * k, y, z + 1.3 * k), (x - .02 * k, y, z + 2.3 * k)],
           [.30 * k, .21 * k, .18 * k, .15 * k], w.wash("Bark", *pair(trunk), 1.6 / k, bloom=.6), .012 * max(k, .5))
    leaf = [w.wash("Crown1", *pair(leaves), 1.0 / k, bloom=.45), w.wash("Crown2", *pair(leaves2), 1.0 / k, bloom=.45)]
    rng = random.Random(5)
    for i in range(15):                                                  # many soft tufts, back to front
        a, q, r = i * 2.39996, math.sqrt((i + .5) / 15), rng.uniform(.50, .66) * k
        w.blob("Crown", (x + 1.25 * k * q * math.cos(a), y + (.5 - .05 * i) * k, z + (2.85 + .62 * q * math.sin(a)) * k), (r, r * .7, r * .8), leaf[i % 2], line=.011 * max(k, .5))
