# Claude and ChatGPT (Codex) side by side

The process is the same for both. Shared files say "the assistant"; this page says what that means for each. **Codex** is the part of ChatGPT
that works with files and commands on the computer (ChatGPT desktop app, or `codex` in the terminal).

| In the process | Claude Code | Codex (ChatGPT) |
|---|---|---|
| Rules of the film | `CLAUDE.md`, which loads `AGENTS.md` | `AGENTS.md` |
| Plugin | `/co-director:new-film` | the same plugin, skill `$co-director:new-film` (in the app: type `@` and choose it) |
| Agents (`film-*`) | `.claude/agents/*.md`, found by name | `.codex/agents/*.toml`, found by name once the project is trusted |
| Blind agent | starts without the chat by itself | spawn it with `fork_turns="none"`. The default passes on the whole chat, and then it is **not blind** |
| Agents have to be asked for | no | the film's rules ask for them at the steps named there: that counts as the request |
| Skill `film-block` | `.claude/skills/` | `.agents/skills/` |
| Model "Sonnet" | Sonnet | the everyday model offered in the app |
| Model "Opus" | Opus | the strongest model the account offers |
| Effort low, medium, high | the same | the same |
| Cannot switch model or effort yourself | ask the director | ask the director (model menu at the input field) |
| Works without asking, for `/goal` and "Unattended mode" | permission mode **Auto** | permission **Approve for me** |
| `/goal` | yes | yes, same command; not tried with this process |
| Coordinator project, threads (`CLAUDE_PROJECT.md`) | yes | no ready-made coordinator: one chat per step in the film folder ("Short chats" below) |
| How full is the chat | `/context` | `/status` |
| Blender MCP (optional) | connector or `.mcp.json` | Settings → MCP servers, or `codex mcp add` |
| The sandbox | asks for permission per command | commands may write only in the film folder and have no internet. Creating a film, `git commit`, installing, `./film style fetch` and possibly Blender itself need approval: ask for it, do not work around it |

`./film assistants` writes the agents and skills of `co-director/` into the folders of both assistants (run it after `co-director/` was
renewed); `./film assistants --check` only compares. Never edit the written files. A film from before this page that has only a `CLAUDE.md`:
the command moves its rules to `AGENTS.md`. Agents and skills of your own (other names) are left alone.

## Short chats
Every step reads the whole chat again, so long chats cost most, with either assistant. Everything the next chat needs is in `HANDOVER.md` and git,
never only in the chat. When to change: the film's `AGENTS.md`. How:
- **By hand (always works):** the director opens a new chat in the same folder (Codex: `/new`) and sends "Read HANDOVER.md and carry on."
- **Started by the assistant:** in some versions of the ChatGPT app a chat has tools to create other chats (not tried with this process). If you have
  them, offer it, and after the director's yes create **one** chat in the same folder (no worktree: renders and `HANDOVER.md` are not in git)
  with exactly that sentence, tell them its name, and do nothing more in the old chat. Otherwise by hand.
- Do not build a coordinator out of a normal chat that oversees others and reads their results: it gets long itself.
- `/compact` only shortens a chat with a summary that may lose details. A new chat with a good handover is better.

## Both on one film
They may take turns, also on different computers, because everything they need is in the film folder and in git: rules, story, scenes, scripts.
Not in git: `HANDOVER.md`, `renders/` and the reference pictures. So when the film moves to another computer, send `HANDOVER.md` and
`references/` along. Never let both work in the same folder at the same time.

## Windows
Native Windows, no WSL needed. `./film …` is a Bash script: `film.cmd` next to it starts it with the Bash that comes with **Git for Windows**,
so `./film` works in PowerShell too, from the film folder.
- Windows PowerShell 5 does not know `&&`. Instead of `cd FOLDER && ./film …` run `cd FOLDER` first, then `./film …`; give the director commands
  in the same way.
- Double-click "Start film.cmd" instead of "Start film.command".
- Open a picture or video for the director with `./film open FILE` (works on every system).
- Blender is found by itself under `C:\Program Files\Blender Foundation`; `BLENDER` in `film.conf` may keep the path of the Mac.
- **Codex sandbox:** Git Bash, and so `./film`, runs in the mode `elevated` (the one that asks for administrator rights once when it is set up), but not in
  `unelevated`: there it stops with "couldn't create signal pipe, Win32 error 5". `mxc` is not tested. On that error nothing is broken: run the command
  again with approval to run outside the sandbox, and tell the director that the other mode avoids it (`[windows]`, `sandbox = "elevated"` in
  `.codex/config.toml` in their user folder).
- A freshly installed program is found only after the app has been restarted.
