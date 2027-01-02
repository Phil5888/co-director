# Working rules

For all films. What belongs to one film (state, lessons, measurements) is in the film repo: `HANDOVER.md`, `docs/LESSONS.md`, roadmap.

## Start of a session (the assistant)
1. `./film status`. Tidy up merged branches (see "Branches"). If it shows the weekly look at the disk, pass it on in one sentence.
2. Read `HANDOVER.md` (git-ignored, gets overwritten, shape: `HANDOVER_TEMPLATE.md`), confirm the state in one sentence, set and name model
   and effort from the roadmap.
3. Read only the files listed for the step.
4. If building (P2, P6): is Blender with the MCP server open (throwaway window)? Otherwise ask the director to start it (`BLENDER_MCP.md`).

## End of a session (the assistant)
Overwrite `HANDOVER.md` (the next session starts with it; no separate start prompt needed), file lessons, tick the roadmap, merge after OK,
delete the merged branch locally, `./film backup`.
No "what happened in session X" block: that is in git and the decision log. `HANDOVER.md` at most about 6 KB.

## Short sessions
Short path: the only points to change chats are listed in the film's `AGENTS.md`.
One step or one review piece (rule: one scene, `REVIEW.md`) per session, then a fresh one with `HANDOVER.md`. Cost = length of the
conversation × number of steps, because every step reads everything so far again. Hence also: bundle fixes, open pictures sparingly, do
routine work with a smaller model. When you end a chat, tell the director in one short sentence why: efficiency (a new chat costs less).

## Preview ladder (cheap first)
| Step | What | Who | Takes | When |
|---|---|---|---|---|
| 0 | `./film check`, dry run without Blender | The assistant | seconds to 1 min | always |
| 0b | build and measure via Blender MCP, at most 3 viewport pictures per build step | The assistant | seconds | when building places, characters, props |
| 1 | stills per shot (`./film stills`) or variant sheet | The assistant or queue | minutes | after every change of camera, light, pose |
| 2 | 50 % preview of the scene (`./film preview`) | The assistant or queue | minutes | when the stills fit |
| 3 | scene in full resolution (`./film final --shots …`) | The assistant or queue | by engine | only for signed-off scenes |

Rule: a step only when the one before has passed. Brightness is checked by `./film stills-check`, not by eye after the render.

## Who renders
**Two cases:** if the assistant can start Blender itself (it runs on your computer, `BLENDER` in `film.conf` executable), `./film` renders
directly and no queue is needed. If the assistant runs where Blender cannot be started (virtual machine, cloud), or with `--queue`, the queue is used:
once in the terminal `cd ~/repos/<FILM> && ./film queue` (runs until Ctrl+C, picks up new jobs itself; notification on macOS after each render).
`./film queue-status` shows whether it is alive (pulse in `jobs/.alive`; a job in `jobs/running/` counts as alive unless the queue was
closed during it); `./film wait` says so on `STILL_OPEN` and stops with `STUCK` if nobody is working on the job. `./film running` shows what
renders or waits right now (`LOOP.md` "Work in the background"). After a change to `render_queue.sh`, stop the queue once and restart it, otherwise the old version keeps running.
The assistant drops jobs as scripts into `jobs/pending/`; the queue runs them in order and writes `jobs/done/<name>.log` and `<name>.status`
(exit code). The assistant reads log and pictures and carries on.
**Security:** the queue runs whatever lies in `jobs/pending/`. Run it only in your own project folder.
Before the first render of a new film test `./film smoke` once.

## Giving feedback (director)
- Per shot ID and bundled: "S02-03: dog too dark, camera 1 m higher; S02-05: fine."
- Settle before building (grilling): view direction, side in the room, face visible yes/no, what falls where.
- Decisions that are taken "later" go into `docs/ROADMAP.md` at the step where they apply (no separate to-do file).

## Model and effort (cheapest that fits)
The names stand for two levels, also outside Claude: Sonnet = everyday model, Opus = strongest model (`ASSISTANTS.md`).

| Kind of task | Model | Effort |
|---|---|---|
| updating docs, small changes to a clear spec | Sonnet | low |
| new code to a clear spec | Sonnet | medium |
| tricky things without a clear cause (rig, drivers, performance) | Sonnet | high |
| open design and decisions (design, planning, grilling) | Opus | medium |
| the core, where getting it right is the hard part (architecture, pilot scene) | Opus | medium–high |

The assistant recommends model and effort with one sentence of reasoning before every new step; fixes after a review start with Sonnet · high and the
stop rule in `REVIEW.md`. If a Sonnet session is stuck twice on the same problem: stop and restart with Opus.

## Commits
While fine-tuning (camera, light, pose) collect and commit only after the director's OK. One commit per intention
("S4.2: dog and camera in S02"), not per parameter.

## Branches
Merged branches are tidied up: locally the assistant deletes them after the merge with `git branch -d` (refuses unmerged ones; never `-D`), at the
start of a session also leftovers: `git branch --merged main | grep -v -E '^\*|^ *main$' | xargs git branch -d`.
On the remote whoever pushes deletes them (name the command in the handover): `git push origin --delete feature/<name>`, then `git fetch --prune`.
Unmerged branches stay and are listed in the handover.
A second folder of the repository (working copy) is made and removed only with `./film working-copies` (`RENDERS.md` "Tidying up").

## Keep documents small
Every file the assistant reads costs context. Target and maximum sizes (`./film docs-check` warns above 20 KB):
| File | Target | When it grows |
|---|---|---|
| `HANDOVER.md` | ≈ 6 KB | overwrite, never append |
| `docs/DECISIONS.md` | current phase only | at the end of a phase into `docs/archive/DECISIONS_<version>.md`; read with `./film d` |
| `docs/LESSONS.md` | ≤ 15 KB, by topic | move general things into the process at the end of a phase and delete them here; no sections per phase |
| `docs/story/CRITIQUE.md` | latest run per object | older runs into `docs/archive/` |
| character sheets, process docs | ≤ 20 KB | split by subtopic |
Hurdles and suggestions about the process itself: `./film improve` → `docs/IMPROVEMENTS.md`, passed on by hand to whoever looks after co-director.
General lessons belong in the process (skill, agent, checklist), not in the film's lessons; only dimensions, places and costs stay with the film.

## Tool traps
- Turn format-on-save off for film repos (Markdown tables and Python get reformatted during search and replace).
- After mass replacements (regex) check that nothing slipped into comments or wrong fields.

## Process
Phases, sign-offs, step sizes, critique, ways back, skills and agents: `README.md` in this folder. Render loop: `LOOP.md`.
