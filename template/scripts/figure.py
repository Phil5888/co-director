"""The character format that all style kits share (runs in Blender): joints, four expressions, turning and walking.

A kit's `figure(...)` returns a Figure. A scene then only says what happens, the same way in every style:
    hero = kit.figure("Hero", pos=(-1, 0, 0))
    hero.turn(90, h.frame_at(0))                          # 0 = towards the camera, 90 = to the right, -90 = to the left
    hero.walk(h.frame_at(0), h.frame_at(2), to=(0, 0, 0))
    hero.face("happy", h.frame_at(2.5))                    # neutral, happy, sad, surprised
    hero.carry(can, 1, arms=("arm_l",))                    # holds an object; hero.release(h.frame_at(3)) lets go
Joints: body, head, arm_l, arm_r, leg_l, leg_r (l/r as seen by the camera). Own movement: hero.pose(frame, head=10, arm_r=60).
Angles in degrees: arms and legs positive = forwards, head and body positive = bowed. With _turn or _tilt behind the name a joint moves the
other two ways: pose(frame, head_turn=30, head_tilt=-8, arm_r_tilt=70); turn positive = to the right in the picture (as seen by the camera, figure
facing it), tilt positive = leaning to the right, for arms and legs = out to the side. These two take 8 frames up to the given one, hold until the
next one and go back with 0.
"""
import math

import bpy
from mathutils import Matrix, Vector

from scripts import scene_helpers as h

FACES = ("neutral", "happy", "sad", "surprised")
# body language that goes with each expression (added to the head and arm joints); an expression of your own needs no entry here
MOOD = {"neutral": {}, "happy": {"head": -6, "arm_l": 14, "arm_r": 14}, "sad": {"head": 11},
        "surprised": {"head": -10, "arm_l": 30, "arm_r": 30}}
LIMBS = ("arm_l", "arm_r", "leg_l", "leg_r")


class Figure:
    def __init__(self, root, joints, faces, leg, side_view=False):
        """root: empty at the feet; joints: name → object; faces: expression → objects shown for it;
        leg: hip to sole in metres; side_view: a flat figure seen from the side (turns by mirroring, joints turn around y)."""
        self.root, self.joints, self.faces, self.leg, self.side_view = root, joints, faces, leg, side_view
        self._axis = 1 if side_view else 0
        self._sideways = {}                                    # joint, axis → frame of the last turn or tilt
        self._carried, self._holds = {}, []                    # arm → [from frame, up to frame or None, angle]; what is carried
        self._rest = {n: (tuple(o.rotation_euler), tuple(o.location)) for n, o in joints.items()}
        self.face("neutral", 1, mood=False)

    def _set(self, name, angle, frame):
        """Sets and keys one axis only, so that face() or walk() do not undo a turned head."""
        name, way = (name[:-5], name[-4:]) if name.endswith(("_turn", "_tilt")) else (name, "")
        joint = self.joints[name]
        if way and self.side_view:                          # a flat figure
            raise NotImplementedError(f"{name}_{way} does not work with this style kit: its joints only bend forwards and back")
        axis = {"": self._axis, "tilt": 1, "turn": 2}[way]
        if way:                                             # moves there within the last frames before `frame`, and holds up to then
            begin, before = max(1, frame - 8), self._sideways.get((name, axis), 0)
            if before < begin < frame:
                joint.keyframe_insert("rotation_euler", index=axis, frame=begin)
            self._sideways[name, axis] = frame
        back = name in LIMBS if not way else way == "tilt" and name in ("arm_r", "leg_r")
        joint.rotation_euler[axis] = self._rest[name][0][axis] + math.radians(-angle if back else angle)
        joint.keyframe_insert("rotation_euler", index=axis, frame=frame)

    def _free(self, name, angle, frame):
        """As _set, but an arm that carries something stays where carry() put it (walking and moods do not move it)."""
        for start, end, carried in self._carried.get(name, ()):
            if start <= frame and (end is None or frame <= end):
                angle = carried
        self._set(name, angle, frame)

    def _grip(self, arms, angle, offset):
        """The empty that a carried thing follows: at the end of the raised arm, or between two."""
        arm = self.joints[arms[0]]
        if not isinstance(arm, bpy.types.Object):           # kits that move bones instead of objects (anime2, watercolor)
            raise NotImplementedError("carry() does not work with this style kit yet: its arms are bones, not objects")
        grip = bpy.data.objects.new(f"{self.root.name}_grip", None)
        for collection in arm.users_collection:
            collection.objects.link(grip)
        grip.parent = arm
        turn = Matrix.Rotation(math.radians(angle), 3, "XY"[self._axis])            # undoes the raised arm for the offset
        point = turn @ Vector(offset) + Vector((0, 0, -0.9 * _length(arm, self.leg)))
        point.x += sum(self._rest[a][1][0] - self._rest[arms[0]][1][0] for a in arms) / len(arms)
        grip.location = point
        return grip

    def carry(self, thing, frame, arms=("arm_r",), angle=55.0, offset=(0, 0, 0)):
        """Carries `thing` (an object without a parent) from `frame` on: in the hand of one arm, or between the hands with
        arms=("arm_l", "arm_r"). The arms stay at `angle` through walk() and face() until release(); pose() still moves them.
        Call it before the walk() and face() calls that happen while the thing is carried. The thing stays upright, turns with the figure and
        keeps its own rotation on top, so it can still be tipped; `offset` (metres; x right, -y forwards, z up, as for a
        figure facing the camera) moves it from the hand to where its origin belongs. Its location keys count again after release()."""
        grip = self._grip(arms, angle, offset)
        for name in arms:
            self.joints[name].keyframe_insert("rotation_euler", index=self._axis, frame=max(1, frame - 6))
            self._set(name, angle, frame)
            self._carried.setdefault(name, []).append([frame, None, angle])
        follow = thing.constraints.new("COPY_LOCATION")
        follow.target = grip
        added = [follow]
        if not self.side_view:                              # a flat figure turns by mirroring: nothing to copy
            spin = thing.constraints.new("COPY_ROTATION")
            spin.target, spin.use_x, spin.use_y, spin.mix_mode = self.root, False, False, "ADD"
            added.append(spin)
        for constraint in added:
            _switch(thing, constraint, frame, True)
        self._holds.append((thing, tuple(arms), added))

    def release(self, frame, thing=None):
        """Lets go at `frame` (of one thing, or of everything): the arms come down, and the thing is at its own location again,
        so set or key that (e.g. on the ground)."""
        for held in [x for x in self._holds if thing is None or x[0] == thing]:
            self._holds.remove(held)
            for constraint in held[2]:
                _switch(held[0], constraint, frame, False)
            for name in held[1]:
                if not any(name in other[1] for other in self._holds):
                    span = self._carried[name][-1]
                    span[1] = frame
                    self._set(name, span[2], frame)
                    self._set(name, 0, frame + 6)

    def pose(self, frame, **angles):
        """Sets joints at a frame, e.g. pose(48, head=10, head_turn=30, arm_r=60)."""
        for name, angle in angles.items():
            self._set(name, angle, frame)

    def face(self, name, frame, mood=True):
        """Switches the expression at a frame; mood=True also moves head and arms to match."""
        if name not in self.faces:
            raise ValueError(f"Expression '{name}' is not one of {sorted(self.faces)}")
        shown = set(self.faces[name])
        for ob in {o for objects in self.faces.values() for o in objects}:
            ob.hide_render = ob.hide_viewport = ob not in shown
            ob.keyframe_insert("hide_render", frame=frame)
            ob.keyframe_insert("hide_viewport", frame=frame)
        if mood and frame > 1:
            for joint in ("head", "arm_l", "arm_r"):
                self._free(joint, 0, frame - 4)
                self._free(joint, MOOD.get(name, {}).get(joint, 0), frame + 2)

    def turn(self, degrees, frame, frames=6):
        """Faces the camera (0), the right (90) or the left (-90) from this frame on. The turn takes `frames` frames; 0 or 1 turns
        at once (at a cut) and holds the old direction up to then."""
        start = max(1, frame - max(1, frames))
        if self.side_view:                                  # a flat figure cannot face the camera: 0 keeps the direction
            if degrees:
                if frame > 1:
                    self.root.keyframe_insert("scale", frame=frame - 1)
                self.root.scale.x = -1 if degrees < 0 else 1
                self.root.keyframe_insert("scale", frame=frame)
            return
        if start < frame:
            self.root.keyframe_insert("rotation_euler", frame=start)
        self.root.rotation_euler.z = math.radians(degrees)
        self.root.keyframe_insert("rotation_euler", frame=frame)

    def walk(self, start, end, to, swing=28.0, lift=0.04):
        """Walks from where it stands to `to`, standing at both ends. The planted foot does not slide: its leg turns so that the foot
        moves back exactly as far as the body moves on. Turn the figure into the walking direction first."""
        a, b = self.root.location.copy(), self.root.location.copy()
        b.x, b.y, b.z = to
        distance = math.hypot(b.x - a.x, b.y - a.y)
        if distance < 1e-6 or end <= start:
            return
        steps = max(1, round(distance / (2 * self.leg * math.sin(math.radians(swing)))))
        reach = min(distance / (2 * self.leg * steps), math.sin(math.radians(45)))     # sine of the leg angle
        for f in range(start, end + 1):
            p = (f - start) / (end - start)
            u = p * steps + 0.5                                       # half a step in: both legs together at both ends
            k = min(int(u), steps)
            t = u - k
            planted, other = ("leg_l", "leg_r") if k % 2 == 0 else ("leg_r", "leg_l")
            angle = math.degrees(math.asin(reach * (1 - 2 * t)))
            self._set(planted, angle, f)
            self._set(other, -angle, f)
            up = lift * math.sin(math.pi * t) * min(1.0, p * steps * 3, (1 - p) * steps * 3)
            for name, height in ((planted, 0.0), (other, up)):
                x, y, z = self._rest[name][1]
                self.joints[name].location = (x, y, z + height)
                self.joints[name].keyframe_insert("location", frame=f)
            for arm, leg_angle in (("arm_l", angle if planted == "leg_l" else -angle), ("arm_r", angle if planted == "leg_r" else -angle)):
                self._free(arm, -0.8 * leg_angle, f)
            self.root.location = a.lerp(b, p)
            self.root.location.z -= self.leg * (1 - math.cos(math.radians(angle)))     # the body sinks when the legs are apart
            self.root.keyframe_insert("location", frame=f)


def _length(joint, fallback):
    """How far an arm reaches down from its joint: the lowest point of its meshes, in metres."""
    def low(obj, at):
        points = [at + v.co.z for v in obj.data.vertices] if obj.type == "MESH" else []
        for child in obj.children:
            points.append(low(child, at + child.location.z))
        return min(points, default=0.0)
    return -low(joint, 0.0) or fallback


def _switch(obj, constraint, frame, on):
    """Keys a constraint off up to the frame before and on from `frame` (or the other way round)."""
    if frame > 1:
        constraint.influence = 0.0 if on else 1.0
        obj.keyframe_insert(f'constraints["{constraint.name}"].influence', frame=frame - 1)
    constraint.influence = 1.0 if on else 0.0
    obj.keyframe_insert(f'constraints["{constraint.name}"].influence', frame=frame)
