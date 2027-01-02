# Installation (once, about 20 minutes)

`MY_FILM` in the commands stands for the name of your film folder.

Goal: your computer can render Blender films and the assistant can work in the folder. You can check it at any time with:
```bash
cd ~/repos/MY_FILM && ./film doctor
```
It tells you what to do for every missing part. Repeat the command after each installation until "Everything important is there" appears.

## What you need
| Program | What for | Installation |
|---|---|---|
| **Blender** (tested with 5.2 LTS) | draws the pictures of the film | download from blender.org (macOS: Apple Silicon or Intel to match your Mac) and drag the app into **Applications**. If it is somewhere else: adjust `BLENDER=` in `film.conf` |
| **Git** | keeps every intermediate version | in the Terminal `xcode-select --install`; then once `git config --global user.name "Your Name"` and `git config --global user.email "you@example.org"` |
| **Python 3** | small check and helper programs | usually there already (`python3 --version`); otherwise python.org |
| **ffmpeg** | turns pictures into a video and into contact sheets | first Homebrew (brew.sh), then `brew install ffmpeg` |
| **The assistant** | the one who builds for you | **Claude**: Claude app from claude.ai/download, tab **Code** (paid account), or `claude` in the terminal (claude.com/code). **Or ChatGPT**: the ChatGPT desktop app with Codex (Plus or higher recommended), or `codex` in the terminal |

The **Terminal** is the app "Terminal" (Spotlight: Cmd+Space, type "Terminal"). `cd FOLDER` changes into a folder, `./film …` starts the tools.

## If Blender does not open
| **Python 3** | small check and helper programs | usually there already (`python3 --version`); otherwise python.org |
| **Pillow** | reads and arranges images (contact sheets, storyboard) | `brew install pillow`; with Apple's own Python: `sudo python3 -m pip install pillow` (`./film doctor` checks it) |

## The queue (only sometimes)
Normally not needed: `./film stills S01` or `./film preview S01` starts Blender directly. The queue exists only for jobs with `--queue`:
double-click "Start film.command" in the Finder and leave the window open.

## Windows
No WSL needed. The tools are tested on Windows automatically (`.github/workflows/check.yml`), a whole film has not been made on it yet.
In **PowerShell** (Start menu, type "PowerShell"), one line after the other:
```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.13 -e
winget install --id Gyan.FFmpeg -e
winget install --id BlenderFoundation.Blender -e
```
Close PowerShell, open it again (only then it finds the new programs) and add Pillow and your name for Git:
```powershell
py -m pip install pillow
git config --global user.name "Your Name"
git config --global user.email "you@example.org"
```
Restart the Claude or ChatGPT app too. Commands are the same as on the Mac, but Windows PowerShell does not know `&&`: first `cd` into the film
folder, then `./film doctor`. Instead of "Start film.command" double-click **"Start film.cmd"**. The computer must not go to sleep while it renders
(Settings → System → Power). Blender is found by itself; only if it is somewhere unusual, set `BLENDER` in `film.conf` (with `/`, not `\`).

## Linux
Not tested with a whole film. Set `BLENDER` in `film.conf`.
