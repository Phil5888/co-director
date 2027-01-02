# Your film

This is your film folder. You do **not need to program, read code or operate Blender**.
Full guide (installation, flow, help): [co-director/README.md](co-director/README.md)

## How to start
1. Open this folder in the app of your assistant:
   - **Claude app:** tab **Code**, at the input field choose **Local** and this folder. In the terminal you can also run `claude` in this folder.
   - **ChatGPT app:** choose **Codex**, open this folder as a project and say that you trust it. In the terminal: `codex` in this folder.
2. Copy the start prompt, complete the last line, send it. You may write in your own language.
```text
I want to make a short animated film. I cannot program and I do not know Blender.
Read HANDOVER.md and AGENTS.md and start with the briefing.
Lead me step by step: one question at a time, explain technical terms, run commands yourself.
When I should look at or approve something, open the picture or video for me and tell me what I can answer.

My idea: <tell in a few sentences what you want to see>
```
To stop, just write, for example, "We stop here, I need to sleep." The assistant then saves the handover note.
Something about the process was difficult or could be better? Just say so ("note that for co-director"): it goes into `docs/IMPROVEMENTS.md`, which
you can pass on. Nothing is sent by itself.
To continue later: new session in this folder, "Read HANDOVER.md and carry on."

## Where things are
| Path | Content |
|---|---|
| `docs/BRIEFING.md` | your plan on one page |
| `references/` | models (pictures, links), optional |
| `renders/scenes/` | the latest preview of every scene (video + single frames) |
| `renders/sheets/` | overview pictures to look at |
| `renders/final/` | the finished film |
| `renders/` as a whole | everything rendered; the review tool shows it as a tree (layout: `co-director/docs/RENDERS.md`) |
| `Start film.command` (Windows: `Start film.cmd`) | double-click: watch and comment the film in the browser |
| `HANDOVER.md`, `AGENTS.md`, `CLAUDE.md` | state and rules for the assistant |
