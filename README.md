**Deutsch:** [Diese Seite auf Deutsch lesen](README_GER.md)

# co-director

Your own short animated film with Blender and Claude.

<p align="center">
  <img src="media/demo.webp" width="720" alt="Silent clip with shots from three films: a village of blocks at night, a needle-felted creature beside a giant dandelion, a paper-cut boy in a forest">
  <br>
  <em>Shots from three films made with co-director: blocks, needle felt and paper-cut (no sound yet).</em>
</p>

<p align="center">
  <img src="media/insects.webp" width="640" alt="Silent clip in the anime 1 style: four insects play a rock concert in a stadium">
  <br>
  <em>From the short film "Insects", the first one in the <a href="styles/anime1/README.md">anime 1</a> style (excerpt, silent here).
  <a href="https://www.youtube.com/watch?v=M04EUoycScw">Watch the whole film on YouTube</a>.
  The characters are based on drawings by <a href="https://www.instagram.com/gelwert">@gelwert</a>, used with permission.</em>
</p>

<p align="center">
  <img src="media/red_thread.webp" width="640" alt="Silent clip in the watercolor style: a child and a striped cat play with a red ball of wool, first in a room, then on a meadow, and rest under a tree in the evening">
  <br>
  <em>From the short film "The Red Thread", the first one in the <a href="styles/watercolor/README.md">watercolor</a> style (excerpt, silent here).
  <a href="https://www.youtube.com/watch?v=scfT83E4Dr8">Watch the whole film on YouTube</a>.</em>
</p>

**Watch the films:** finished films made with co-director are on the YouTube channel
[co-director-films](https://www.youtube.com/channel/UCutqEZuKvbpaDhNIdZMmI8A), and more will follow:

- ["The Bell Tower"](https://www.youtube.com/watch?v=IPLFfbQ6nZU) (blocks)
- ["Insects"](https://www.youtube.com/watch?v=M04EUoycScw) (anime)
- ["The Firefly"](https://www.youtube.com/watch?v=_9xqjuztflk) (paper-cut)
- ["The Dandelion"](https://www.youtube.com/watch?v=EJdpJiJUeSc) (needle felt)
- ["The Red Thread"](https://www.youtube.com/watch?v=scfT83E4Dr8) (watercolor)
- ["Kairen vs. Vorath"](https://www.youtube.com/watch?v=9F5m9B8Yvx8) (anime fight)

You say what you want to see. Claude builds the film, shows you pictures and asks before it goes on.
You do **not need to program, read code or operate Blender**. You are the director, Claude is your co-director.

**With ChatGPT instead of Claude:** the same process also runs with Codex, the part of ChatGPT that works on your computer. Wherever this page says
Claude, read ChatGPT; how to start is in [With ChatGPT (Codex)](#with-chatgpt-codex). New, and no whole film has been made that way yet.

For the first film: **one scene, at most 30 seconds** (the "short path"). Six styles come with it: blocks (voxel, the
easiest start), paper-cut, needle felt, two anime looks and watercolor.
The second anime look (`anime2`, fights with auras and energy beams) is harder than the others: expect more fine-tuning. For a look of your own, or one like a film you know, Claude offers reference pictures
to choose from and puts them beside its own pictures until you are happy ([docs/NEW_STYLE.md](docs/NEW_STYLE.md), used for one
whole film so far, "The Red Thread"). The film itself can be in any language you choose.

> **Status:** work in progress. You do not have to program, but installing the programs once may still need the Terminal. The process was
> developed on one film, in German, and translated afterwards. Films have only been made with it on macOS and with Claude; Windows and ChatGPT (Codex) are new. Neither the English version nor
> the plugin has been walked through by a newcomer yet.
>
> **Sound is in beta:** generating and finding sounds is still being tried out. A short film does not get sound yet, it comes out silent; what you get is a **cue sheet** (`./film cue-sheet`): a checklist of every sound the shot list calls for, with time and what is on screen.

## What you see on the way
Pictures from one 30-second test film in needle felt. You look, say what you want, and Claude goes on.

**Check your characters**, one picture each (with two variants if you want to choose):

<img src="media/characters.webp" width="720" alt="Two needle-felted characters side by side: a small pink one with long floppy ears and a big sleeping blue one">

**Check the storyboard** before anything is built in detail: one rough picture per shot, with what happens and what you hear.

<img src="media/storyboard.webp" width="720" alt="Storyboard sheet with seven shots of the film, each with action and sound">

**Comment straight onto the picture** of the preview:

<img src="media/review.webp" width="720" alt="Review tool in the browser: a film frame with comment pins and a comment being typed">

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
3. [Start a short film](#3-start-a-short-film)
4. [What happens then](#4-what-happens-then)
5. [Start a longer film as a project](#5-start-a-longer-film-as-a-project)

Also: [What you see on the way](#what-you-see-on-the-way) · [Why this exists](#why-this-exists) · [Without the plugin](#without-the-plugin) · [With ChatGPT (Codex)](#with-chatgpt-codex) · [When something is stuck](#when-something-is-stuck) ·
[What is in this folder](#what-is-in-this-folder) · [License](#license)

## 1. What you need (once)
- A Mac, or a Windows PC (new: the tools are tested there, a whole film is not; steps in
  [docs/INSTALLATION.md](docs/INSTALLATION.md#windows)). Linux is not tested.
- For ChatGPT see [below](#with-chatgpt-codex); otherwise a paid Claude account (Pro or higher) and the **Claude app** for the Mac: <https://claude.ai/download>
- **Git**, before you add the plugin: open the app "Terminal" (Cmd+Space, type "Terminal"), paste `xcode-select --install`, press Enter and
  confirm the window. If it says the tools are already installed, you are done. This usually brings **Python 3** too.
- **Blender** (tested with 5.2 LTS) from <https://www.blender.org/download/>, dragged into the **Applications** folder.
- **Pillow** (an add-on for Python) and **ffmpeg**, both installed with [Homebrew](https://brew.sh): `brew install pillow ffmpeg`

Apart from Git you do not have to install them beforehand: when you start your first film, Claude checks what is missing and helps you.
Details: [docs/INSTALLATION.md](docs/INSTALLATION.md). Sound (beta, longer films only) additionally needs a free
[Freesound API key](https://freesound.org/apiv2/apply) and the Python add-on numpy.

## 2. Add the plugin (once)
**In the Claude app:** choose **Plugins** in the sidebar (or **Customize**, then **Plugins**), then **Add** → **Add marketplace**, enter
`Phil5888/co-director` and add **co-director** from it.

**Or in the Terminal**, if you have `claude` installed there:
```bash
claude plugin marketplace add Phil5888/co-director && claude plugin install co-director@co-director
```

A newer version later: on the Plugins page choose **Check for updates**, or in the Terminal
`claude plugin marketplace update co-director && claude plugin update co-director@co-director`.

## 3. Start a short film
One scene, at most 30 seconds, one chat at a time. Take this way for your first film.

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

**After the storyboard you choose** how the film gets built up to the preview:
- **Step by step** (as before): you can steer early, but you have to be there.
- **In one go with `/goal`:** Claude works on its own until the preview is there, and you can go away. Whether it is finished is checked by a
  second model that reads only the chat and sees no pictures, so mistakes in the picture are found only when you look, and correcting them
  can cost more tokens. Claude gives you the command to paste. Not yet tried on a real film.

Either way nothing is rendered in full quality before you say "fine".

**New chats:** a long chat gets expensive, so for a short film Claude asks you to start a new session after the storyboard, after the
first preview and after every second round of changes. It gives you the sentence to send.

**Stop whenever you like.** Just write, for example, "We stop here, I need to sleep." Claude then saves where you are and what comes next
in the handover note (`HANDOVER.md`). To carry on another day: open the same folder in the Code tab, new session,
"Read HANDOVER.md and carry on."

Claude renders the pictures itself and tells you before it does. If you would rather use the render queue, say so.

**Comments straight onto the picture** (optional, Claude points it out after the preview): in the Finder, in your film folder, double-click
"Start film.command", leave the window open, comment in the browser, then write "I have commented" to Claude.
Guide: [docs/REVIEW.md](docs/REVIEW.md).

## 5. Start a longer film as a project
For several scenes or more than 30 seconds, the full process applies ([docs/NEW_PROJECT.md](docs/NEW_PROJECT.md)). A long chat gets
expensive, because Claude reads the whole history again and again. In a **project with a coordinator** you talk to one chat, the coordinator,
which starts a separate thread for every step and keeps the overview.

Projects are a beta of Claude and not yet enabled in every account. Menus may be named differently; the
[official guide](https://code.claude.com/docs/en/claude-projects) is authoritative. This way has not been tried with a newcomer yet.

Blender only runs on your Mac, so the threads have to work **on your computer**, not in the cloud. You do not need a GitHub account for that.

First [add the plugin](#2-add-the-plugin-once) and make a new empty folder `my_long_film` in your user folder under `repos`. Then:

1. In the Claude app under **Settings**, at Claude Code, set **Remote Control** to **Only start new sessions** and add `my_long_film` to the
   list **Folders**. Also there: set **Keep computer awake for Claude Code** to **While Remote Control is on**.
2. In the tab **Code** choose **Projects** on the left (otherwise under **More**), then **New project**. Enter a name, leave
   **Project coordinator** on, select no repository.
3. In the project, under the gear **Project settings → General → Project instructions**, paste this:
   ```text
   We are making an animated film. The film folder is ~/repos/my_long_film on my Mac.
   Every thread works on my Mac in this folder, not in the cloud, and first reads HANDOVER.md and AGENTS.md.
   Only one thread at a time. At the end it overwrites HANDOVER.md.
   A thread says how long a render takes. The coordinator checks running threads whenever I write and when one takes longer than that.
   I cannot program and I do not know Blender: explain technical terms, run commands yourself.
   Approvals only from me.
   ```
4. Send this start prompt to the project chat (complete the last line):
   ```text
   I want to make a longer animated film. Start a thread on my Mac in the folder ~/repos/my_long_film.
   In that thread, use the skill co-director:new-film: it creates the film in this folder, as a longer film (not the short path),
   and starts with the briefing, one question at a time.
   After every step show me what I should look at or approve, and wait for my OK before the next one begins.

   My idea: <tell in a few sentences what you want to see>
   ```

Do not type `/co-director:new-film` into the project chat: the coordinator runs in the cloud, where there is no Blender. The thread on your
Mac does the work. If it says it does not know the skill, add the plugin in the Terminal as in [step 2](#2-add-the-plugin-once) and ask the
coordinator to start a new thread.

If Claude asks whether it may work in the folder, choose **Allow once** or allow the folder permanently. Threads on your Mac usually run
commands **without asking** (auto mode). The app has to stay open and the Mac awake.

**Without a project (simpler):** start as in [step 3](#3-start-a-short-film), say that you want a longer film when Claude asks for the length,
and then start a **new session** in the same folder per step or scene: "Read HANDOVER.md and carry on."

## Without the plugin
The same, with a few commands in the **Terminal** (Cmd+Space, type "Terminal", Enter): copy the line, paste it, press Enter.

### A short film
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
3. Open `my_first_film` in the Code tab as in [step 3](#3-start-a-short-film) and send this instead (complete the last line):
   ```text
   I want to make a short animated film. I cannot program and I do not know Blender.
   Read HANDOVER.md and AGENTS.md and start with the briefing.
   Lead me step by step: one question at a time, explain technical terms, run commands yourself.
   When I should look at or approve something, open the picture or video for me and tell me what I can answer.

   My idea: <tell in a few sentences what you want to see>
   ```

### A longer film as a project
Create the film **without** `--short`:
```bash
cd ~/repos/co-director && git pull && ./film new-project ~/repos/my_long_film
```
Then set up the project as in [step 5](#5-start-a-longer-film-as-a-project) and send this start prompt instead:
```text
I want to make a longer animated film. Start a thread on my Mac in the folder ~/repos/my_long_film.
It should read HANDOVER.md and AGENTS.md and start with the briefing: one question at a time.
After every step show me what I should look at or approve, and wait for my OK before the next one begins.

My idea: <tell in a few sentences what you want to see>
```

## With ChatGPT (Codex)
You need the **ChatGPT desktop app** (Mac or Windows) and an account with Codex; for a film Plus or more.
1. Install the programs: [docs/INSTALLATION.md](docs/INSTALLATION.md) (Windows has its own section). At least **Git** first; Codex can help with the rest.
2. Make a new empty folder, for example `my_first_film`, open it in the app under **Codex** as a project and say that you trust it.
   Permission: **Ask for approval**, or **Approve for me** for fewer questions. Not "Full access".
3. Send this (complete the last line). It fetches co-director, so no plugin is needed:
   ```text
   I want to make a short animated film. I cannot program and I do not know Blender.
   Get https://github.com/Phil5888/co-director with git into the folder "repos/co-director" in my user folder (if it is there already: git pull).
   Then read skills/new-film/SKILL.md and docs/ASSISTANTS.md in it and follow the skill. The film goes into the folder that is open here.
   Lead me step by step: one question at a time, explain technical terms, run commands yourself.

   My idea: <tell in a few sentences what you want to see>
   ```

Or install the plugin in the terminal, `codex plugin marketplace add Phil5888/co-director` and `codex plugin add co-director@co-director`, and choose
the skill **new-film** in a new chat. What is different from Claude: [docs/ASSISTANTS.md](docs/ASSISTANTS.md). Both may work on the same film in turns.

## When something is stuck
- Write to Claude: "I don't understand that, explain it more simply" or "Stop".
- `./film doctor` in the film folder says whether something is missing: `cd ~/repos/my_first_film && ./film doctor`
- Just copy error messages into the chat.
- Something was difficult or could be better? Tell the assistant "note that for co-director". It collects such points in `docs/IMPROVEMENTS.md` of your
  film (`./film improve`); nothing is sent by itself. You are welcome to pass them on as an [issue](https://github.com/Phil5888/co-director/issues).

## What is in this folder
| Folder | Content |
|---|---|
| `docs/` | the process: phases and sign-offs, critique, revision, render loop ([docs/README.md](docs/README.md)) |
| `tools/` | `film` (all commands) and the tools behind it |
| `template/` | the skeleton of a new film |
| `styles/` | style packs: `voxel` (blocks), `papercut`, `felt`, `anime1`, `anime2`, `watercolor` ([styles/README.md](styles/README.md)) |
| `film-agents/`, `film-skills/` | agents and skills (`film-*`) that every film gets |
| `media/` | the clip and pictures of this page (not copied into films) |
| `.claude-plugin/`, `skills/` | the plugin for Claude and Codex: one skill that starts a new film (`/co-director:new-film`) |

Every new film gets a copy of this folder (without the plugin's files and `media/`) as `co-director/` and a command `./film`. A plugin update therefore
changes films you create afterwards, not films you already have. Things that belong to one film (story, shot list,
critique, logs, own tools) never belong here. Change the process here, not in a film's copy.

## License
MIT, see [LICENSE](LICENSE).
