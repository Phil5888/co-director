"""The expressions of a figure, drawn onto a head from head.py (runs in Blender): the four of the shared character format, and grim, teeth, shout.

grim is the face the head is built with; teeth and shout are its open mouths. The four shared ones bring their own eyes, brows and mouth; shapes for the figure's left half in head
coordinates (x, z from the chin), mirrored to the other side. A mouth is one shape for both sides."""
import math

from scripts import toonkit as tk
from scripts.animekit.head import curve, inset
from scripts.toonkit import mirror, stroke

INK = "#120c10"
MOODS = {
    "neutral": {
        "eye": [(0.0125, 0.0785), (0.0145, 0.0868), (0.028, 0.0942), (0.045, 0.0965), (0.0605, 0.0925), (0.063, 0.085), (0.053, 0.0785), (0.034, 0.0755)],
        "pupil": (0.0355, 0.0862, 0.0066, 0.0078),
        "brow": [(0.0095, 0.098), (0.0098, 0.1055), (0.031, 0.1125), (0.055, 0.1155), (0.0785, 0.1065), (0.057, 0.108), (0.033, 0.105)],
        "lines": [([(0.0125, 0.0788), (0.0145, 0.0871), (0.028, 0.0945), (0.045, 0.0969), (0.0608, 0.0928), (0.067, 0.0868)], [0.0008, 0.0022, 0.003, 0.0032, 0.0032, 0.0008]),
                  ([(0.02, 0.0765), (0.036, 0.0752), (0.053, 0.0783)], [0.0003, 0.0014, 0.0004])],
    },
    "happy": {
        "eye": [(0.0135, 0.0775), (0.016, 0.0865), (0.027, 0.0945), (0.043, 0.0968), (0.0575, 0.093), (0.0645, 0.0855), (0.055, 0.0805), (0.036, 0.0775)],
        "pupil": (0.037, 0.0868, 0.0072, 0.0088),
        "brow": [(0.0125, 0.1015), (0.0125, 0.1075), (0.034, 0.1175), (0.056, 0.1185), (0.0775, 0.108), (0.057, 0.1115), (0.036, 0.1095)],
        "lines": [([(0.0135, 0.078), (0.016, 0.0868), (0.027, 0.0948), (0.043, 0.0972), (0.0578, 0.0934), (0.067, 0.0865)], [0.0008, 0.0022, 0.003, 0.0032, 0.0034, 0.0008]),
                  ([(0.022, 0.0778), (0.038, 0.0772), (0.055, 0.0803)], [0.0003, 0.0013, 0.0004])],
    },
    "sad": {
        "eye": [(0.0135, 0.0785), (0.0155, 0.0885), (0.0285, 0.0925), (0.046, 0.0893), (0.0615, 0.081), (0.052, 0.077), (0.033, 0.0752)],
        "pupil": (0.034, 0.0835, 0.0068, 0.0078),
        "brow": [(0.0085, 0.1085), (0.0105, 0.1165), (0.032, 0.1115), (0.056, 0.1025), (0.0745, 0.0915), (0.054, 0.0965), (0.03, 0.1045)],
        "lines": [([(0.0135, 0.0788), (0.0155, 0.0888), (0.0285, 0.0928), (0.046, 0.0896), (0.0635, 0.0803)], [0.0008, 0.0026, 0.0032, 0.003, 0.0012]),
                  ([(0.02, 0.0765), (0.034, 0.0748), (0.051, 0.0767)], [0.0003, 0.0014, 0.0004]), ([(0.0035, 0.102), (0.0055, 0.1115)], [0.0015, 0.0003])],
    },
    "surprised": {
        "eye": [(0.0125, 0.0815), (0.0165, 0.0935), (0.029, 0.102), (0.045, 0.103), (0.0595, 0.0962), (0.0645, 0.085), (0.055, 0.0762), (0.036, 0.0728), (0.0195, 0.0745)],
        "pupil": (0.0375, 0.0882, 0.0048, 0.006),
        "brow": [(0.0115, 0.1125), (0.0125, 0.1185), (0.035, 0.1285), (0.056, 0.1285), (0.0765, 0.118), (0.057, 0.122), (0.037, 0.1215)],
        "lines": [([(0.0125, 0.0818), (0.0165, 0.0938), (0.029, 0.1023), (0.045, 0.1034), (0.0598, 0.0966), (0.067, 0.0865)], [0.0008, 0.002, 0.0028, 0.003, 0.003, 0.0008]),
                  ([(0.0195, 0.0742), (0.036, 0.0725), (0.055, 0.0758)], [0.0003, 0.0014, 0.0004])],
    },
}


def _oval(cx, cz, rx, rz, n=28):
    return [(cx + rx * math.cos(2 * math.pi * t / n), cz + rz * math.sin(2 * math.pi * t / n)) for t in range(n)]


def _mouths():
    """expression -> [(outline, colour, layer)]"""
    grin = curve([(-0.031, 0.0345), (-0.018, 0.0318), (0.0, 0.0308), (0.018, 0.0318), (0.031, 0.0345), (0.0255, 0.0215), (0.0125, 0.0125), (0.0, 0.0108), (-0.0125, 0.0125), (-0.0255, 0.0215)])
    teeth = curve([(-0.0275, 0.0325), (-0.017, 0.0307), (0.0, 0.0297), (0.017, 0.0307), (0.0275, 0.0325), (0.0215, 0.0252), (0.0, 0.0228), (-0.0215, 0.0252)])
    tongue = curve([(-0.0145, 0.0155), (-0.007, 0.0192), (0.0, 0.0182), (0.007, 0.0192), (0.0145, 0.0155), (0.0075, 0.0127), (0.0, 0.012), (-0.0075, 0.0127)])
    gasp = _oval(0.0, 0.0215, 0.0115, 0.0118)
    return {
        "happy": [(grin, INK, 2), (inset(grin, 0.0012), "#6e1a26", 2.35), (tongue, "#e2625f", 2.7), (teeth, "#fffdf5", 2.7),
                  (stroke([(-0.0335, 0.037), (-0.031, 0.0342), (-0.0315, 0.031)], [0.0004, 0.0018, 0.0004]), INK, 3.05), (stroke([(0.0335, 0.037), (0.031, 0.0342), (0.0315, 0.031)], [0.0004, 0.0018, 0.0004]), INK, 3.05)],
        "sad": [(stroke(curve([(-0.0185, 0.0222), (-0.01, 0.0262), (0.0, 0.0274), (0.01, 0.0262), (0.0185, 0.0222)], closed=False), [0.0008] + [0.0024] * 19 + [0.0008]), INK, 2),
                (stroke([(-0.006, 0.0195), (0.0, 0.0203), (0.006, 0.0195)], [0.0003, 0.0014, 0.0003]), INK, 2)],
        "surprised": [(gasp, INK, 2), (inset(gasp, 0.0012), "#6e1a26", 2.35), (curve([(-0.0065, 0.0145), (0.0, 0.0178), (0.0065, 0.0145), (0.0, 0.0117)]), "#e2625f", 2.7)],
    }


def expressions(rig):
    """Draws the shared expressions; returns expression -> objects shown for it (what Figure needs)."""
    place, skin = rig.paint
    fine = rig.look.get("fine", 1.0)
    mats = {}

    def paint(name, poly, colour, layer, cell=0.003):
        mats[colour] = mats.get(colour) or tk.flat("Mood", colour)
        return rig.skin(tk.decal(name, place(poly), skin, mats[colour], layer, cell=cell), "head")

    faces, mouths = {"grim": rig.rest_face + rig.mouth, "teeth": rig.rest_face + rig.snarl + rig.rage, "shout": rig.rest_face + rig.shout + rig.rage}, _mouths()
    for mood, q in MOODS.items():
        cx, cz, rx, rz = q["pupil"]
        half = [("Eye", q["eye"], "#ffffff", 1), ("Pupil", _oval(cx, cz, rx, rz), INK, 2),
                ("Iris", [p for p in _oval(cx, cz - rz * 0.1, rx * 0.74, rz * 0.72) if p[1] < cz + rz * 0.05], rig.look["iris"], 3),
                ("PupilCore", _oval(cx, cz - rz * 0.05, rx * 0.36, rz * 0.34), INK, 3.5), ("Brow", q["brow"], INK, 5)]
        half += [("Line", stroke(pts, [w * 1.5 * fine for w in ws]), INK, 5) for pts, ws in q["lines"]]
        faces[mood] = [paint(f"{name}_{mood}", p, colour, layer) for name, poly, colour, layer in half for p in (poly, mirror(poly))]
        faces[mood] += [paint(f"Mouth_{mood}", poly, colour, layer) for poly, colour, layer in mouths.get(mood, [])]
    faces["neutral"] += rig.mouth
    return faces
