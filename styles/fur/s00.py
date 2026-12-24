"""Example scene S00 (trial run for the fur kit and build.py; not needed for the film and may be deleted).

Shows the two things every scene needs: SHOTS and build(). A small round animal with fur, eyes, lids, ears and whiskers turns its head.
Fur looks clearly better with Cycles:  cd ~/repos/<FILM> && ./film stills S00 --engine cycles
"""
import bpy
import numpy as np
from mathutils import Vector

from scripts import scene_helpers as h
from scripts.furkit import Animal, Cone, Ellipsoid, eye_material, make_material, noise, smoothstep

SHOTS = [
    {"id": "S00-01", "dur": 1.0, "cam": (0.75, -0.55, 0.30), "target": (0.02, 0, 0.12), "lens": 55},
    {"id": "S00-02", "dur": 1.0, "cam": (0.55, -0.20, 0.22), "target": (0.08, 0, 0.16), "lens": 75},
]

BROWN, CREAM = np.array([.36, .17, .06]), np.array([.85, .72, .55])
EYE_R = 0.013
EYES = {s: (Vector((.150, .034 * s, .182)), Vector((1, .35 * s, .08)).normalized()) for s in (1, -1)}


def color(p):
    """Coat colour per point in rest pose: brown with a light muzzle, chest and belly."""
    light = np.maximum(smoothstep(.13, .07, p[:, 2]), smoothstep(.055, .030, np.linalg.norm(p - np.array([.18, 0, .145]), axis=1)))
    c = BROWN * (1 + 0.2 * noise(p, 40))[:, None]
    return np.clip(c + (CREAM - c) * light[:, None], 0, 1)


def eye_distance(p):
    return np.min([np.linalg.norm(p - np.array(m), axis=1) for m, _ in EYES.values()], axis=0)


def build():
    animal = Animal("Pip", seed=3)
    # every basic shape belongs to one bone; the skin weights follow from that
    shapes = [Ellipsoid("body", (-.02, 0, .085), (.11, .085, .08), .03),
              Ellipsoid("head", (.105, 0, .17), (.070, .064, .060), .03),
              Ellipsoid("head", (.160, 0, .150), (.032, .030, .024), .015),
              Cone("body", (-.11, 0, .08), (-.17, 0, .12), .022, .012, .02)]
    for s in (1, -1):
        shapes += [Ellipsoid("body", (.055, .050 * s, .022), (.032, .022, .022), .015),
                   Ellipsoid("body", (-.075, .060 * s, .030), (.045, .028, .030), .02)]
    bones = {"body": ((-.08, 0, .08), (.06, 0, .10), None), "head": ((.07, 0, .14), (.16, 0, .17), "body")}
    for s, side in ((1, "L"), (-1, "R")):                                # one bone per lid, so that the eyes can open and close
        center, gaze = EYES[s]
        bones["lid" + side] = (center, center + gaze * .025, "head")
        bones["ulid" + side] = (center, center + gaze * .020, "head")
    animal.skeleton(bones)
    cuts = [Ellipsoid("head", m, EYE_R + .0004, .004) for m, _ in EYES.values()]       # sockets for the eyes
    animal.body(shapes, cuts, 0.0028, color, 0.012)

    def length(p):                                             # shorter on the face, none inside the eyes
        short = np.where(p[:, 0] > .12, .006, .016)
        d = eye_distance(p)
        return np.where(d < EYE_R + .001, 0, np.minimum(short, .001 + .4 * np.maximum(d - EYE_R - .001, 0)))

    animal.fur(120000, length, lambda p, rng: np.clip(color(p) * rng.uniform(.75, 1.2, (len(p), 1)), 0, 1),
               lambda p, n: np.tile([-1.0, 0, -.4], (len(p), 1)), 0.00018, density=lambda p: 1 + 2 * (p[:, 0] > .12))

    iris = eye_material("Iris", (.20, .09, .02), (.08, .035, .01), pupil=.55, iris=1.2)
    lid = make_material("Lid", (.30, .14, .05), 0.8)
    coat = lambda p, rng: np.clip(BROWN * rng.uniform(.75, 1.2, (len(p), 1)), 0, 1)
    for s, side in ((1, "L"), (-1, "R")):
        center, gaze = EYES[s]
        animal.sphere("Eye" + side, center, EYE_R, "head", iris, gaze)
        animal.lid("Lid" + side, center, EYE_R, "lid" + side, lid, gaze, thickness=.0009, hair=(4000, .002, coat, .00012))
        animal.lid("LowerLid" + side, center, EYE_R, "ulid" + side, lid, gaze, upper=False, thickness=.0007)
        animal.ear("Ear" + side, (.085, .038 * s, .212), (-.1, .45 * s, 1), (1, .4 * s, 0), .050, .030,
                   lambda v: max(0, 1 - v * v) ** .5 + .01, .45, "head", make_material("Inner" + side, (.55, .24, .18), 0.7),
                   coat, .006, .00012, 6000)
    animal.sphere("Nose", (.191, 0, .157), .007, "head", make_material("Nose", (.30, .10, .08), 0.45), stretch=(.7, 1.1, .8))
    whiskers = [((.176, .016 * s, .146 - .004 * i), (.35 - .2 * i, s, .15 - .12 * i), .06, .18) for s in (1, -1) for i in range(3)]
    animal.strands("Whiskers", whiskers, .00012, "head", make_material("Whisker", (.9, .88, .82), 0.3))

    animal.set_lids(12, 8)
    for second, degrees in ((0.0, 0), (1.0, 0), (1.4, -28), (2.0, -28)):
        animal.rig.pose.bones["head"].rotation_quaternion = (1, 0, 0, 0)
        animal.turn("head", "z", degrees)
        animal.rig.pose.bones["head"].keyframe_insert("rotation_quaternion", frame=h.frame_at(second))

    floor_plane(make_material("Floor", (.22, .28, .35), 0.9))
    h.sky(color=(.80, .85, .95), strength=.6)
    h.sun(source=(0.6, -0.7, 0.7), strength=3.0, softness=15)
    h.lamp((-.35, .35, .45), watts=4, color=(1.0, .8, .6), size=.2)     # warm edge light from behind: shows the fur


def floor_plane(material):
    me = bpy.data.meshes.new("Floor")
    me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(material)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("Floor", me))
