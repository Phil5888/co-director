"""Writes the shot list (id,scene,start_s,dur_s) from the SHOTS of the scene modules, without Blender.

Call (./film does it through SHOTS_EXPORT in film.conf):  python3 -I co-director/tools/shots_csv.py renders/shots.csv [--short]
--short checks the limit of the short path: one scene (not counting the example scene S00), at most 30 s. Exit 1 if exceeded.
Reads scripts/scenes/final/s<number>.py in the project folder; SHOTS must be a literal list there (no calculations).
"""
import ast
import csv
import glob
import os
import re
import sys


def shots_of(path):
    for node in ast.parse(open(path, encoding="utf-8").read(), path).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "SHOTS" for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except ValueError:
                sys.exit(f"{path}: SHOTS must be a literal list (numbers and texts only, no calculations).")
    sys.exit(f"{path}: SHOTS is missing.")


def main():
    out = sys.argv[1]
    rows = []
    for path in sorted(glob.glob("scripts/scenes/final/s*.py")):
        if not re.fullmatch(r"s\d+\.py", os.path.basename(path)):
            continue
        start = 0.0
        for s in shots_of(path):
            rows.append((s["id"], os.path.basename(path)[:-3].upper(), round(start, 3), s["dur"]))
            start += s["dur"]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("id", "scene", "start_s", "dur_s"))
        w.writerows(rows)
    if "--short" in sys.argv[2:]:
        film = [r for r in rows if r[1] != "S00"]
        scenes, total = sorted({r[1] for r in film}), sum(r[3] for r in film)
        if len(scenes) > 1 or total > 30:
            sys.exit(f"Short path error: {len(scenes)} scene(s), {total:g} s. Allowed: 1 scene, at most 30 s. Otherwise use the full process (NEW_PROJECT.md).")
        print(f"Short path: {len(scenes)} scene, {total:g} s" if scenes else "Short path: no scene built yet")


main()
