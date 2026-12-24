"""Example scene S00 (trial run for the needle-felt kit and build.py; not needed for the film and may be deleted).

Shows the two things every scene needs: SHOTS and build(). A felt chick next to a felt mushroom; it hops and lands again. The second
shot is close, with a blurred background.
Trial run:  cd ~/repos/<FILM> && ./film stills S00
"""
from mathutils import Vector

from scripts import feltkit as fk
from scripts import scene_helpers as h

SHOTS = [
    {"id": "S00-01", "dur": 1.0, "cam": (0.5, -2.2, 0.95), "target": (0, 0, 0.32), "lens": 50},
    {"id": "S00-02", "dur": 1.0, "cam": (-0.45, -1.5, 0.6), "target": (-0.17, 0, 0.32), "lens": 60,
     "fstop": 1.4, "focus": (-0.2, -0.1, 0.4)},
]

YELLOW, ORANGE, RED, CREAM, GREEN = (.85, .55, .05), (.80, .25, .02), (.55, .03, .02), (.85, .75, .55), (.12, .22, .08)


def chick():
    """Returns the joint the whole figure hangs on (move this, not the meshes)."""
    root = fk.empty("Chick", (-0.2, 0, 0))
    color = fk.flat(YELLOW)
    body = fk.merged("Body", [fk.ellipsoid((0, 0, .19), (.17, .15, .16)), fk.ellipsoid((0, -.01, .40), (.12, .11, .11))], color, root)
    fk.fibres(body, 14000, color, length=.022)
    black = fk.button_material("Eye", (.01, .008, .006))
    tree = fk.bvh(body)
    for x in (-.048, .048):
        point, normal = fk.front_point(tree, x, .43)                     # sits on the surface, whatever the shape
        v, f = fk.ellipsoid(point + normal * .012, (.018,) * 3, seg=16, rings=10)
        fk.mesh_object("Eye", v, f, fk.flat((0, 0, 0)), root, black)
    point, _ = fk.front_point(tree, 0, .39)
    v, f = fk.tube([point, point + Vector((0, -.05, -.005))], [.028, .004])
    fk.mesh_object("Beak", v, f, fk.flat(ORANGE), root)
    for x in (-.07, .07):
        v, f = fk.ellipsoid((x, -.09, .025), (.045, .08, .025))
        fk.mesh_object("Foot", v, f, fk.flat(ORANGE), root)
    return root


def mushroom():
    fk.lathe("Stem", (.27, .08, 0), [(.075, 0), (.06, .1), (.05, .24)], CREAM)
    cap = fk.lathe("Cap", (.27, .08, .22), [(.02, 0), (.18, .0), (.19, .03), (.14, .11), (.07, .15), (.003, .165)], RED)
    fk.fibres(cap, 7000, fk.flat(RED), length=.018)
    for dx, dy, dz in ((-.09, -.11, .09), (.08, -.10, .09), (0, -.08, .145)):
        v, f = fk.ellipsoid((.27 + dx, .08 + dy, .22 + dz), (.028, .022, .022), seg=16, rings=10)
        fk.mesh_object("Dot", v, f, fk.flat(CREAM))


def build():
    fk.soft_box("Meadow", (0, .3, -.06), (3.2, 2.4, .12), GREEN, bevel=.05)
    fk.soft_box("Wall", (0, 1.6, .7), (3.2, .2, 1.6), (.20, .35, .50), bevel=.08)
    figure = chick()
    mushroom()

    h.sky(color=(1.0, 0.92, 0.82), strength=0.6)
    h.sun(source=(-0.55, -0.7, 0.75), strength=4.0, color=(1.0, 0.87, 0.70), softness=14)

    h.hop(figure, h.frame_at(1.2), h.frame_at(1.7), (-0.12, -0.05, 0), height=0.18)
