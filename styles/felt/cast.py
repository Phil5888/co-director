"""Felt characters that act (runs in Blender): eyes with a gaze, eyelids, a head that turns, arms that reach for a point.

`figure` in feltkit.py is the simplest character (button eyes, stiff arms). The ones here follow the same format (scripts/figure.py) and can do more:
    baker = cast.badger("Baker", pos=(0, 0.45, 0))
    thief = cast.hedgehog("Thief", pos=(1, 0, 0))              # about half as tall
    baker.pose(h.frame_at(1), head=8, head_turn=30)            # nods and turns the head to the right in the picture
    baker.look(h.frame_at(1), right=0.8, up=-0.3)              # the pupils, each -1 ... 1
    baker.reach("arm_r", h.frame_at(2), (0.2, 0.1, 0.5))       # the paw is at this point of the scene at second 2 ...
    baker.lower("arm_r", h.frame_at(3))                        # ... and goes down again from second 3 on
    baker.face("sly", h.frame_at(3))                           # neutral, happy, sad, surprised, beaming, sly, touched
    baker.live(1, h.frame_at(6))                               # blinks and breathes
    baker.carry(cup, h.frame_at(2))                            # works while reaching, too: the thing stays in the paw
Own characters: animal() with other colours, muzzle, ears and size; badger() and hedgehog() show how. Set and things: room.py.
"""
import math
import random

import numpy as np
from mathutils import Matrix, Vector

from scripts import feltkit as fk
from scripts import scene_helpers as h
from scripts.figure import Figure, _switch

ARM = 0.235                                                  # shoulder to paw at size 1
HEAD = 0.17                                                  # centre of the head above the neck; colour functions for the head count from the neck
FACES = {                                                    # expression: eyes, brows, mouth
    "neutral": ("open", "calm", "calm"), "happy": ("happy", "up", "smile"), "sad": ("open", "sad", "sad"), "surprised": ("wide", "up", "o"),
    "beaming": ("open", "up", "smile"), "sly": ("open", "sly", "smirk"), "touched": ("open", "sad", "calm"),
}
MUZZLES = {                                                  # radii, distance in front of the head's centre, half size of the round open mouth
    "short": ((0.108, 0.085, 0.072), 0.135, 0.022), "long": ((0.100, 0.105, 0.075), 0.150, 0.020), "pointed": ((0.082, 0.120, 0.062), 0.160, 0.014),
}
EARS = {"round": ((0.066, 0.034, 0.066), 0.165), "small": ((0.046, 0.026, 0.046), 0.135), "long": ((0.050, 0.032, 0.135), 0.255)}


class Actor(Figure):
    """A Figure with gaze, eyelids and reaching arms. Call reach() and lower() of one arm in the order in which they happen."""

    def __init__(self, root, joints, faces, leg, arms, gazes, eyes, lids):
        """arms: arm_l / arm_r -> (sleeve that stretches, hand it aims at, wrist = upright empty in the paw)."""
        self.arms, self.gazes, self.eyes, self.lids = arms, gazes, eyes, lids
        self._looked = 0
        self._up = {name: False for name in arms}
        super().__init__(root, joints, faces, leg)

    # ------------------------------------------------------------ eyes
    def look(self, frame, right=0.0, up=0.0, frames=3):
        """Moves the pupils: right (in the picture) and up, each -1 ... 1; there at `frame`, `frames` on the way."""
        begin = max(1, frame - frames)
        for gaze in self.gazes:
            if self._looked < begin < frame:
                gaze.keyframe_insert("location", frame=begin)
            gaze.location = (0.0125 * right, 0, 0.0125 * up)
            gaze.keyframe_insert("location", frame=frame)
        self._looked = frame

    def blink(self, frame, frames=3):
        """Closes the eyes for `frames` frames (no effect in an expression with closed eyes)."""
        for f, shut in ((1, False), (frame, True), (frame + frames, False)):
            for ob, seen in [(o, not shut) for o in self.eyes] + [(o, shut) for o in self.lids]:
                ob.scale = (1, 1, 1) if seen else (0.0001,) * 3
                ob.keyframe_insert("scale", frame=f)
        for ob in self.eyes + self.lids:
            for fc in h.iter_fcurves(ob):
                if fc.data_path == "scale":
                    for key in fc.keyframe_points:
                        key.interpolation = "CONSTANT"

    def live(self, first, last, breath=0.007):
        """Small signs of life from `first` to `last`: a blink every few seconds and slow breathing."""
        rng = random.Random(self.root.name)
        f = first + rng.uniform(0.6, 2.0) * h.FPS
        while f < last - 4:
            self.blink(round(f))
            f += rng.uniform(2.2, 4.5) * h.FPS
        body, half = self.joints["body"], round(1.2 * h.FPS)
        for i, f in enumerate(range(first, last + half, half)):
            k = breath if i % 2 else 0.0
            body.scale = (1 - k / 2, 1 - k / 2, 1 + k)
            body.keyframe_insert("scale", frame=f)

    # ------------------------------------------------------------ arms
    def reach(self, arm, frame, target, on=None, frames=8):
        """Brings the paw of "arm_l" or "arm_r" to `target` = a point of the scene, there at `frame`. With `on` (an object, or a joint such as
        self.joints["head"]) the point counts from that object, and the paw goes along with it. The paw stays there until the next reach() or lower(),
        also when the body moves. An arm stretches up to twice its length, then it stops short of the point."""
        sleeve, hand, _wrist = self.arms[arm]
        start = max(1, frame - max(1, frames))
        spot = fk.empty(f"{hand.name}Spot", target, on)
        go = hand.constraints.new("COPY_LOCATION")
        go.target = spot
        hand.constraints.move(len(hand.constraints) - 1, len(hand.constraints) - 2)          # the limit of the length stays last
        aim = sleeve.constraints[0]
        if self._up[arm]:
            _key(hand, go, start, 0.0)
            _key(hand, go, frame, 1.0)
        else:                                                # from the hanging arm: only the aim fades in
            _switch(hand, go, start, True)
            _key(sleeve, aim, start, 0.0 if start < frame else 1.0)
            _key(sleeve, aim, frame, 1.0)
            self._up[arm] = True

    def lower(self, arm, frame, frames=8):
        """The arm goes down again from `frame` on and then follows walk(), face() and pose() as before."""
        sleeve = self.arms[arm][0]
        _key(sleeve, sleeve.constraints[0], frame, 1.0)
        _key(sleeve, sleeve.constraints[0], frame + max(1, frames), 0.0)
        self._up[arm] = False

    def _grip(self, arms, angle, offset):
        """carry(): the thing follows the paw itself, wherever the arm reaches: just in front of one paw, or in the middle between two."""
        first = self.arms[arms[0]][2]
        grip = fk.empty(f"{self.root.name}_grip", (0, 0, 0), self.root)
        for i, name in enumerate(arms):
            place = grip.constraints.new("COPY_LOCATION")
            place.target, place.influence = self.arms[name][2], 1 / (i + 1)
        turn = grip.constraints.new("COPY_ROTATION")
        turn.target = first
        size, front = self.root.scale.x, (0, -0.055, 0.020) if len(arms) == 1 else (0, 0, 0)
        return fk.empty(f"{self.root.name}_held", [f + v / size for f, v in zip(front, offset)], grip)


def _key(obj, constraint, frame, influence):
    constraint.influence = influence
    obj.keyframe_insert(f'constraints["{constraint.name}"].influence', frame=frame)


# ---------------------------------------------------------------------------- Parts
def _face(name, skull, head, muzzle, brow, lid, mouth, tongue, nose_color, nose_size, wool, fine):
    """Eyes, brows, mouths and nose. Returns expression -> objects, gazes, eye holders, lids, places without wool."""
    (_radii, _front, round_mouth), tree = muzzle, fk.bvh(skull)
    ex, ez, mz = 0.088, HEAD + 0.030, HEAD - 0.112
    white, black = fk.button_material(name + "EyeWhite", "#fbf6ea", 0.5), fk.button_material(name + "Pupil", "#120f0e", 0.1)
    shine = h.material(name + "Shine", "#ffffff", 1.2)
    gazes, holders, clear = [], [], []

    def ball(label, at, radii, material, parent):
        o = fk.mesh_object(name + label, *fk.ellipsoid((0, 0, 0), radii, seg=24, rings=14), fk.flat("#ffffff"), parent, material)
        o.location = at
        return o

    def eyes(size, pupil):
        out = []
        for sx in (-1, 1):
            p, n = fk.front_point(tree, sx * ex, ez)
            holder = fk.empty(name + "Eye", p, head)
            holder.rotation_euler = Vector((n.x * 0.75, n.y, n.z * 0.6)).to_track_quat("-Y", "Z").to_euler()
            gaze = fk.empty(name + "Gaze", (0, 0, 0), holder)
            out += [ball("EyeBall", (0, 0.002, 0), (size, size * 0.45, size * 1.1), white, holder),
                    ball("Pupil", (0, -size * 0.38, 0), (pupil, pupil * 0.45, pupil), black, gaze),
                    ball("Shine", (-pupil * 0.35, -size * 0.38 - pupil * 0.36, pupil * 0.4), (pupil * 0.24,) * 3, shine, gaze)]
            holders.append(holder)
            gazes.append(gaze)
            clear.append((p, 0.049))
        return out

    def threads(label, z, width, bend, radius, color, slant=0.0, parent=head):
        """One line per eye; slant > 0 raises the outer ends."""
        return [fk._line(tree, fk._bent(sx * ex, width, z, bend, sx * slant), radius, color, parent, name + label, 0.013) for sx in (-1, 1)]

    blind = fk.empty(name + "Lids", (0, 0, 0), head)
    blind.scale = (0.0001,) * 3                              # blink() opens them out
    shut = threads("Lid", ez - 0.010, 0.034, 0.012, 0.0085, lid, parent=blind)
    look = {"open": eyes(0.036, 0.024) + shut, "wide": eyes(0.044, 0.021) + shut, "happy": threads("EyeHappy", ez + 0.012, 0.034, -0.028, 0.0095, lid)}
    brows = {"calm": threads("BrowCalm", ez + 0.066, 0.034, -0.010, 0.0085, brow), "up": threads("BrowUp", ez + 0.088, 0.034, -0.012, 0.0085, brow),
             "sad": threads("BrowSad", ez + 0.064, 0.034, -0.006, 0.0085, brow, -0.018), "sly": threads("BrowSly", ez + 0.044, 0.036, 0.002, 0.0100, brow, 0.014)}
    lips = lambda label, *shape, r=0.0080: [fk._line(tree, fk._bent(*shape), r, mouth, head, name + label, 0.009)]      # noqa: E731
    hole = lambda u: round_mouth * math.sqrt(max(0.0, 1 - u * u))                                                      # noqa: E731
    mouths = {
        "calm": lips("MouthCalm", 0, 0.038, mz, 0.013, r=0.0075), "smirk": lips("MouthSmirk", 0.012, 0.040, mz + 0.003, 0.012, 0.012),
        "sad": lips("MouthSad", 0, 0.034, mz + 0.002, -0.018),
        "o": [fk._patch(tree, round_mouth * 0.92, lambda u: mz + hole(u), lambda u: mz - hole(u), mouth, head, name + "MouthO", 0.009)],
        "smile": [fk._patch(tree, 0.052, lambda u: mz + 0.012 + 0.016 * u * u, lambda u: mz - 0.026 + 0.056 * u * u, mouth, head, name + "MouthSmile", 0.008),
                  fk._patch(tree, 0.026, lambda u: mz - 0.008 - 0.004 * u * u, lambda u: mz - 0.024 + 0.014 * u * u, tongue, head, name + "Tongue", 0.011)],
    }
    clear += [(fk.front_point(tree, x, mz + dz)[0], 0.030) for x, dz in ((0, 0), (-0.034, 0.008), (0.034, 0.008), (0, -0.020))]
    clear += [(fk.front_point(tree, sx * ex + dx, ez + dz)[0], 0.020) for sx in (-1, 1) for dx in (-0.026, 0, 0.026) for dz in (0.050, 0.070, 0.086)]
    at, _n = fk.front_point(tree, 0, HEAD - 0.052)
    nose = fk.merged(name + "Nose", [fk.ellipsoid(at + Vector((0, -0.006, 0)), nose_size)], fk.flat(nose_color), head, voxel=0.005, smooth=3)
    fk.fibres(nose, wool(900), fk.flat(nose_color), length=0.010, radius=0.0004 * fine, seed=2)
    clear.append((at, nose_size[0] * 1.15))
    return {k: look[e] + brows[b] + mouths[m] for k, (e, b, m) in FACES.items()}, gazes, holders, [blind], clear


def _arm(name, joint, body, root, color, paw_color, side, wool, fine):
    """A straight arm along +y of a sleeve empty, which stretches towards a hand empty; the paw at its end keeps its shape."""
    sleeve = fk.empty(name + "Sleeve", (0, 0, 0), joint)
    sleeve.rotation_euler = Vector((0, 1, 0)).rotation_difference(Vector((side * 0.085, -0.035, -0.195))).to_euler()          # hangs a little away from the body
    upper = fk.merged(name + "Arm", [fk.tube([(0, -0.012, 0), (0, 0.10, 0), (0, ARM, 0)], [0.052, 0.049, 0.040])], color, sleeve, voxel=0.009)
    fk.fibres(upper, wool(8000), color, length=0.018, radius=0.00042 * fine, stray=0.04, seed=8)
    paw = fk.empty(name + "Paw", (0, ARM, 0), sleeve)
    pad = fk.merged(name + "Pad", [fk.ellipsoid((0, 0, 0), (0.052, 0.054, 0.050))], paw_color, paw, voxel=0.008)
    fk.fibres(pad, wool(3000), paw_color, length=0.018, radius=0.00042 * fine, stray=0.04, seed=11)
    keep = paw.constraints.new("COPY_SCALE")
    keep.target = root
    wrist = fk.empty(name + "Wrist", (0, 0, 0), paw)
    upright = wrist.constraints.new("COPY_ROTATION")
    upright.target = root

    shoulder = fk.empty(name + "Shoulder", joint.location, body)
    hand = fk.empty(name + "Hand", (0, 0, 0))
    limit = hand.constraints.new("LIMIT_DISTANCE")
    limit.target, limit.distance, limit.limit_mode = shoulder, 2.0 * ARM * root.scale.x, "LIMITDIST_INSIDE"
    aim = sleeve.constraints.new("STRETCH_TO")
    aim.target, aim.rest_length, aim.keep_axis, aim.influence = hand, ARM, "SWING_Y", 0.0
    aim.bulge, aim.use_bulge_min, aim.bulge_min, aim.use_bulge_max, aim.bulge_max = 0.7, True, 0.6, True, 1.1
    return sleeve, hand, wrist


def _apron(name, trunk, body, color, trim, wool, fine):
    """A piece of felt that follows the belly, with bib, pocket, band and bow."""
    tree = fk.bvh(trunk)

    def cloth(label, wide, low, high, off, shade, nx=30, nz=22, keep=None):
        verts, faces, m = [], [], nz + 1
        for i in range(nx + 1):
            a = -math.pi / 2 + wide * (2 * i / nx - 1)
            d = Vector((math.cos(a), math.sin(a), 0))
            for j in range(m):
                z = low + (high - low) * j / nz
                q = tree.ray_cast(Vector((0, 0, z)) + d * 2, -d)[0]
                q = (q if q is not None else Vector((0, 0, z)) + d * 0.11) + d * off
                if z < 0.155:                                # below the waist it falls straight, a little wavy
                    r = 1 + (0.05 + 0.02 * math.sin(i * 1.5)) * (0.155 - z) / 0.19
                    q = Vector((d.x * (0.189 + off) * r, d.y * (0.159 + off) * r, z))
                verts.append(q)
        for i in range(nx):
            for j in range(nz):
                if keep is None or keep(2 * (i + 0.5) / nx - 1, (j + 0.5) / nz):
                    a = i * m + j
                    faces.append((a, a + m, a + m + 1, a + 1))
        o = fk.mesh_object(name + label, verts, faces, fk.flat(shade), body)
        thick = o.modifiers.new("Thick", "SOLIDIFY")
        thick.thickness, thick.offset = 0.010, 1
        fk.fibres(o, wool(9000), fk.flat(shade), length=0.014, radius=0.0004 * fine, lift=0.5, seed=12)

    cloth("Apron", 1.75, -0.035, 0.300, 0.006, color, keep=lambda u, v: v < 0.58 or abs(u) < 0.40)
    cloth("Pocket", 0.42, 0.055, 0.125, 0.020, trim, nx=12, nz=9)
    ring = [(0.190 * math.cos(t), 0.162 * math.sin(t), 0.165) for t in (2 * math.pi * i / 36 for i in range(37))]
    bow = [fk.ellipsoid((sx * 0.05, 0.172, 0.165), (0.05, 0.016, 0.028)) for sx in (-1, 1)] + [fk.ellipsoid((0, 0.176, 0.165), (0.016,) * 3)]
    fk.mesh_object(name + "Band", *fk.joined([fk.tube(ring, [0.011] * 37, seg=8)] + bow), fk.flat(trim), body)


# ---------------------------------------------------------------------------- Characters
def animal(name, pos=(0, 0, 0), coat="#bc8e5b", head=None, limbs=None, paws=None, ear=None, ink="#33261f", brow=None, nose=None, mouth="#4a1c18", tongue="#cf7a70",
           muzzle="short", ears="round", nose_size=(0.030, 0.022, 0.021), girth=1.0, size=1.0, apron=None, trim="#f0c566", bald_head=None, wool=1.0):
    """A felt animal that faces the camera, 0.95 m tall at size 1. Returns an Actor.
    Colours: coat (body), head, limbs, paws, ear, each "#rrggbb" or a function color(points, normals) for patterns; without a value they take the coat.
    ink = threads of the face, brow = brows and closed eyes: take a light colour on dark fur. muzzle: short, long, pointed. ears: round, small, long, none.
    girth = width of the belly. apron = colour of an apron, trim = its band. bald_head(points) -> True where no wool grows (under spines).
    wool scales the number of fibres (0.3 while trying things out)."""
    col = lambda c, other=coat: fk.flat(other if c is None else c) if not callable(other if c is None else c) else (other if c is None else c)      # noqa: E731
    count = lambda x: max(1, int(x * wool))                  # noqa: E731
    fine = size ** -0.35                                     # a small character gets thicker fibres, or it looks smooth beside a large one
    root = fk.empty(name, pos)
    root.scale = (size,) * 3
    body = fk.empty(name + "Body", (0, 0, 0.24), root)
    neck = fk.empty(name + "Head", (0, 0, 0.35), body)
    shape = MUZZLES[muzzle]
    snout, at = shape[0], (0, -shape[1], HEAD - 0.075)
    skin, brow = col(head), brow or ink

    skull = fk.merged(name + "Skull", [fk.ellipsoid((0, 0, HEAD), (0.212, 0.185, 0.182)), fk.ellipsoid(at, snout)]
                      + [fk.ellipsoid((sx * 0.085, -0.07, HEAD - 0.055), (0.115, 0.10, 0.09)) for sx in (-1, 1)], skin, neck)
    faces, gazes, eyes, lids, clear = _face(name, skull, neck, shape, brow, brow, mouth, tongue, nose or ink, nose_size, count, fine)

    def free(p):
        ok = np.ones(len(p), bool) if bald_head is None else ~bald_head(p)
        for q, r in clear:
            ok &= np.linalg.norm(p - np.array(q), axis=1) > r
        return ok

    on_snout = lambda p: np.linalg.norm((p - np.array(at)) / np.array(snout), axis=1) < 1.3                              # noqa: E731
    fk.fibres(skull, count(42000), skin, length=0.020, radius=0.00045 * fine, stray=0.04, seed=3, keep=lambda p, _n: free(p) & ~on_snout(p))
    fk.fibres(skull, count(9000), skin, length=0.009, radius=0.0004 * fine, stray=0.01, seed=4, keep=lambda p, _n: free(p) & on_snout(p))
    if ears != "none":
        radii, up = EARS[ears]
        for sx in (-1, 1):
            o = fk.merged(name + "Ear", [fk.ellipsoid((sx * 0.150, 0.0, HEAD + up), radii, Matrix.Rotation(sx * 0.35, 3, "Y"))], col(ear), neck, voxel=0.007, smooth=4)
            fk.fibres(o, count(3500), col(ear), length=0.013, radius=0.0004 * fine, seed=5)

    trunk = fk.merged(name + "Trunk", [fk.ellipsoid((0, 0, 0.155), (0.178 * girth, 0.150 * girth, 0.195)), fk.ellipsoid((0, 0, 0.30), (0.125, 0.11, 0.09))], col(coat), body)
    covered = lambda p, _n: ~((p[:, 1] < 0.03) & ((p[:, 2] < 0.17) | (np.abs(p[:, 0]) < 0.09)))      # noqa: E731  (no wool growing through the apron)
    fk.fibres(trunk, count(20000), col(coat), length=0.019, radius=0.00045 * fine, seed=6, keep=covered if apron else None)
    if apron:
        _apron(name, trunk, body, apron, trim, count, fine)

    joints, arms = {"body": body, "head": neck}, {}
    for sx, side in ((-1, "l"), (1, "r")):
        joints["arm_" + side] = fk.empty(f"{name}Arm_{side}", (sx * 0.138, -0.015, 0.280), body)
        arms["arm_" + side] = _arm(f"{name}_{side}_", joints["arm_" + side], body, root, col(limbs), col(paws, limbs or coat), sx, count, fine)
        joints["leg_" + side] = leg = fk.empty(f"{name}Leg_{side}", (sx * 0.085, 0.0, 0.24), root)
        limb = fk.merged(name + "Leg", [fk.tube([(0, 0, 0), (0, 0, -0.18)], [0.068, 0.054]), fk.ellipsoid((0, -0.040, -0.195), (0.072, 0.108, 0.045))],
                         col(limbs), leg, voxel=0.009)
        fk.fibres(limb, count(8000), col(limbs), length=0.018, radius=0.00042 * fine, stray=0.04, seed=9)
    actor = Actor(root, joints, faces, 0.24 * size, arms, gazes, eyes, lids)
    actor.trunk, actor.skull = trunk, skull                  # surfaces for things that grow on them (fk.spines, fk.fibres)
    return actor


def badger(name="Badger", pos=(0, 0, 0), size=1.0, apron="#d99a2b", trim="#f0c566", wool=1.0):
    """A badger: white face with two dark stripes, light brows; apron=None leaves the apron off."""
    white, stripe, grey, dark = "#f4ecdc", "#37322f", "#8d8a86", "#3f3936"

    def head(p, _n):
        z = p[:, 2] - HEAD                                   # the stripes run from the muzzle over the eyes to the ears; grey at the back
        middle, half = 0.074 + 0.10 * np.clip(z + 0.08, 0, 0.3), 0.034 + 0.10 * np.clip(z + 0.09, 0, 0.16)
        on = np.clip((half - np.abs(np.abs(p[:, 0]) - middle)) / 0.010, 0, 1) * np.clip((z + 0.115) / 0.03, 0, 1) * np.clip((0.09 - p[:, 1]) / 0.03, 0, 1)
        return fk.mix(fk.mix(white, "#a5a19b", (p[:, 1] - 0.02) / 0.05), stripe, on)

    return animal(name, pos, coat=lambda _p, n: fk.mix(dark, grey, (n[:, 1] + 0.25) * 2.5), head=head, limbs=dark, ear=lambda p, _n: fk.mix(stripe, white, (p[:, 2] - 0.352) / 0.018),
                  ink="#f4ecdc", nose="#1f1a19", muzzle="long", girth=1.06, size=size, apron=apron, trim=trim, wool=wool)


def hedgehog(name="Hedgehog", pos=(0, 0, 0), size=0.56, wool=1.0):
    """A small hedgehog with felt spines on head and back. Things sit on the spines as children of joints["head"], e.g. at (0.08, 0.085, 0.43)."""
    face, cheek, root, tip = "#ecd3a6", "#dc9168", "#5a3a27", "#e8cfa2"

    def edge(p):
        """> 0 in the face, < 0 where the spines grow."""
        return 0.055 - p[:, 1] - 0.55 * np.clip(p[:, 2] - 0.20, 0, 1) - 0.9 * np.clip(np.abs(p[:, 0]) - 0.125, 0, 1)

    def head(p, _n):
        c = fk.mix(root, face, edge(p) / 0.02)
        for sx in (-1, 1):
            c = fk.mix(c, cheek, (1 - np.linalg.norm(p - np.array((sx * 0.135, -0.135, 0.115)), axis=1) / 0.06) * 0.6)
        return c

    hero = animal(name, pos, coat=lambda p, _n: fk.mix(root, face, (0.02 - p[:, 1]) / 0.03), head=head, limbs="#d2aa7a", paws="#a8683a", ear="#c08a5c", nose="#241a17",
                  muzzle="pointed", ears="small", nose_size=(0.032, 0.026, 0.026), girth=1.02, size=size, bald_head=lambda p: edge(p) < -0.01, wool=wool)
    each = 26 if wool >= 0.2 else 0
    fk.spines(name + "HeadSpines", hero.skull, lambda p, _n: edge(p) < -0.012, 0.034, 0.092, 0.0105, root, tip, hero.joints["head"], fan=0.75, lean=(0, 0.25, 0.10),
              wool=each, seed=3)
    fk.spines(name + "BackSpines", hero.trunk, lambda p, _n: (p[:, 1] > 0.035) & (p[:, 2] > 0.02) & (p[:, 2] < 0.33), 0.036, 0.090, 0.0105, root, tip,
              hero.joints["body"], fan=0.55, lean=(0, 0.35, 0.05), wool=each, seed=4)
    return hero
