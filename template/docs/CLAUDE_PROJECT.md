# claude.ai project for the film

The project is a coordinator project. Setup step by step with a start prompt: `co-director/README.md` "Longer films as a project".
The repo is authoritative, `HANDOVER.md` first.

- **Coordinator** (project chat): takes requests, plans, starts one thread per roadmap step with access to the film folder, keeps the overview.
- **Thread**: works through one step, reports (shape: `STEP_SIZES.md`), overwrites `HANDOVER.md` at the end. Refer to roadmap step and date.
- **Project memory:** preferences and pointers only (repo path, remote, test viewer). No state, no decisions, no commands: those are in the repo.
- **Project files:** no copies of repo documents (copies are outdated within a week).
