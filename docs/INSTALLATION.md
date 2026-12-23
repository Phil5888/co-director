# Installation (once, about 20 minutes)

`MY_FILM` in the commands stands for the name of your film folder.

Goal: your computer can render Blender films and Claude can work in the folder. You can check it at any time with:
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
| **Claude** | the one who builds for you | Claude app from claude.ai/download, tab **Code** (paid account). If you like the terminal, you can install `claude` instead (claude.com/code) |

The **Terminal** is the app "Terminal" (Spotlight: Cmd+Space, type "Terminal"). `cd FOLDER` changes into a folder, `./film …` starts the tools.

## If Blender does not open
| **Python 3** | small check and helper programs | usually there already (`python3 --version`); otherwise python.org |
| **Pillow** | reads and arranges images (contact sheets, storyboard) | `brew install pillow`; with Apple's own Python: `sudo python3 -m pip install pillow` (`./film doctor` checks it) |

## The queue (only sometimes)
Normally not needed: `./film stills S01` or `./film preview S01` starts Blender directly. The queue exists only for jobs with `--queue`:
double-click "Start film.command" in the Finder and leave the window open.

## Windows or Linux
Not tested. Paths in `film.conf` (`BLENDER`, `PROJECT_DIR`) need adjusting; commands like `./film` run on Windows only inside WSL.
