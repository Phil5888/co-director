"""Blind input for the story critic: only what is seen and heard.

Reads the shot list or the scene list (Markdown tables with the columns ID, Action,
Sound) and prints just "ID: Action [Sound]" per row. Everything outside these tables is left out
(principles, dramaturgy rules, intentions), as are parentheses holding build or intention
notes (such as "(Countdown 1)" or "(R4.1)"), backticks, camera values and title lines.

The viewer does not know character names: with --glossary FILE (lines "Name = appearance")
or --replace "Name=appearance" they are replaced by what is seen in the picture.

Usage: python3 -I co-director/tools/blind_shots.py [docs/story/SHOTS.md] [--glossary docs/story/BLIND_GLOSSARY.md] [-o FILE]
"""
import re
import sys

# Parentheses containing these words are build or intention notes and are dropped; other parentheses
# describe something visible (e.g. "(upside down)") and stay. English and German words, because the film language is selectable.
NOTE = re.compile(r"R\d|\b[DE]\d\d|\b(?:countdown|echo|camera|since|last|see|so that|because|Kamera|seit|letzte|siehe|damit|weil)\b", re.I)

def clean(text: str, swaps=()) -> str:
    prev = None
    while prev != text:  # nested parentheses
        prev = text
        text = re.sub(r"\s*\(([^()]*)\)", lambda m: "" if NOTE.search(m.group(1)) else f" ⟨{m.group(1)}⟩", text)
    text = text.replace("⟨", "(").replace("⟩", ")")
    for a, b in swaps:  # names the viewer does not know → appearance
        text = re.sub(rf"\b{re.escape(a)}\b", b, text)
    text = re.sub(r"`([^`]*)`", r"\1", text).replace("**", "")
    return re.sub(r"\s+", " ", text).strip(" ;,")

def blind(md: str, swaps=()) -> str:
    """All tables with the columns ID and Action (shot list: S01-01, scene list: S01)."""
    out, header, last = [], None, None
    for line in md.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= set("-: ") or "ID" not in header or "Action" not in header:
            continue
        row = dict(zip(header, cells))
        sid = row.get("ID", "")
        if not re.match(r"S\d\d(-\d\d)?$", sid):
            continue  # title card and the like
        if "-" in sid and sid[:3] != last:
            last = sid[:3]
            out.append(f"\n{last}")
        action, sound = clean(row.get("Action", ""), swaps), clean(row.get("Sound", ""), swaps)
        sound = "" if sound in ("", "–", "-") else f" [Sound: {sound}]"
        out.append(f"{sid}: {action}{sound}")
    return "\n".join(out).strip() + "\n"

if __name__ == "__main__":
    args = sys.argv[1:]
    dst = None
    if "-o" in args:
        i = args.index("-o"); dst = args[i + 1]; del args[i:i + 2]
    swaps = []
    while "--replace" in args:  # --replace "Grandma=old woman with a red headscarf"
        i = args.index("--replace"); a, b = args[i + 1].split("=", 1); swaps.append((a.strip(), b.strip())); del args[i:i + 2]
    if "--glossary" in args:  # file with lines "Name = appearance" (# = comment)
        i = args.index("--glossary")
        for ln in open(args[i + 1], encoding="utf-8"):
            ln = ln.strip()
            if ln and not ln.startswith("#") and "=" in ln:
                a, b = ln.split("=", 1); swaps.append((a.strip(), b.strip()))
        del args[i:i + 2]
    swaps.sort(key=lambda ab: -len(ab[0]))  # long names first
    src = args[0] if args else "docs/story/SHOTS.md"
    text = blind(open(src, encoding="utf-8").read(), swaps)
    if dst:
        open(dst, "w", encoding="utf-8").write(text)
    else:
        sys.stdout.write(text)
