# claude.ai project for the film

The project is a coordinator project. Setup step by step with a start prompt: `co-director/README.md` "Start a longer film as a project".
The repo is authoritative, `HANDOVER.md` first.

- **Coordinator** (project chat): takes requests, plans, starts one thread per roadmap step with access to the film folder, keeps the overview.
- **Coordinator checks running work:** whenever the director writes, and when a step takes longer than its thread announced, look at the
  state and the last message of the threads that are not finished (not their whole history). A thread that shows no progress: ask it to run
  `./film running` and report (`co-director/docs/LOOP.md` "Work in the background").
- **Thread**: works through one step, reports (shape: `STEP_SIZES.md`), overwrites `HANDOVER.md` at the end. Refer to roadmap step and date.
- **Project memory:** preferences and pointers only (repo path, remote, test viewer). No state, no decisions, no commands: those are in the repo.
- **Project files:** no copies of repo documents (copies are outdated within a week).
