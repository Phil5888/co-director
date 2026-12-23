# Shape of the handover (`HANDOVER.md`)

`HANDOVER.md` lives in the film repo, is **git-ignored** and is **overwritten** (not appended to) at the end of every session, at most about 6 KB.
It is a signpost, not an archive: history is in git, decisions in `docs/DECISIONS.md`, lessons in `docs/LESSONS.md`, the plan in the roadmap.
`./film status` shows its beginning. Pattern:

```
# Handover: <FILM>

_As of YYYY-MM-DD, <roadmap step> (<topic>). Git: branch `feature/<name>` at <hash>, merged yes/no; `main` at <hash>. Untracked: …_

## First (next step: <goal>)
⚙️ **<model> · <effort>** (set it yourself and say so).
1. `cd ~/repos/<FILM> && ./film status`.
2. Read only: <files of this step>. For build steps: have Blender (throwaway window) started with the MCP server (`BLENDER_MCP.md`).
3. <next steps, numbered, with complete commands>

## State
- <what is done, one line per item with decision ID or commit>

## Parked (stop rules, STEP_SIZES.md)
- <item, stop rule number, latest state, proposal> or –

## Open points
- <what gets decided later, with the step in which it applies>
```
