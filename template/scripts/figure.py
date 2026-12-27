"""The character format that all style kits share (runs in Blender): joints, four expressions, turning and walking.

A kit's `figure(...)` returns a Figure. A scene then only says what happens, the same way in every style:
    hero = kit.figure("Hero", pos=(-1, 0, 0))
    hero.turn(90, h.frame_at(0))                          # 0 = towards the camera, 90 = to the right, -90 = to the left
    hero.walk(h.frame_at(0), h.frame_at(2), to=(0, 0, 0))
    hero.face("happy", h.frame_at(2.5))                    # neutral, happy, sad, surprised
Joints: body, head, arm_l, arm_r, leg_l, leg_r (l/r as seen by the camera). Own movement: hero.pose(frame, head=10, arm_r=60).
Angles in degrees: arms and legs positive = forwards, head and body positive = bowed.
"""
import math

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
        self._rest = {n: (tuple(o.rotation_euler), tuple(o.location)) for n, o in joints.items()}
        self.face("neutral", 1, mood=False)

    def _set(self, name, angle, frame):
        joint = self.joints[name]
        rot = list(self._rest[name][0])
        rot[self._axis] += math.radians(-angle if name in LIMBS else angle)
        joint.rotation_euler = rot
        joint.keyframe_insert("rotation_euler", frame=frame)

    def pose(self, frame, **angles):
        """Sets joints at a frame, e.g. pose(48, head=10, arm_r=60)."""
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
                self._set(joint, 0, frame - 4)
                self._set(joint, MOOD.get(name, {}).get(joint, 0), frame + 2)

    def turn(self, degrees, frame, frames=6):
        """Faces the camera (0), the right (90) or the left (-90) from this frame on."""
        start = max(1, frame - frames)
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
                self._set(arm, -0.8 * leg_angle, f)
            self.root.location = a.lerp(b, p)
            self.root.location.z -= self.leg * (1 - math.cos(math.radians(angle)))     # the body sinks when the legs are apart
            self.root.keyframe_insert("location", frame=f)
