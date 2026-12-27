"""Anime style kit in the format that all styles share (scripts/figure.py): figure(), stage(), tree(), aura().

    from scripts.animekit import cast as kit
    kit.stage("day")
    hero = kit.figure("Hero", pos=(-1, 0, 0))              # tall, in a jacket; build="armour": the short one; hair="mane" or "crest"
    hero.turn(90, 1); hero.walk(1, 40, to=(0, 0, 0)); hero.face("happy", 60)
Colours are "#rrggbb" as on screen, every part as (light, shadow): kit.figure("Hero", colors={"jacket": ("#d9583b", "#8c2f22")}); names of the
parts in outfits.py (JACKET, ARMOUR). Movement is held for two frames like drawings (`figure(..., hold=1)` = a new one every frame).
Besides the four shared expressions there are three for a fight: grim, teeth, shout.
Fighting scenes with free poses use the rig below, hero.rig.pose(...), with scripts/motionkit.py (held drawings, camera) and
scripts/energykit.py (aura, beams, impact flashes, lightning), both made for figures of life size: figure(..., height=1.86).
"""
import math

import bpy

from scripts import energykit as ek
from scripts import motionkit as mk
from scripts import scene_helpers as h
from scripts.animekit.moods import expressions
from scripts.animekit.outfits import armour_build, jacket_build
from scripts.animekit.stage import stage, tree  # noqa: F401  (part of the kit)
from scripts.figure import MOOD, Figure
from scripts.toonkit import V

BUILDS = {"jacket": jacket_build, "armour": armour_build}
TALL = 1.86                                                # sole to skull at scale 1, without the hair
# standing at ease: arms hang down, elbows slightly bent; the legs keep the straight rest pose
STAND = {"armR": (-0.36, 0.05, -1), "foreR": (-0.16, -0.36, -1), "armL": (0.36, 0.05, -1), "foreL": (0.16, -0.36, -1)}
# joint -> (bone it turns, bone it hangs on); l/r as seen by the camera
JOINTS = {"body": ("spine", "hips"), "head": ("neck", "chest"), "arm_l": ("armR", "clavR"), "arm_r": ("armL", "clavL"), "leg_l": ("thighR", "hips"), "leg_r": ("thighL", "hips"),
          "knee_l": ("shinR", "thighR"), "knee_r": ("shinL", "thighL"), "foot_l": ("footR", "shinR"), "foot_r": ("footL", "shinL")}


def _joints(rig):
    """Puts a control bone in front of every bone in JOINTS. Its axes are those of the figure, so it behaves like the joint empties of other styles."""
    bpy.context.view_layer.objects.active = rig.ob
    bpy.ops.object.mode_set(mode="EDIT")
    edit = rig.ob.data.edit_bones
    for name, (bone, parent) in JOINTS.items():
        e = edit.new("joint_" + name)
        e.head = edit[bone].head
        e.tail = e.head + type(e.head)((0, 0.05, 0))
        e.roll, e.use_deform, e.parent = 0, False, edit[parent]
        edit[bone].parent = e
    bpy.ops.object.mode_set(mode="OBJECT")
    out = {name: rig.ob.pose.bones["joint_" + name] for name in JOINTS}
    for joint in out.values():
        joint.rotation_mode = "XYZ"
    return out


class Fighter(Figure):
    """Figure on one armature: joints are its control bones; also knee_l/r (positive = bent) and foot_l/r (positive = toes down)."""

    def __init__(self, rig, faces, hold=2):
        self.rig, self.hold = rig, hold
        size = rig.ob.scale.x
        super().__init__(rig.ob, _joints(rig), faces, leg=(rig.j["hipL"].z - rig.j["anL"].z) * size)      # hip to ankle: the foot stays flat

    def _held(self):
        """Every movement in held drawings; root and legs change in the same frames, so feet do not slide."""
        for fc in h.iter_fcurves(self.root):
            if self.hold > 1 and not any(m.type == "STEPPED" for m in fc.modifiers):
                m = fc.modifiers.new("STEPPED")
                m.frame_step, m.frame_offset = self.hold, 1

    def pose(self, frame, **angles):
        super().pose(frame, **angles)
        self._held()

    def face(self, name, frame, mood=True):
        """neutral, happy, sad, surprised as in every style; also grim, teeth and shout (jaw and cheeks move with the last two)."""
        super().face(name, frame, mood and name in MOOD)
        for ob in self.rig.flesh:
            for block in ob.data.shape_keys.key_blocks[1:]:
                block.value = float(block.name.lower() == {"teeth": "snarl"}.get(name, name))
                block.keyframe_insert("value", frame=frame)
            for fc in h.iter_fcurves(ob.data.shape_keys):
                for point in fc.keyframe_points:
                    point.interpolation = "CONSTANT"
        self._held()

    def turn(self, degrees, frame, frames=6):
        super().turn(degrees, frame, frames)
        self._held()

    def walk(self, start, end, to, swing=26.0, bend=52.0):
        """Like Figure.walk, with knees and ankles: the free leg bends, the planted foot stays flat on the ground."""
        a = self.root.location.copy()
        distance = math.hypot(to[0] - a.x, to[1] - a.y)
        super().walk(start, end, to, swing=swing, lift=0.0)
        if distance < 1e-6 or end <= start:
            return
        steps = max(1, round(distance / (2 * self.leg * math.sin(math.radians(swing)))))                  # same phases as in Figure.walk
        reach = min(distance / (2 * self.leg * steps), math.sin(math.radians(45)))
        for f in range(start, end + 1):
            p = (f - start) / (end - start)
            u = p * steps + 0.5
            k = min(int(u), steps)
            t = u - k
            planted, free = ("l", "r") if k % 2 == 0 else ("r", "l")
            angle = math.degrees(math.asin(reach * (1 - 2 * t)))
            knee = bend * math.sin(math.pi * t) * min(1.0, p * steps * 3, (1 - p) * steps * 3)
            self._set("knee_" + planted, 0, f)
            self._set("foot_" + planted, angle, f)
            self._set("leg_" + free, -angle + 0.55 * knee, f)
            self._set("knee_" + free, knee, f)
            self._set("foot_" + free, -angle + 0.55 * knee - knee + 0.3 * knee, f)
        self._held()


# half width of every limb at scale 1: the aura is fitted around them
GIRTH = {"hips": 0.17, "spine": 0.17, "chest": 0.18, **{b + s: r for s in "LR" for b, r in (
    ("arm", 0.13), ("fore", 0.09), ("hand", 0.09), ("thigh", 0.15), ("shin", 0.13), ("foot", 0.08))}}


def _outline(hero):
    """The figure in the current frame as points (x, y, z, radius): limbs and the hair to its tips."""
    bpy.context.view_layer.update()
    ob, size, out = hero.rig.ob, hero.rig.ob.scale.x, []
    for bone, r in GIRTH.items():
        b = ob.pose.bones[bone]
        out += [(*(ob.matrix_world @ b.head.lerp(b.tail, t)), r * hero.rig.k * size) for t in (0.0, 0.5, 1.0)]
    head = ob.matrix_world @ ob.pose.bones["head"].matrix @ ob.data.bones["head"].matrix_local.inverted()
    hair = [v.co for o in ob.children if o.name.split(".")[0] in ("Hair", "Tail", "Crest", "HairCap") for v in list(o.data.vertices)[::7]]
    return out + [(*(head @ p), 0.05 * size) for p in hair]


def aura(hero, eye, start, end, color="#2fb4ff", pale="#bfeaff", power=1.0, seed=1):
    """Flame aura around the figure from frame start to end, redrawn every two frames. Call it after all movement of the figure is set.
    eye = position of the camera (it must look along y); the flame stands behind the figure and is fitted to what this camera sees."""
    size, scene = hero.rig.ob.scale.x * hero.rig.k, bpy.context.scene

    def drawing(t):                                            # drawn at life size and then scaled with the figure
        scene.frame_set(start + t)
        depth = hero.root.location.y / size + 0.75
        points = [tuple(q / size for q in p) for p in _outline(hero)]
        obs = ek.aura(points, [q / size for q in eye], t // 2, color, pale, y=depth, seed=seed, power=power)
        for ob in obs:
            ob.location, ob.scale = V(ob.location) * size, (size,) * 3
        return obs
    before = scene.frame_current
    mk.flip((start, end), drawing)
    scene.frame_set(before)


def figure(name, pos=(0, 0, 0), build="jacket", hair="short", colors=None, height=1.0, hold=2):
    """A figure in the anime style, `height` metres tall (without the hair; 1 m like in the other styles), facing the camera. build: jacket or
    armour. hair: short, mane or crest (hair.py). Returns a Figure (scripts/figure.py) with the extra joints knee_l/r and foot_l/r."""
    rig = BUILDS[build](colors, name, hair)
    faces = expressions(rig)
    rig.pose(STAND, root=pos)
    rig.ob.scale = (height / (TALL * rig.k),) * 3
    return Fighter(rig, faces, hold)
