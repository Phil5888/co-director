---
name: new-film
description: Starts a new short animated film with Blender and co-director - checks the installation, creates the film folder and begins the briefing. Use when someone wants to make an animated film or short and has no co-director film folder yet. Needs Claude Code or Codex on their own computer.
---
# Start a new film

`<PKG>` below is the co-director package: `${CLAUDE_PLUGIN_ROOT}`. If that still reads like a variable (Codex), it is the folder two levels
above the folder of this file, the one that contains `film`, `docs/` and `styles/`; use its absolute path. The person is the director: they do not need to program, read code or operate
Blender, so you run the commands. Talk in the language they write in and ask one question at a time. Do not change files inside the
package folder.

## 0. Check where you are
- Blender runs on the director's own computer. In claude.ai chat, Cowork or a cloud session create nothing: tell them to use the Claude app,
  tab **Code**, **Local** (or `claude` in a terminal), or Codex in the ChatGPT desktop app, on their computer, and stop. Whole films have only
  been made on macOS. On Windows say so and read `<PKG>/docs/ASSISTANTS.md` "Windows" first; on Linux say so and ask whether to try.
- **Codex:** read `<PKG>/docs/ASSISTANTS.md` first. Creating the film writes outside the sandbox: ask for approval with the command.
- In a project with a coordinator, the coordinator does not run this itself: it starts a thread on the director's computer in the film
  folder, and that thread follows these steps.
- A current folder with `film.conf` is already a film: do not create a second one. Read `HANDOVER.md` and `AGENTS.md` and carry on.

## 1. Check the installation
    bash "<PKG>/film" doctor                 (Windows: & "<PKG>\film.cmd" doctor)
On Windows **Git for Windows** comes first, because `film.cmd` needs its Bash: `winget install --id Git.Git -e`.
For each `MISSING` line: say in one sentence what it is for, ask before installing, install it (`<PKG>/docs/INSTALLATION.md`)
and run `doctor` again. If an installer needs their password or a window, tell them exactly what to do, one step at a time. `NOTE` lines can
wait. Go on only when nothing is missing.

## 2. Ask, one question at a time (skip what they already said)
1. **Film language** (suggest the one they write in): a code such as `en`, `de`, `pt-BR`.
2. **Length:** for a first film one scene of at most 30 seconds (recommended), or longer.
3. **Look:** show before you ask: one demo picture per included style, side by side and labelled
   (`bash "<PKG>/film" open "<PKG>/styles/overview.jpg"`, Windows with `film.cmd`; if they cannot see their computer's screen from where they chat, send them the
   picture as a file). Then ask: blocks (`voxel`, recommended for a first film), paper-cut (`papercut`), needle felt (`felt`), cheeky cartoon anime (`anime1`), fight anime (`anime2`),
   watercolor (`watercolor`) or their own style (`own`). Say with the question that `anime2` is harder than the others and needs more fine-tuning
   (more rounds of corrections, so more time and tokens). If they pick it for a first film, say so once more, then respect their choice.
   For their own style, encourage them to add example pictures (screenshots, film stills,
   drawings or links): a picture says more than a description. They are not required.
4. **Folder:** if the current folder is empty (`.claude`, `.codex`, `.agents` and `.DS_Store` do not count), offer to use it; otherwise propose
   `~/repos/<name>`. The name may contain letters, digits, dot, dash and underscore.

## 3. Create the film
    bash "<PKG>/film" new-project "<folder>" --lang <code> --style <voxel|papercut|felt|anime1|anime2|watercolor|own> --short
On Windows again with `& "<PKG>\film.cmd" new-project …`. Leave out `--short` for a longer film. Always pass `--lang`, otherwise the command waits for input. Pass `--director "<name>"` only if they
told you how they want to be addressed.

## 4. Own style: collect example pictures
Only with `--style own`: ask "Is there something your film should look like, or do you have drawings of your own?" If they have pictures, open the folder for them
(in the film folder `./film open references/style`), ask them to drag them in and to say what they like about each; note source and remark in
`<folder>/references/SOURCES.md`. Otherwise search the web and let them choose from a numbered sheet:
`cd "<folder>" && ./film style fetch "<page or picture address>" …`, then `./film style pick <numbers>`. The whole way to the new look is in
`<folder>/co-director/docs/NEW_STYLE.md`; it comes right after the briefing.

## 5. Hand over
- **The film folder is the current folder:** read `HANDOVER.md` and `AGENTS.md` now and start the briefing. Do not ask for a new session
  here; the film's `AGENTS.md` says when to change chats. Its critic agents may not be loaded in this chat: then start a general agent with
  the text of `co-director/film-agents/<name>.md` as its prompt and the model named there (Codex: `fork_turns="none"`), plus only the input it names.
- **It is another folder:** tell them to open it in a new session (Claude app: Code tab, Local; ChatGPT app: Codex, open the folder as a project and trust it) and to send the start prompt from its `README.md`.
