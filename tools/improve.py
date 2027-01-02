#!/usr/bin/env python3
"""Collects hurdles and suggestions about the process itself (not about this film) in docs/IMPROVEMENTS.md.

Call (./film does it, from the film folder):
  improve.py                                          show the open entries and where the file is
  improve.py "TEXT" [--idea] [--from director] [--step storyboard]    add one (default: a problem, noticed by the assistant)
  improve.py --done I003 [--answer "TEXT"]            worked into co-director, or decided against
Nothing is sent anywhere: the director passes the file on by hand. co-director is public, so names, mail addresses and private paths
are replaced while writing; what cannot be recognised by a program the assistant has to leave out.
"""
import argparse
import datetime
import os
import platform
import re
import subprocess
import sys

FILE = "docs/IMPROVEMENTS.md"
HEAD = """# Improvements for co-director

Hurdles and suggestions about the **process** (tools, docs, agents), written by `./film improve`. Lessons about this film: `LESSONS.md`.
Pass this file on to whoever looks after co-director; nothing is sent by itself. No names, no private paths.
"""
ENTRY = re.compile(r"^## (I\d{3}) · (open|done) · (.*)$", re.M)


def git(*args):
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False).stdout.strip()
    except OSError:
        return ""


def conf(name):
    try:
        with open("film.conf", encoding="utf-8") as f:
            m = re.search(r'^%s="([^"]*)"' % name, f.read(), re.M)
            return m.group(1).strip() if m else ""
    except OSError:
        return ""


def clean(text):
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "<mail>", text)
    for home in {os.path.expanduser("~"), os.path.expanduser("~").replace("\\", "/")}:
        if len(home) > 3:
            text = text.replace(home, "~")
    text = re.sub(r"(?i)(?:[a-z]:[\\/]|/(?:[a-z]/)?)users[\\/][^\\/\s\"']+", "~", text)
    text = re.sub(r"/home/[^/\s\"']+", "~", text)
    names = [conf("DIRECTOR"), git("config", "user.name")]
    for n in sorted({p for full in names for p in [full, *full.split()] if len(p) > 2}, key=len, reverse=True):
        text = re.sub(r"(?i)(?<!\w)%s(?!\w)" % re.escape(n), "<name>", text)
    return text


def main():
    p = argparse.ArgumentParser(prog="./film improve")
    p.add_argument("text", nargs="*")
    p.add_argument("--idea", action="store_true", help="a suggestion instead of a problem")
    p.add_argument("--from", dest="who", choices=["assistant", "director"], default="assistant")
    p.add_argument("--step", default="", help="where it happened, e.g. briefing, storyboard, installation")
    p.add_argument("--done", metavar="ID")
    p.add_argument("--answer", default="")
    a = p.parse_args()
    old = ""
    if os.path.isfile(FILE):
        with open(FILE, encoding="utf-8") as f:
            old = f.read()
    entries = ENTRY.findall(old)
    text = clean(" ".join(a.text).strip())
    if a.done:
        cid = a.done.upper()
        m = re.search(r"^## %s · (open|done) · .*?(?=^## |\Z)" % re.escape(cid), old, re.M | re.S)
        if not m:
            sys.exit(f"Not found in {FILE}: {cid}")
        block = m.group(0).replace(f"## {cid} · open", f"## {cid} · done", 1).rstrip()
        if a.answer:
            block += f"\n\n**Answer:** {clean(a.answer)}"
        new = old[:m.start()] + block + "\n\n" + old[m.end():]
        said = f"{cid} is done."
    elif text:
        cid = f"I{max([int(i[1:]) for i, _, _ in entries] or [0]) + 1:03d}"
        text = re.sub(r"^#", r"\\#", text, flags=re.M)      # a heading in the text must not look like an entry
        kind = "idea" if a.idea else "problem"
        made = re.search(r"created from co-director (\w+)", git("log", "--grep=created from co-director", "--format=%s", "-1", "--", "."))
        facts = [f"step: {clean(a.step)}" if a.step else "", f"style: {conf('STYLE')}" if conf("STYLE") else "",
                 {"Darwin": "macOS"}.get(platform.system(), platform.system()),
                 "Claude Code" if os.environ.get("CLAUDECODE") else "Codex" if any(k.startswith("CODEX_") for k in os.environ) else "",
                 f"co-director {made.group(1)}" if made else ""]
        new = (old.rstrip() or HEAD.rstrip()) + f"\n\n## {cid} · open · {kind}, {a.who}, {datetime.date.today()}\n_{' · '.join(f for f in facts if f)}_\n\n{text}\n"
        said = f"{cid} written to {FILE}:\n{text}"
    else:
        still = [f"{i}  {rest}" for i, state, rest in entries if state == "open"]
        print("\n".join(still) if still else "No open improvements.")
        print(f"File: {os.path.abspath(FILE) if old else FILE + ' (is created with the first entry)'}\nAdd one: ./film improve \"what was difficult, and what would help\"")
        return
    os.makedirs("docs", exist_ok=True)
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(new.rstrip() + "\n")
    print(said)


main()
