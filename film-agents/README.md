# Agents (`film-*`)

Source of all film agents. One file per agent, in the format of a Claude Code subagent. `./film assistants` writes them into the
film for both assistants: `.claude/agents/<name>.md` (Claude Code) and `.codex/agents/<name>.toml` (Codex). Run it after every change here.
Codex gets name, description, effort (the word after the `·` in the `model:` line) and text; it has no `tools:` limit, so the text itself must say
which files may be opened. Without subagent support: read the file and use its text as the prompt.
Severity levels of the image and continuity critique: `../docs/CRITIQUE.md`.

| Agent | Blind? | Job |
|---|---|---|
| `film-rule-checker` | no | contradictions between world rules, motives and shots |
| `film-story-critic` | yes | test viewer: what does not come across |
| `film-image-critic` | yes | what is readable in the pictures of a contact sheet |
| `film-continuity-checker` | no | does picture and data fit across cuts |

Pattern:
```
---
name: film-<name>
description: Only for animated film projects (Blender, ./film). <When to use it, in one sentence>
model: sonnet            # Sonnet · high      (opus | sonnet | haiku, then the effort)
tools: Read, Grep, Glob  # blind agents: no file tools beyond what they are handed
---
You are <role>. You know: <inputs>. You do not know: <what stays hidden>.
Task: …
Answer in the film language named in the task (default: English). IDs, levels and verdict words stay English.
Output: one line per finding "shots · finding · proposed severity · evidence", a hint at most half a sentence;
at the end "What works" and "Not checked". You change no files.
```
