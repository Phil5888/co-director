# co-director

Your own short animated film with Blender and Claude.

You say what you want to see. Claude builds the film, shows you pictures and asks before it goes on.
You do **not need to program, read code or operate Blender**. You are the director, Claude is your co-director.

For the first film: **one scene, at most 30 seconds** (the "short path"). Four styles come with it: blocks (voxel, the
easiest start), paper-cut, needle felt and fur animals. The film itself can be in any language you choose.

> **Status:** work in progress. You do not have to program, but installing the programs once may still need the Terminal. The process was
> developed on one film, in German, and translated afterwards. Films have only been made with it on macOS. Neither the English version nor
> the plugin has been walked through by a newcomer yet.

## Why this exists
I wanted to learn something new without first having to master Blender, which is a complex skill of its own. co-director is the result of
that attempt. You install it as a Claude plugin, but it is **more than a classic skill**: every film gets its own folder with a process,
tools, film agents and a few skills.

What became clear while building it:

- **You create it together with Claude.** You bring the idea and the eye, Claude builds. You look, say what is off, and the film gets
  better round by round.
- **Show early.** Changing a rough storyboard is much cheaper than changing a finished scene.
- **Fresh eyes see more.** A critic that does not know your story looks at the pictures and says what it actually understands.
- **Tokens are worth saving.** See below.

### How the process saves tokens
Every step in a chat reads the whole conversation again, so long chats full of pictures are what costs most. At one point while the
process was being built, about 95 % of all tokens went into re-reading the history. What the process does about it:

- **Short sessions:** one step or one scene per session, then a new one that starts from a short handover note (`HANDOVER.md`).
- **Numbers before pictures:** scripts check framing, visibility and brightness first and report only problems. Claude looks at pictures
  only after that, bundled on one contact sheet.
- **Cheap previews first:** single stills, then a small preview, and full resolution only for signed-off scenes.
- **Waiting is nearly free:** rendering runs on your computer and costs no tokens, and Claude waits for it without asking again and again.
- **Review agents sparingly:** a round of critics is expensive, so it is used only where it pays off.
- **Small documents and a fitting model:** what Claude has to read stays short, and routine work goes to a cheaper model.

Details: [docs/LOOP.md](docs/LOOP.md) and [docs/WORKING_RULES.md](docs/WORKING_RULES.md).

## Contents
1. [What you need](#1-what-you-need-once)
2. [Add the plugin](#2-add-the-plugin-once)
3. [Start your film](#3-start-your-film)
4. [What happens then](#4-what-happens-then)

Also: [Why this exists](#why-this-exists) · [Without the plugin](#without-the-plugin) · [When something is stuck](#when-something-is-stuck) ·
[Longer films as a project](#longer-films-as-a-project) · [What is in this folder](#what-is-in-this-folder) · [License](#license)

## 1. What you need (once)
- A Mac. Windows and Linux are not tested.
- A paid Claude account (Pro or higher) and the **Claude app** for the Mac: <https://claude.ai/download>
- **Blender**, **Git**, **Python 3** with Pillow, and **ffmpeg**. You do not have to install them beforehand: Claude checks what is missing
  and helps you. By hand: [docs/INSTALLATION.md](docs/INSTALLATION.md)

## 2. Add the plugin (once)
**In the Claude app:** choose **Plugins** in the sidebar (or **Customize**, then **Plugins**), then **Add** → **Add marketplace**, enter
`Phil5888/co-director` and add **co-director** from it. While the repository is private, the app asks you to connect GitHub, and only people
with access to the repository can add it.

**Or in the Terminal**, if you have `claude` installed there:
```bash
claude plugin marketplace add Phil5888/co-director && claude plugin install co-director@co-director
```

A newer version later: on the Plugins page choose **Check for updates**, or in the Terminal
`claude plugin marketplace update co-director && claude plugin update co-director@co-director`.

## 3. Start your film
1. Make a new empty folder for your film, without spaces or accented letters in its name, for example `my_first_film`.
2. Start the Claude app, choose the tab **Code** at the top (not Chat, not Cowork) and start a new session.
3. Choose "Local" (your Mac) and that folder **right at the input field**, before you send the first message. Depending on the app version:
   - **Input field in the middle of the window:** in the first menu below it (folder) choose **Open a folder** and take your folder.
     In the second menu, **Runs on**, choose **Local**.
   - **Input field at the bottom:** in the line below it (older versions: above) click the environment on the far left, it may say "Cloud",
     and choose the top entry of the group **Local**. Next to it, at the project folder, choose **Open folder…** and your folder.
4. Model **Sonnet**; if there is an effort setting: **Medium**.
5. Write, in your own language if you like:
```text
/co-director:new-film I want to make a short animated film. I cannot program and I do not know Blender.
My idea: <tell in a few sentences what you want to see>
```

Claude checks your computer, asks for the language of your film and builds the film folder. You do **not need a claude.ai project**.

If Claude asks for permission to run a command, that is normal. If you are asked whether something may be deleted or changed outside your
film folder, ask what for first.

## 4. What happens then
| Step | You get | You say |
|---|---|---|
| Briefing | one page with the plan | "fine" or what is wrong |
| Characters (if there are any) | one picture per character | "fine" or what is wrong |
| Shots | a list: what is seen when | "fine" or what is wrong |
| Storyboard | one rough picture per shot | "fine" or what is wrong |
| Preview | the film in small resolution | wishes for changes or "fine" |
| Final render | the finished film (`renders/final/S01.mp4` in your film folder) | done |

**New chats:** a long chat gets expensive, so for a short film Claude asks you to start a new session after the storyboard, after the
first preview and after every second round of changes. It gives you the sentence to send.

**Stop whenever you like.** Just write, for example, "We stop here, I need to sleep." Claude then saves where you are and what comes next
in the handover note (`HANDOVER.md`). To carry on another day: open the same folder in the Code tab, new session,
"Read HANDOVER.md and carry on."

Claude renders the pictures itself and tells you before it does. If you would rather use the render queue, say so.

**Comments straight onto the picture** (optional, Claude points it out after the preview): in the Finder, in your film folder, double-click
"Start film.command", leave the window open, comment in the browser, then write "I have commented" to Claude.
Guide: [docs/REVIEW.md](docs/REVIEW.md).

## Without the plugin
The same, with a few commands in the **Terminal** (Cmd+Space, type "Terminal", Enter): copy the line, paste it, press Enter.

1. Get the folder with the tools, here `~/repos/co-director` (`~` is your user folder), and check your computer:
   ```bash
   mkdir -p ~/repos && cd ~/repos && git clone https://github.com/Phil5888/co-director.git
   cd ~/repos/co-director && ./film doctor
   ```
   If it ends with "Everything important is there.", go on. Otherwise each `MISSING` says what to do; then run `./film doctor` again. You can
   skip lines with `NOTE`.
2. Create your film. The folder must not exist yet or be empty.
   ```bash
   cd ~/repos/co-director && git pull && ./film new-project ~/repos/my_first_film --short
   ```
3. Open `my_first_film` in the Code tab as in [step 3](#3-start-your-film) and send this instead (complete the last line):
   ```text
   I want to make a short animated film. I cannot program and I do not know Blender.
   Read HANDOVER.md and CLAUDE.md and start with the briefing.
   Lead me step by step: one question at a time, explain technical terms, run commands yourself.
   When I should look at or approve something, open the picture or video for me and tell me what I can answer.

   My idea: <tell in a few sentences what you want to see>
   ```

## When something is stuck
- Write to Claude: "I don't understand that, explain it more simply" or "Stop".
- `./film doctor` in the film folder says whether something is missing: `cd ~/repos/my_first_film && ./film doctor`
- Just copy error messages into the chat.

## Longer films as a project
From several scenes or more than 30 seconds on, the full process applies ([docs/NEW_PROJECT.md](docs/NEW_PROJECT.md)):
say so when Claude asks for the length. Without the plugin, create the
film **without** `--short`:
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
   A thread says how long a render takes. The coordinator checks running threads whenever I write and when one takes longer than that.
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
| `styles/` | style packs: `voxel` (blocks), `papercut`, `felt`, `fur` ([styles/README.md](styles/README.md)) |
| `film-agents/`, `film-skills/` | agents and skills (`film-*`) that every film gets |
| `.claude-plugin/`, `skills/` | the Claude plugin: one skill that starts a new film (`/co-director:new-film`) |

Every new film gets a copy of this folder (without the plugin's files) as `co-director/` and a command `./film`. A plugin update therefore
changes films you create afterwards, not films you already have. Things that belong to one film (story, shot list,
critique, logs, own tools) never belong here. Change the process here, not in a film's copy.

## License
MIT, see [LICENSE](LICENSE).
