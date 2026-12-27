"""Ready characters besides the child, and what makes them act (runs in Blender): an old fisherman (sitting) and a pelican, built on rig.py.

    man = cast.fisherman(at=(-.6, 0, .24), turn=50)            # turn: 0 = towards the camera, 90 = to the right
    man.face("happy", h.frame_at(2))                           # neutral, happy, sad, surprised, asleep
    hand = man.reach("R", (-.1, -.35, .3), h.frame_at(2))      # the hand goes to a point in front of him
    bird = cast.pelican(at=(1, 0, .4), turn=-50)
    bird.wings(20, h.frame_at(3))                              # spread, 20 degrees up; None = folded
Everything of rig.py works too: pose(), rig.location and so on. Copy one of them to build another adult or animal.
"""
import math

import bpy
from mathutils import Matrix, Vector

from scripts import scene_helpers as h
from scripts import watercolor as w
from scripts.picturebook import both, pair
from scripts.rig import Figure as Rig

DARK = "#33231b"


def show(objects, visible, frame=1):
    """Objects appear or disappear at a frame."""
    for o in objects:
        o.hide_render = o.hide_viewport = not visible
        o.keyframe_insert("hide_render", frame=frame)
        o.keyframe_insert("hide_viewport", frame=frame)


def on_twos():
    """Last line of build(): everything keyed so far takes a new pose only every second frame, which looks drawn. The cameras are
    made after build() and stay smooth."""
    for o in bpy.data.objects:
        for fc in h.iter_fcurves(o):
            mod = fc.modifiers.new("STEPPED")
            mod.frame_step, mod.frame_offset = 2, 1


class Character(Rig):
    """A rig with expressions (self.faces: name -> objects), arms that reach for a point, and for birds wings and pouch."""

    def face(self, name, frame=1):
        if name not in self.faces:
            raise ValueError(f"Expression '{name}' is not one of {sorted(self.faces)}")
        on = set(self.faces[name])
        show({o for objects in self.faces.values() for o in objects} - on, False, frame)
        show(on, True, frame)

    def turn(self, degrees, frame):
        """Direction at a frame; Blender eases between two of them."""
        self.rig.rotation_euler.z = math.radians(degrees)
        self.rig.keyframe_insert("rotation_euler", frame=frame)

    def move(self, to, frame):
        """Place at a frame; Blender eases between two of them."""
        self.rig.location = to
        self.rig.keyframe_insert("location", frame=frame)

    def reach(self, side, target, frame, pole=(0, .25, -1)):
        """Brings hand "R" or "L" (of the figure) to `target`, a point in the resting shape: x to its left, -y in front, z up from its origin.
        It moves along when the torso leans. `pole` = where the elbow points. Returns the place the hand really gets to, an arm has a length."""
        s = 1 if side == "L" else -1
        shoulder, elbow0 = (Vector(self.bones[b + side][0]) for b in ("arm", "fore"))
        hand0 = (Vector(self.bones["hand" + side][0]) + Vector(self.bones["hand" + side][1])) / 2
        upper, lower = (elbow0 - shoulder).length, (hand0 - elbow0).length
        way = Vector(target) - shoulder
        dist = max(abs(upper - lower) + .01, min(upper + lower - .002, way.length))
        way.normalize()
        out = Vector((pole[0] + .45 * s, pole[1], pole[2]))
        out = (out - way * out.dot(way)).normalized()
        c = (upper * upper + dist * dist - lower * lower) / (2 * upper * dist)
        elbow = shoulder + way * upper * c + out * upper * math.sqrt(max(0, 1 - c * c))
        hand = shoulder + way * dist
        q1 = (elbow0 - shoulder).rotation_difference(elbow - shoulder)
        q2 = (hand0 - elbow0).rotation_difference(hand - elbow)
        for bone, q in (("arm" + side, q1), ("fore" + side, q1.inverted() @ q2)):
            pb = self.rig.pose.bones[bone]
            rest = pb.bone.matrix_local.to_quaternion()
            pb.rotation_quaternion = rest.inverted() @ q @ rest
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        return hand

    def held(self, point, lean=0.0):
        """Where a point returned by reach() is in the scene (inside the parent, if there is one), for a thing the hand holds. `lean` = angle of
        the bone "spine" around x at that moment."""
        base = Vector(self.bones["spine"][0])
        p = base + Matrix.Rotation(math.radians(lean), 3, "X") @ (Vector(point) - base)
        return self.rig.matrix_basis @ p

    def wings(self, angle=None, frame=1):
        """Bird: spread wings at an angle (degrees above level), or None = folded, standing."""
        fly = angle is not None
        show(self.extras["spreadL"] + self.extras["spreadR"], fly, frame)
        show(self.extras["foldL"] + self.extras["foldR"], not fly, frame)
        a, legs = angle or 0, -50 if fly else 0
        self.pose({"wingL": (0, -a, 0), "wingR": (0, a, 0), "tipL": (0, a * .5, 0), "tipR": (0, -a * .5, 0), "legL": (legs, 0, 0), "legR": (legs, 0, 0)}, frame)

    def fly(self, start, end, to, beats=2.4, height=0.0):
        """Bird: flaps from where it is to `to`, `height` = arc above the straight line; it lands with folded wings. Turn it first."""
        a, b = self.rig.location.copy(), Vector(to)
        for f in range(start, end + 1, 2):
            t = (f - start) / max(1, end - start)
            beat = math.sin(2 * math.pi * beats * (f - start) / h.FPS)
            self.wings(12 + 30 * beat, f)
            self.move(a.lerp(b, t * t * (3 - 2 * t)) + Vector((0, 0, height * 4 * t * (1 - t) + .05 * beat * min(1, 6 * t, 6 * (1 - t)))), f)
        self.wings(None, end + 2)
        self.move(b, end + 2)

    def pouch(self, full, frame=1):
        """Pelican: slim or bulging beak pouch."""
        show(self.extras["pouch"], not full, frame)
        show(self.extras["pouch_full"], full, frame)


# ------------------------------------------------------------------ fisherman
def fisherman(name="Fisherman", at=(0, 0, 0), turn=0.0, coat=("#e3b445", "#c08a4a"), cap=("#4f6f96", "#4d5680"), beard=("#f6f0e4", "#b9b3b8"),
              skin=("#dfa885", "#c98c74"), trousers=("#5f7590", "#5a607f")):
    """An old man with beard and cap, sitting: `at` is the place on the seat, his feet are 0.2 m lower. Bones like the child's, without feet and eyes."""
    bones = [("hips", (0, 0, .02), (0, 0, .12), None), ("spine", (0, 0, .12), (0, 0, .54), "hips"), ("head", (0, 0, .63), (0, 0, .98), "spine")]
    for s, n in ((-1, "R"), (1, "L")):
        bones += [(f"arm{n}", (.150 * s, 0, .515), (.262 * s, 0, .335), "spine"), (f"fore{n}", (.262 * s, 0, .335), (.345 * s, -.02, .155), f"arm{n}"),
                  (f"hand{n}", (.345 * s, -.02, .155), (.375 * s, -.03, .090), f"fore{n}"),
                  (f"leg{n}", (.085 * s, -.02, .07), (.105 * s, -.36, .09), "hips"), (f"shin{n}", (.105 * s, -.36, .09), (.105 * s, -.37, -.17), f"leg{n}")]
    f = Character(name, bones, at, turn)
    skin = w.wash("OldSkin", *pair(skin), 3, bloom=.35, blush="#e0806c")
    coat, pants = w.wash("Coat", *pair(coat), 5), w.wash("Pants", *pair(trousers), 5)
    white, cap = w.wash("Beard", *pair(beard), 6, bloom=.3), w.wash("Cap", *pair(cap), 7)
    f.fused("Pants", {("hips",): [("b", (0, 0, .07), (.165, .14, .10))],
                      ("legL", "shinL"): [("t", [(.085, -.02, .07), (.105, -.34, .09), (.105, -.37, -.15)], [.085, .072, .062])],
                      ("legR", "shinR"): [("t", [(-.085, -.02, .07), (-.105, -.34, .09), (-.105, -.37, -.15)], [.085, .072, .062])]}, pants)
    sleeve = lambda s: [("t", [(.13 * s, 0, .520), (.200 * s, 0, .440), (.262 * s, 0, .335), (.335 * s, -.018, .178)], [.066, .064, .056, .052])]   # noqa: E731
    f.fused("Coat", {("hips", "spine"): [("b", (0, -.012, .20), (.185, .160, .185)), ("b", (0, 0, .40), (.165, .125, .175)), ("t", [(-.09, 0, .525), (.09, 0, .525)], [.070, .070]),
                                         ("t", [(0, 0, .52), (0, 0, .62)], [.085, .070])],
                     ("armL", "foreL"): sleeve(1), ("armR", "foreR"): sleeve(-1)}, coat, line=1.1)
    f.ink("Coat", [(0, .46), (.004, .36), (0, .26), (.004, .14)], .0036, "spine")
    for z in (.41, .31, .21):
        f.rigid(w.blob("CoatButton", f.surface("Coat", .035, z), (.013, .006, .013), cap, line=.003, seg=14, rings=8), "spine")
    f.fused("Head", [("b", (0, 0, .82), (.128, .122, .145)), ("b", (0, -.02, .75), (.108, .10, .09)), ("t", [(0, 0, .60), (0, 0, .74)], [.06, .06]),
                     ("b", (0, -.134, .800), (.033, .034, .030))] + both(lambda s: [("b", (.128 * s, .01, .805), (.022, .028, .036))]),
            skin, ["head"], voxel=.006, smooth=4, blush=lambda x, y, z: max(0, min(1, 1.3 - math.dist((abs(x), z), (.076, .785)) / .032)) if y < -.04 else 0.0)
    f.fused("Beard", [("b", (0, -.062, .700), (.112, .080, .080)), ("b", (0, -.085, .635), (.080, .062, .085)), ("b", (.015, -.10, .575), (.045, .036, .055))]
            + both(lambda s: [("b", (.098 * s, -.030, .745), (.034, .055, .060)), ("b", (.075 * s, -.075, .665), (.045, .045, .060)), ("b", (.116 * s, .0, .80), (.018, .035, .050))]),
            white, ["head"], voxel=.006, smooth=2)
    for s in (-1, 1):
        f.rigid(w.blob("Moustache", (.040 * s, -.146, .757), (.050, .020, .021), white, rot=(0, .42 * s, 0), line=.0042, seg=22, rings=14), "head")
        f.fur("Beard", [((.05 * s * k, -.16, .66 - .03 * k), (.25 * s, 0, -1)) for k in (.5, 1.1, 1.6)], .045, .0020, ["head"])
    f.fused("Cap", [("b", (0, .008, .932), (.137, .134, .095)), ("b", (.02, .03, 1.008), (.055, .055, .030))], cap, ["head"], voxel=.007, smooth=3)
    ring = [(.141 * math.cos(a), .008 + .139 * math.sin(a), .916 + .012 * math.sin(a)) for a in (2 * math.pi * i / 20 for i in range(21))]
    f.rigid(w.tube("CapRim", ring, [.026] * 21, cap, line=.0045), "head")
    for s, n in ((-1, "R"), (1, "L")):
        f.rigid(w.blob("Hand", (.352 * s, -.024, .125), (.036, .034, .046), skin, rot=(0, -.42 * s, 0), line=.0045, seg=20, rings=14), f"hand{n}")
        f.rigid(w.blob("Thumb", (.330 * s, -.056, .128), (.014, .016, .026), skin, line=.0035, seg=14, rings=10), f"hand{n}")
    # expressions: eyes, brows (bushy white), mouths
    ink = lambda pts, width, color=DARK, part="Head": f.ink(part, pts, width, "head", color)       # noqa: E731
    eye, glint = w.flat("EyeInk", DARK), w.flat("Glint", "#ffffff")
    def eyes(k):
        out = []
        for s in (-1, 1):
            p = f.surface("Head", .050 * s, .832)
            out += [f.rigid(w.blob("Eye", p, (.0115 * k, .006, .0165 * k), eye, line=0, seg=18, rings=12), "head"),
                    f.rigid(w.blob("Glint", p + Vector((.004, -.0058, .006)), (.0036, .002, .0045), glint, line=0, seg=10, rings=8), "head")]
        return out
    def brows(z, tilt):
        return [f.rigid(w.blob("Brow", f.surface("Head", .052 * s, z) + Vector((0, -.004, 0)), (.030, .012, .0095), white, rot=(0, tilt * s, 0), line=.0032, seg=16, rings=10), "head") for s in (-1, 1)]
    mouth = w.wash("Mouth", "#a8574c", "#8a4a48", 8)
    hole = lambda size, z: [f.rigid(w.blob("Mouth", f.surface("Beard", 0, z), size, mouth, line=.0028, seg=20, rings=12), "head")]    # noqa: E731
    e, wide, bn, bu, bs = eyes(1), eyes(1.35), brows(.862, .10), brows(.874, .22), brows(.866, .42)
    arcs = [ink([(.030 * s, .826), (.040 * s, .838), (.050 * s, .842), (.060 * s, .838), (.070 * s, .826)], .0050) for s in (-1, 1)]
    shut = [ink([(.030 * s, .834), (.040 * s, .826), (.050 * s, .823), (.060 * s, .826), (.070 * s, .834)], .0046) for s in (-1, 1)]
    f.faces = {"neutral": e + bn, "happy": arcs + bu + hole((.040, .012, .026), .718), "surprised": wide + bu + hole((.018, .012, .022), .715),
               "sad": e + bs + [ink([(-.030, .712), (-.014, .722), (0, .724), (.014, .722), (.030, .712)], .0042, "#8a6a60", "Beard")], "asleep": shut + bn}
    f.face("neutral")
    return f


# ------------------------------------------------------------------ pelican
def pelican(name="Pelican", at=(0, 0, 0), turn=0.0):
    """A pelican, about 0.8 m tall; `at` is the place under its feet. wings() opens and flaps, pouch() fills the beak."""
    bones = [("body", (0, .10, .28), (0, -.10, .33), None), ("neck", (0, -.13, .38), (0, -.20, .58), "body"), ("head", (0, -.18, .62), (0, -.19, .76), "neck"),
             ("jaw", (0, -.235, .705), (0, -.50, .62), "head")]
    for s, n in ((-1, "R"), (1, "L")):
        bones += [(f"wing{n}", (.09 * s, .02, .40), (.48 * s, .02, .41), "body"), (f"tip{n}", (.48 * s, .02, .41), (.95 * s, .08, .41), f"wing{n}"),
                  (f"leg{n}", (.06 * s, .04, .20), (.06 * s, .01, .02), "body")]
    f = Character(name, bones, at, turn)
    white = w.wash("Feather", "#f7f1e6", "#a9adc0", 4, bloom=.35, second="#59627a")
    beak, pouch = w.wash("Beak", "#e8a94a", "#c47f48", 5), w.wash("Pouch", "#f0bd62", "#d08d50", 4)
    f.fused("Body", {("body",): [("b", (0, .06, .305), (.138, .230, .140), (-.18, 0, 0)), ("b", (0, .30, .285), (.070, .110, .034), (-.30, 0, 0))],
                     ("neck",): [("t", [(0, -.07, .36), (0, -.185, .43), (0, -.215, .54), (0, -.180, .66)], [.105, .072, .054, .050])],
                     ("head",): [("t", [(0, -.180, .66), (0, -.19, .73)], [.050, .056]), ("b", (0, -.200, .745), (.064, .078, .062))]}, white, voxel=.007, smooth=4)
    f.fused("Crest", [("t", [(0, -.150, .795), (.004, -.105, .800), (0, -.070, .775)], [.022, .015, .005]), ("t", [(0, -.140, .77), (-.004, -.095, .765), (0, -.070, .74)], [.022, .014, .005])],
            white, ["head"], voxel=.005, smooth=2)
    f.rigid(w.tube("BeakTop", [(0, -.245, .742), (0, -.42, .700), (0, -.60, .650), (0, -.632, .622)], [.034, .027, .018, .007], beak, line=.0045), "head")
    f.rigid(w.tube("BeakLow", [(0, -.235, .708), (0, -.42, .668), (0, -.590, .632)], [.026, .018, .009], beak, line=.0040), "jaw")
    f.extras["pouch"] = [f.rigid(w.blob("Pouch", (0, -.365, .660), (.028, .130, .040), pouch, rot=(.22, 0, 0), line=.0042), "jaw")]
    f.extras["pouch_full"] = [f.rigid(w.blob("PouchFull", (0, -.375, .600), (.072, .165, .105), pouch, rot=(.22, 0, 0), line=.0048), "jaw")]
    for s, n in ((-1, "R"), (1, "L")):
        dark = lambda x, y, z: 1.0 if abs(x) > .62 or y > .115 else 0.0                              # noqa: E731
        f.extras["spread" + n] = [f.fused("Wing" + n, {(f"wing{n}",): [("b", (.26 * s, .03, .405), (.24, .125, .034))],
                                                       (f"tip{n}",): [("b", (.60 * s, .055, .410), (.24, .105, .024)), ("b", (.86 * s, .10, .410), (.13, .065, .018))]},
                                          white, voxel=.007, smooth=3, mask=dark)]
        o = f.fused("Fold" + n, [("b", (.118 * s, .11, .325), (.040, .205, .092), (-.22, 0, 0)), ("b", (.085 * s, .30, .275), (.026, .10, .036), (-.30, 0, 0))], white, ["body"], voxel=.007, smooth=3,
                    mask=lambda x, y, z: 1.0 if y > .24 else 0.0)
        f.extras["fold" + n] = [o]
        orange = w.wash("Leg", "#dd8f52", "#b56f4c", 8)
        f.rigid(w.tube("Leg", [(.06 * s, .04, .20), (.06 * s, .035, .10), (.06 * s, .02, .015)], [.018, .014, .014], orange, line=.0035), f"leg{n}")
        f.rigid(w.blob("Web", (.065 * s, -.035, .012), (.042, .070, .011), orange, line=.0035, seg=20, rings=10), f"leg{n}")
    eye, glint = w.flat("EyeInk", DARK), w.flat("Glint", "#ffffff")
    def eyes(k):
        out = []
        for s in (-1, 1):
            p, nrm, *_ = f.trees["Body"].ray_cast(Vector((.5 * s, -.36, .765)), (Vector((0, -.205, .760)) - Vector((.5 * s, -.36, .765))).normalized())
            rot = nrm.to_track_quat("Y", "Z").to_euler()
            out += [f.rigid(w.blob("Eye", p, (.0125 * k, .006, .0155 * k), eye, rot=rot, line=0, seg=18, rings=12), "head"),
                    f.rigid(w.blob("Glint", p + nrm * .006 + Vector((.002, -.002, .006)), (.0042 * k, .0042 * k, .0045 * k), glint, line=0, seg=10, rings=8), "head")]
        return out
    e, wide = eyes(1), eyes(1.42)
    def lids(up):
        out = []
        for s in (-1, 1):
            c = Vector((.052 * s, -.236, .765))
            pts = [f.trees["Body"].find_nearest(c + Vector((0, d, z)))[0] + Vector((.002 * s, -.002, 0)) for d, z in ((-.022, up[0]), (0, up[1]), (.024, up[2]))]
            out.append(f.rigid(w.tube("Lid", pts, [.0020, .0042, .0020], eye, line=0, seg=8), "head"))
        return out
    f.faces = {"neutral": e, "pleading": wide, "happy": lids((-.006, .008, -.006)), "asleep": lids((.004, -.006, .004))}
    f.face("neutral")
    f.pouch(False)
    f.wings(None)
    return f
