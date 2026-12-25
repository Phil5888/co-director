"""Example scene S00: the test scene that every style shares (not needed for the film and may be deleted).

A character walks in beside a tree, turns to the camera and shows the four expressions. The scene is the same in every style,
only the kit differs, so styles can be compared. Format of the characters: scripts/figure.py.
Trial run:  cd ~/repos/<FILM> && ./film stills S00
"""
from scripts import feltkit as kit
from scripts import scene_helpers as h

STOP = (-0.12, 0, 0)                                      # where the walk ends
_CLOSE = {"dur": 1.0, "cam": (STOP[0], -2.15, 0.91), "target": (STOP[0], 0, 0.81), "lens": 80, "fstop": 2.0,
          "focus": (STOP[0], -0.2, 0.76)}
SHOTS = [
    {"id": "S00-01", "dur": 2.0, "cam": (0.0, -3.7, 1.05), "target": (0.0, 0, 0.55), "lens": 50, "stills": 2},
    {"id": "S00-02", **_CLOSE},
    {"id": "S00-03", **_CLOSE},
    {"id": "S00-04", **_CLOSE},
    {"id": "S00-05", **_CLOSE},
]


def build():
    kit.stage("day")
    kit.tree((0.68, 0.42, 0))
    hero = kit.figure("Hero", pos=(-1.05, 0, 0))
    hero.turn(90, 1)                                      # towards the right
    hero.walk(h.frame_at(0.0), h.frame_at(1.6), to=STOP)
    hero.turn(0, h.frame_at(1.95))                        # to the camera
    for second, expression in ((2.0, "neutral"), (3.0, "happy"), (4.0, "surprised"), (5.0, "sad")):
        hero.face(expression, h.frame_at(second))
