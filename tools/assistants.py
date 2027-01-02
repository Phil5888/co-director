#!/usr/bin/env python3
"""Writes the film's agents and skills for both assistants: Claude Code and Codex (ChatGPT). Docs: docs/ASSISTANTS.md.

Call (./film does it):  python3 -I co-director/tools/assistants.py [--check]     (run from the film folder)
  film-agents/film-*.md  →  .claude/agents/<name>.md    .codex/agents/<name>.toml
  film-skills/<name>/    →  .claude/skills/<name>/      .agents/skills/<name>/
Real files, no links: links do not survive git on Windows. --check changes nothing and ends with 1 if something is missing or old.
"""
import argparse
import json
import os
import re
import shutil
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EFFORTS = ("low", "medium", "high", "xhigh")
CLAUDE_MD = "@AGENTS.md\n"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def parse(path):
    """Front matter (flat "key: value   # comment" lines) and text of an agent file."""
    m = re.match(r"---\n(.*?)\n---\n(.*)", read(path), re.S)
    if not m:
        sys.exit(f"No front matter: {path}")
    meta, notes = {}, {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith('"'):
            value = json.loads(value)
        else:
            value, _, note = value.partition(" #")
            value, notes[key] = value.strip(), note.strip()
        meta[key] = value
    return meta, notes, m.group(2).strip() + "\n"


def claude_agent(path):
    return read(path)


def codex_agent(path):
    meta, notes, text = parse(path)
    out = ["# Written by ./film assistants from co-director/film-agents/. Do not edit here.",
           f"name = {json.dumps(meta['name'])}", f"description = {json.dumps(meta['description'], ensure_ascii=False)}"]
    effort = notes.get("model", "").rpartition("·")[2].strip().lower()
    if effort in EFFORTS:
        out.append(f'model_reasoning_effort = "{effort}"')       # no model: names change and depend on the account
    if "'''" in text:
        sys.exit(f"''' is not allowed in the text of an agent: {path}")
    return "\n".join(out) + f"\ndeveloper_instructions = '''\n{text}'''\n"


def wanted():
    files = {}
    folder = os.path.join(PKG, "film-agents")
    for f in sorted(os.listdir(folder)):
        if f.startswith("film-") and f.endswith(".md"):
            files[f".claude/agents/{f}"] = claude_agent(os.path.join(folder, f))
            files[f".codex/agents/{f[:-3]}.toml"] = codex_agent(os.path.join(folder, f))
    skills = os.path.join(PKG, "film-skills")
    for top, _dirs, names in os.walk(skills):
        for n in names:
            if n.startswith("."):
                continue
            rel = os.path.relpath(os.path.join(top, n), skills).replace(os.sep, "/")
            for base in (".claude/skills", ".agents/skills"):
                files[f"{base}/{rel}"] = read(os.path.join(top, n))
    return files


def unlink_parents(path):
    """Films from before had links here; writing through a link would change the package."""
    parts = path.split("/")
    for i in range(1, len(parts) + 1):
        p = "/".join(parts[:i])
        if os.path.islink(p):
            os.unlink(p)
        elif i < len(parts) and os.path.isfile(p):       # a link that git on Windows turned into a small text file
            os.unlink(p)


def behind_link(path):
    parts = path.split("/")
    return any(os.path.islink("/".join(parts[:i])) for i in range(1, len(parts) + 1))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--check", action="store_true")
    check = a.parse_args().check
    old = []
    for path, text in wanted().items():
        if os.path.isfile(path) and not behind_link(path) and read(path) == text:
            continue
        old.append(path)
        if not check:
            unlink_parents(path)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    if os.path.isfile("CLAUDE.md") and not os.path.exists("AGENTS.md"):
        old.append("AGENTS.md")
        if not check:
            shutil.move("CLAUDE.md", "AGENTS.md")
            with open("CLAUDE.md", "w", encoding="utf-8", newline="\n") as f:
                f.write(CLAUDE_MD)
            print("The rules moved from CLAUDE.md to AGENTS.md (both assistants read them there); CLAUDE.md now only loads that file.")
    if not old:
        print("Agents and skills are up to date for Claude Code and Codex.")
    elif check:
        print("Missing or old: " + ", ".join(old) + "\nFix: ./film assistants")
        return 1
    else:
        print("Written: " + ", ".join(old))
    return 0


if __name__ == "__main__":
    sys.exit(main())
