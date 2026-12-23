# co-director

Your own short animated film with Blender and Claude.

You say what you want to see. Claude builds the film, shows you pictures and asks before it goes on.
You do **not need to program, read code or operate Blender**. You are the director, Claude is your co-director.

For the first film: **one scene, at most 30 seconds** (the "short path"). One style comes with it: blocks (voxel). The film itself can be in
any language you choose.

> **Status:** early. The process was developed on one film, in German, and translated afterwards. Tested on macOS only. The English version
> has not yet been walked through by a newcomer.

## Contents
1. [What you need](#1-what-you-need-once)
2. [Check that everything is there](#2-check-that-everything-is-there)
3. [Create your film](#3-create-your-film)
4. [Open the new folder in Claude](#4-open-the-new-folder-in-claude)
5. [Start prompt](#5-start-prompt-copy-complete-the-last-line-send)
6. [What happens then](#6-what-happens-then)

Also: [When something is stuck](#when-something-is-stuck) · [Longer films as a project](#longer-films-as-a-project) ·
[What is in this folder](#what-is-in-this-folder) · [License](#license)

## 1. What you need (once)
- A Mac. Windows and Linux are not tested.
- A paid Claude account (Pro or higher) and the **Claude app** for the Mac: <https://claude.ai/download>
- **Blender**, **Git**, **Python 3** with Pillow, and **ffmpeg**. How to install them: [docs/INSTALLATION.md](docs/INSTALLATION.md)
- This folder with the tools, here `~/repos/co-director` (`~` is your user folder):
  ```bash
  mkdir -p ~/repos && cd ~/repos && git clone https://github.com/Phil5888/co-director.git
  ```

You type the commands in the **Terminal** (Cmd+Space, type "Terminal", Enter): copy the line, paste it, press Enter.

## 2. Check that everything is there
```bash
cd ~/repos/co-director && git pull && ./film doctor
```
`git pull` fetches the latest version. If it ends with "Everything important is there.", go on. Otherwise each `MISSING` says what to do;
then run the same command again. You can skip lines with `NOTE`.

## 3. Create your film
Replace `my_first_film` with a name without spaces or accented letters. The folder must not exist yet.
```bash
cd ~/repos/co-director && ./film new-project ~/repos/my_first_film --short
```
It asks for the language of your film (`en`, `de`, `fr`, …). Claude then talks to you and writes the film documents in that language; file
names and tool messages stay English. You get a **new folder that stands on its own**. You copy nothing by hand.

## 4. Open the new folder in Claude
1. Start the Claude app, choose the tab **Code** at the top (not Chat, not Cowork) and start a new session.
2. Choose "Local" (your Mac) and the folder **right at the input field**, before you send the first message. Depending on the app version:
   - **Input field in the middle of the window:** in the first menu below it (folder) choose **Open a folder** and take `my_first_film`
     (in your user folder under `repos`). In the second menu, **Runs on**, choose **Local**.
   - **Input field at the bottom:** in the line below it (older versions: above) click the environment on the far left, it may say "Cloud",
     and choose the top entry of the group **Local**. Next to it, at the project folder, choose **Open folder…** and `my_first_film`.
3. If it shows **Local** and `my_first_film`, it is right.
4. Model **Sonnet**; if there is an effort setting: **Medium**.

You do **not need a claude.ai project**. Claude then only knows what is in the folder, plus your personal settings.

If Claude asks for permission to run a command, that is normal. Commands starting with `./film` are our tools. If you are asked whether
something may be deleted or changed outside your film folder, ask what for first.

## 5. Start prompt (copy, complete the last line, send)
You may write it in your own language.
```text
I want to make a short animated film. I cannot program and I do not know Blender.
Read HANDOVER.md and CLAUDE.md and start with the briefing.
Lead me step by step: one question at a time, explain technical terms, run commands yourself.
When I should look at or approve something, open the picture or video for me and tell me what I can answer.

My idea: <tell in a few sentences what you want to see>
```

## 6. What happens then
| Step | You get | You say |
|---|---|---|
| Briefing | one page with the plan | "fine" or what is wrong |
| Characters (if there are any) | one picture per character | "fine" or what is wrong |
| Shots | a list: what is seen when | "fine" or what is wrong |
| Storyboard | one rough picture per shot | "fine" or what is wrong |
| Preview | the film in small resolution | wishes for changes or "fine" |
| Final render | the finished film (`renders/final/S01.mp4` in your film folder) | done |

To carry on another day: open the same folder in the Code tab, new session, "Read HANDOVER.md and carry on."

Claude renders the pictures itself and tells you before it does. If you would rather use the render queue, say so.

**Comments straight onto the picture** (optional, Claude points it out after the preview): in the Finder, in your film folder, double-click
"Start film.command", leave the window open, comment in the browser, then write "I have commented" to Claude.
Guide: [docs/REVIEW.md](docs/REVIEW.md).

## When something is stuck
- Write to Claude: "I don't understand that, explain it more simply" or "Stop".
- `./film doctor` in the film folder says whether something is missing: `cd ~/repos/my_first_film && ./film doctor`
- Just copy error messages into the chat.

## Longer films as a project
From several scenes or more than 30 seconds on, the full process applies ([docs/NEW_PROJECT.md](docs/NEW_PROJECT.md)):
create the film **without** `--short`.
```bash
cd ~/repos/co-director && ./film new-project ~/repos/my_long_film
```
A long chat gets expensive, because Claude reads the whole history again and again. There are two ways:

- **Without a project (simpler):** open the folder in the Code tab as above and start a **new session** per step or scene:
  "Read HANDOVER.md and carry on."
- **As a project with a coordinator:** you talk to a coordinator that starts a separate thread for every step and keeps the overview.
  More comfort, but more setup and usage.

### Setting up a project
Projects are a beta of Claude and not yet enabled in every account. Menus may be named differently; the
[official guide](https://code.claude.com/docs/en/claude-projects) is authoritative. This way has not been tried with a newcomer yet.

Blender only runs on your Mac, so the threads have to work **on your computer**, not in the cloud. You do not need a GitHub account for that.

1. In the Claude app under **Settings**, at Claude Code, set **Remote Control** to **Only start new sessions** and add `my_long_film` to the
   list **Folders**. Also there: set **Keep computer awake for Claude Code** to **While Remote Control is on**.
2. In the tab **Code** choose **Projects** on the left (otherwise under **More**), then **New project**. Enter a name, leave
   **Project coordinator** on, select no repository.
3. In the project, under the gear **Project settings → General → Project instructions**, paste this:
   ```text
   We are making an animated film. The film folder is ~/repos/my_long_film on my Mac.
   Every thread works on my Mac in this folder, not in the cloud, and first reads HANDOVER.md and CLAUDE.md.
   Only one thread at a time. At the end it overwrites HANDOVER.md.
   I cannot program and I do not know Blender: explain technical terms, run commands yourself.
   Approvals only from me.
   ```
4. Send this start prompt to the project chat:
   ```text
   I want to make a longer animated film. Start a thread on my Mac in the folder ~/repos/my_long_film.
   It should read HANDOVER.md and CLAUDE.md and start with the briefing: one question at a time.
   After every step show me what I should look at or approve, and wait for my OK before the next one begins.

   My idea: <tell in a few sentences what you want to see>
   ```

If Claude asks whether it may work in the folder, choose **Allow once** or allow the folder permanently. Threads on your Mac usually run
commands **without asking** (auto mode). The app has to stay open and the Mac awake.

## What is in this folder
| Folder | Content |
|---|---|
| `docs/` | the process: phases and sign-offs, critique, revision, render loop ([docs/README.md](docs/README.md)) |
| `tools/` | `film` (all commands) and the tools behind it |
| `template/` | the skeleton of a new film |
| `styles/` | style packs; `voxel` (blocks) is included ([styles/voxel/README.md](styles/voxel/README.md)) |
| `agents/`, `skills/` | film agents and skills (`film-*`) |

Every new film gets a copy of this folder as `co-director/` and a command `./film`. Things that belong to one film (story, shot list,
critique, logs, own tools) never belong here. Change the process here, not in a film's copy.

## License
MIT, see [LICENSE](LICENSE).
