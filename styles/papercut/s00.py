"""Example scene S00 (trial run for the paper-cut kit and build.py; not needed for the film and may be deleted).

Shows the two things every scene needs: SHOTS and build(). A bird made of paper sheets with joints sits on a hill at night: moon glow,
grass, drifting fog; the camera travels sideways, then the bird lifts its wing and turns its head.
Trial run:  cd ~/repos/<FILM> && ./film stills S00
"""
from scripts import papercut as pc
from scripts import scene_helpers as h

SHOTS = [
    {"id": "S00-01", "dur": 1.0, "cam": (-0.45, -4.2, 0.95), "target": (-0.45, 0, 0.8), "lens": 45, "cam_to": (0.45, -4.2, 0.95), "stills": 2},
    {"id": "S00-02", "dur": 1.0, "cam": (0.1, -2.4, 0.8), "target": (0.05, 0, 0.62), "lens": 55},
]


def build():
    sky = pc.paper("Sky", (.066, .118, .158), grain=.05)
    back = pc.paper("Back", (.028, .052, .072))
    front = pc.paper("Front", (.008, .014, .022))
    body = pc.paper("Body", (.42, .36, .30))
    wing = pc.paper("Wing", (.045, .085, .13))
    beak = pc.paper("Beak", (.55, .22, .04))

    pc.sheet("Night", [(-5, -1, 0), (5, -1, 0), (5, 4, 0), (-5, 4, 0)], sky).location.y = 1.2
    pc.glow("Moonlight", (0.9, 1.1, 1.55), 0.9, (.30, .47, .57))
    pc.sheet("Moon", [(.72, 1.55), (.773, 1.677), (.9, 1.73), (1.027, 1.677), (1.08, 1.55), (1.027, 1.423), (.9, 1.37), (.773, 1.423)], body).location.y = 1.05
    pc.sheet("FarHill", [(-4, -1, 0), (-4, .5), (-1.4, .95), (1.0, .45), (4, .8), (4, -1, 0)], back).location.y = .7
    pc.drift(pc.fog("Fog", (0, .5, .35), 9, 1.3, (.085, .16, .22)), 1, 48, 1.0)
    pc.sheet("Hill", [(-4, -1, 0), (-4, .05), (-1.2, .15), (0, .38), (1.3, .12), (4, .2), (4, -1, 0)], front).location.y = .1
    pc.grass("Grass", 0, .02, .1, 7, front, seed=3, height=.28)

    # the bird: every sheet hangs on its parent and turns around its own pivot
    torso = pc.sheet("Torso", [(-.36, .62), (-.2, .78), (.1, .76), (.26, .62), (.14, .42), (-.14, .4)], body, pivot=(0, .42))
    pc.sheet("Tail", [(-.28, .62, 0), (-.56, .80, 0), (-.50, .66), (-.58, .56, 0), (-.28, .52, 0)], wing, layer=-1, pivot=(-.28, .58), parent=torso)
    head = pc.sheet("Head", [(.0, .84), (.12, 1.0), (.32, .94), (.34, .76), (.18, .68), (.04, .72)], body, layer=1, pivot=(.14, .72), parent=torso)
    pc.sheet("Beak", [(.32, .90, 0), (.48, .84, 0), (.32, .80, 0)], beak, layer=0, pivot=(.32, .85), parent=head)
    pc.sheet("Eye", [(.22, .90), (.25, .87), (.22, .84), (.19, .87)], front, layer=2, pivot=(.22, .87), parent=head)
    flap = pc.sheet("WingNear", [(-.24, .66), (-.02, .70), (.10, .62), (-.06, .50), (-.34, .46, 0)], wing, layer=2, pivot=(.06, .64), parent=torso)
    for x in (-.06, .08):
        pc.sheet("Leg", [(x - .012, .44, 0), (x + .012, .44, 0), (x + .012, .30, 0), (x - .012, .30, 0)], beak, layer=-1,
                 pivot=(x, .42), parent=torso)

    for second, wing_deg, head_deg in ((0.0, 0, 0), (0.9, 0, 0), (1.2, 35, -10), (1.5, -5, 8), (1.9, 0, 0)):
        f = h.frame_at(second)
        for ob, deg in ((flap, wing_deg), (head, head_deg)):
            pc.turn(ob, deg)
            ob.keyframe_insert("rotation_euler", frame=f)

    h.sky(color=(.62, .80, 1.0), strength=.9)
    h.sun(source=(-0.5, -0.8, 0.7), strength=1.2, color=(.70, .86, 1.0), softness=4)
    h.lamp((-0.5, -1.2, 1.3), watts=14, color=(1.0, .75, .45), size=.3)
