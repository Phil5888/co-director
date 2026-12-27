"""Hairdos of a figure (runs in Blender): short (default), mane (bound high, with a headband), crest (one row of blades over short sides).

Every hairdo is a function (rig, colours) and works with both builds in outfits.py. A new one: hair_cap for the hair lying close to the head
with its drawn hairline, hair_blades for everything that stands out. Shapes are in head coordinates (x, y, z from the chin)."""
import numpy as np

from scripts import toonkit as tk
from scripts.animekit.body import flank
from scripts.animekit.head import B, hair_blades, hair_cap, place, up
from scripts.toonkit import V, ell, stroke, tube

KNOT = (-0.099, 0.064, 0.158)          # knot of the headband
PLAIN = 9.0                             # value for `streak`: no light streak on this blade


def materials(c):
    return tk.drawn("Hair", c["hair"], high=c["sheen"], edge=0.2), tk.drawn("HairCap", c["hair"], cut=True)


def strands(rig, on_cap, c, lines):
    """Fine strands painted on the cap: lines = [(points (x, z), width, light)]."""
    for pts, w, light in lines:
        poly = stroke(pts, [0.0004, *[w * (1 - 0.2 * i) for i in range(len(pts) - 2)], 0.0003])
        rig.skin(tk.decal("Strand", [(q.x, q.z) for q in (place(a, 0, b) for a, b in poly)], on_cap, tk.flat("Strand", c["sheen"][0 if light else 1]), 3, cell=0.005), "head")


def temples(y):
    """Hairline beside the face: behind the forehead it runs down into a short sideburn in front of the ear."""
    return float(np.interp(y, (-0.045, -0.034, -0.022, -0.01, -0.004, 0.004, 0.09), (0.139, 0.128, 0.112, 0.086, 0.1, 0.111, 0.02)))


def short(rig, c):
    """Short, tousled, swept to the figure's left; a few locks fall onto the forehead."""
    hairm, hairc = materials(c)
    hair_cap(rig, hairc, lambda x, y: float(np.interp(x, (0, 0.012, 0.022, 0.034, 0.046, 0.056, 0.075), (0.149, 0.156, 0.147, 0.155, 0.146, 0.152, 0.139))) if y < -0.045 else temples(y))
    locks = [  # foot, tip, width, light streak
        ((-0.045, -0.07, 0.178), (-0.03, -0.112, 0.128), 0.02, False), ((-0.02, -0.075, 0.185), (0.012, -0.118, 0.124), 0.022, True), ((0.012, -0.074, 0.186), (0.05, -0.112, 0.133), 0.021, False),
        ((-0.05, -0.05, 0.192), (-0.075, -0.06, 0.262), 0.032, False), ((-0.025, -0.055, 0.2), (-0.015, -0.085, 0.292), 0.036, True), ((0.005, -0.05, 0.202), (0.05, -0.08, 0.29), 0.037, False),
        ((0.035, -0.045, 0.196), (0.112, -0.06, 0.262), 0.036, True), ((0.055, -0.03, 0.182), (0.142, -0.03, 0.212), 0.032, False),
        ((-0.055, -0.01, 0.192), (-0.108, 0.012, 0.246), 0.036, False), ((-0.02, 0.0, 0.208), (-0.03, 0.03, 0.302), 0.042, False), ((0.025, 0.0, 0.206), (0.072, 0.03, 0.288), 0.042, False),
        ((0.055, 0.005, 0.18), (0.138, 0.035, 0.196), 0.038, False), ((-0.06, 0.025, 0.165), (-0.118, 0.07, 0.186), 0.036, False),
        ((-0.03, 0.05, 0.18), (-0.055, 0.135, 0.225), 0.044, False), ((0.025, 0.05, 0.18), (0.055, 0.14, 0.215), 0.044, False), ((0.0, 0.07, 0.15), (0.0, 0.162, 0.158), 0.046, False),
        ((-0.045, 0.055, 0.125), (-0.075, 0.125, 0.11), 0.038, False), ((0.045, 0.055, 0.125), (0.08, 0.125, 0.105), 0.038, False), ((0.0, 0.07, 0.1), (0.005, 0.135, 0.062), 0.042, False)]
    bend = V((0.012, 0.0, -0.016))
    hair_blades(rig, hairm, [B(p, V(q) - V(p) - bend, (V(q) - V(p) - bend).length, w, bend, 0.55, face=(0.2, 1, 0) if p[1] < 0.03 else (1, 0.2, 0.3), streak=0.16 if light else PLAIN)
                             for p, q, w, light in locks])


def mane(rig, c):
    """Combed back flat and bound high, heavy mane falling over the figure's left shoulder; headband tied behind the ear."""
    hairm, hairc = materials(c)
    band_mat = tk.drawn("HairBand", c["trim"], by_hand=True)
    # the hair begins under the band; at the temple it runs down into a pointed sideburn in front of the ear
    on_cap = hair_cap(rig, hairc, lambda x, y: float(np.interp(y, (-0.05, -0.042, -0.034, -0.022, -0.01, -0.004, 0.004, 0.09), (0.166, 0.15, 0.128, 0.113, 0.08, 0.1, 0.112, 0.02))))
    strands(rig, on_cap, c, [([(x, 0.174), (x * 0.86, 0.187), (x * 0.62, 0.202), (x * 0.4, 0.213)], 0.0042 if i % 3 == 1 else 0.0022, i % 3 == 1)
                             for i, x in enumerate((-0.07, -0.056, -0.04, -0.022, 0.0, 0.02, 0.04, 0.058))])
    hair_blades(rig, hairm, [
        *[B((x, -0.052, 0.196 - abs(x) * 0.35), (-x * 2.0, 1, 0.62), 0.17, 0.03, (0, 0.02, -0.02), 0.4, (0, -0.5, 1), streak=0.16 if x in (-0.03, 0.03) else PLAIN) for x in (-0.056, -0.03, 0.0, 0.03, 0.056)],
        B((0.0, 0.07, 0.15), (0.0, 1, 0.1), 0.1, 0.075, (0, 0, -0.05), streak=PLAIN), B((0.0, 0.07, 0.1), (0.0, 1, -0.4), 0.1, 0.07, (0, 0, -0.03), streak=PLAIN),
        # one long lock beside the face, one short on the other side
        B((0.058, -0.04, 0.198), (0.36, -0.22, -1), 0.205, 0.02, (0.02, 0.0, 0.0), 0.4, streak=PLAIN),
        B((0.03, -0.05, 0.205), (0.35, -0.6, -0.5), 0.12, 0.02, (0.02, 0.03, -0.04), 0.4, streak=PLAIN)])
    knot = up([tube([(0.0, 0.055, 0.215), (0.014, 0.07, 0.268)], [0.044, 0.04])])
    flank(rig, rig.skin(tk.draw(tk.make("HairTie", knot, band_mat, line=0.005)), "head"), [(62, 2.3), (44, 1.98), (60, 1.94), (40, 1.7)], cx=0.008, cy=0.08)
    hair_blades(rig, hairm, [B((0.016, 0.072, 0.292), d, ln, w, bend, 0.5, streak=st) for d, ln, w, bend, st in (
        ((0.15, 0.35, 1), 0.2, 0.05, (0.1, 0.06, -0.02), 0.16), ((0.65, 0.3, 0.8), 0.32, 0.056, (0.14, 0.05, -0.16), 0.16), ((0.9, 0.35, 0.45), 0.36, 0.054, (0.1, 0.05, -0.27), 0.16),
        ((0.8, 0.5, 0.1), 0.33, 0.05, (0.08, 0.05, -0.3), 0.3), ((-0.35, 0.6, 0.7), 0.17, 0.042, (-0.05, 0.05, -0.05), PLAIN))], name="Tail")
    band = up([tk.loft([(0.146, 0.0955, -0.1, 0.122), (0.15, 0.0985, -0.1035, 0.126), (0.17, 0.0965, -0.0985, 0.126), (0.174, 0.092, -0.094, 0.122)], n=128, power=2.3)])
    flank(rig, rig.skin(tk.draw(tk.make("Headband", band, band_mat, line=0.005)), "head"), [(58, 2.2), (52, 1.6)], wide=10)
    # tied behind the ear on the figure's right: knot and one short end; the other end is KNOT, where a scene can attach a longer one
    knot = up([ell(KNOT, (0.0135, 0.0115, 0.0165), (0.25, 0, 1))])
    rig.skin(tk.draw(tk.make("BandKnot", knot, band_mat, line=0.005)), "head")
    a, b = V(KNOT), V((-0.03, 0.035, -0.095))
    rig.skin(tk.draw(tk.make("BandEnd", up([tk.blade(a, b, b.length, 0.0085, (-0.012, 0.03, 0.012), 0.25, face=(1, 0.5, 0))[:2]]), band_mat, line=0.0045)), "head")
    rig.knot = place(*KNOT)


def crest(rig, c):
    """Short sides, one row of blades from the forehead to the nape, leaning to the figure's right."""
    hairm, hairc = materials(c)
    front = (0, 0.012, 0.018, 0.02, 0.036, 0.044, 0.046, 0.056, 0.075), (0.159, 0.161, 0.152, 0.162, 0.161, 0.149, 0.158, 0.153, 0.139)
    on_cap = hair_cap(rig, hairc, lambda x, y: float(np.interp(x, *front)) if y < -0.045 else temples(y))
    strands(rig, on_cap, c, [([(x, 0.167), (x * 0.85, 0.18), (x * 0.62, 0.193)], 0.0036 if i % 3 == 1 else 0.002, i % 3 == 1)
                             for i, x in enumerate((-0.062, -0.047, -0.032, -0.016, 0.012, 0.03, 0.046, 0.06))])
    # a fin: every blade is given by foot and tip; the tips follow one curve from the forehead to the nape, so the side view is one shape with a serrated edge
    # tall and short from front to back: the tuft then has about the same outline from the front, three quarters and the side
    fin = [((0.0, -0.058, 0.19), (-0.03, -0.045, 0.31), 0.036), ((0.002, -0.034, 0.198), (-0.062, 0.0, 0.365), 0.046), ((0.0, -0.002, 0.2), (-0.092, 0.045, 0.385), 0.05), ((0.0, 0.03, 0.19), (-0.112, 0.092, 0.345), 0.05),
           ((-0.004, 0.055, 0.165), (-0.105, 0.125, 0.272), 0.046), ((-0.004, 0.068, 0.13), (-0.07, 0.132, 0.195), 0.04), ((-0.002, 0.074, 0.095), (-0.04, 0.125, 0.128), 0.034)]
    bend = V((-0.05, 0.035, -0.03))
    hair_blades(rig, hairm, [B(p, V(q) - V(p) - bend, (V(q) - V(p) - bend).length, w, bend, 0.8, face=(1, 0.35, 0), streak=0.16 if i in (1, 3) else PLAIN) for i, (p, q, w) in enumerate(fin)], name="Crest")


HAIR = {"short": short, "mane": mane, "crest": crest}
