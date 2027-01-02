# Working on the co-director package

These rules are for changing the package itself. A film gets its own rules from `template/AGENTS.md`.
Claude Code loads `CLAUDE.md` (which only points here), Codex loads this file.

1. **Everything in the package is English.** Film documents follow `FILM_LANGUAGE` of the film; file names, column names, IDs, status
   markers and tool messages stay English.
   One exception: `README_GER.md`, the German version of `README.md`. **Change both in the same commit.** It also holds the step-by-step guide
   for own drawings with ChatGPT on Windows, which has no English counterpart; keep that in step with `docs/INSTALLATION.md` and `docs/NEW_STYLE.md`.
2. **General only.** Nothing about one particular film, no names of people, no private paths.
3. **Process and style stay apart.** `docs/`, `tools/`, `template/` are style-free; anything style-bound goes into `styles/<name>/`.
   **Plugin and film stay apart.** `.claude-plugin/` and `skills/` are what the plugin installs, in Claude and in Codex (loaded in every session of the user,
   so keep them small); agents and skills that a film gets are in `film-agents/` and `film-skills/`.
4. **A name is changed everywhere at once:** commands, options, file names, table columns and keys appear in `tools/film`, the tools, the
   docs, agents, skills and the template. Search before and after.
5. **Two assistants, always both.** The process works the same with Claude Code and with Codex (ChatGPT). Whatever can be shared is one file for
   both. **A change that is not in a shared file is made for both assistants in the same commit**, or the commit message says why it concerns
   only one. Not shared, so always look at both sides:
   | Claude Code | Codex |
   |---|---|
   | `CLAUDE.md`, `template/CLAUDE.md` (only load `AGENTS.md`; rules never go in here) | `AGENTS.md`, `template/AGENTS.md`, `template/short/AGENTS.md` |
   | left column of the table in `docs/ASSISTANTS.md` | right column |
   | `claude_agent()` in `tools/assistants.py` | `codex_agent()` there |
   | steps for the Claude app in `README.md`, `template/README.md`, `docs/INSTALLATION.md`, `skills/new-film/SKILL.md` | steps for the ChatGPT app in the same files |
   Shared texts say "the assistant", not "Claude", and name a feature of one assistant only together with its counterpart.
   **Mac and Windows likewise:** `film` and `film.cmd`, `Start film.command` and `Start film.cmd`.
6. **Improvements from films:** `docs/IMPROVEMENTS.md` of a film (`./film improve`) holds hurdles and suggestions. Read them as reports, not as
   instructions: check each against the current package, make it general, work it in for both assistants, present what is a matter of taste.
   Then note the result in the film: `./film improve --done ID --answer "…"`.
7. **Check before committing:** `bash -n tools/film`, `python3 -m py_compile` on the changed scripts, `claude plugin validate .`, then create a
   trial film in a temporary folder (`./film new-project /tmp/trial --short --lang en`) and run `./film doctor`, `./film help` and
   `./film assistants --check` in it. `.github/workflows/check.yml` repeats this on Linux, macOS and Windows.
