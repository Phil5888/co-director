# Shot list

Authoritative for time and camera are the `SHOTS` in the scene module (`scripts/scenes/final/sNN.py`); `renders/shots.csv` is generated
from them. This file adds the text for the director. CSV columns: `id,scene,start_s,dur_s`. Durations are a multiple of 0.5 s (12 frames at 24 fps).
The column names ID, Action and Sound are read by `./film storyboard` and `./film blind`; keep them.

## Questions per shot (answered by grilling before anything is built)
1. Which character does the camera see from the front, the side, the back? Is the face readable (angle ≤ 50°)?
2. Where does each character look, and where does the gaze come from (before the head turn)?
3. Which prop moves or falls, and **is it in front of the character** (not hidden by the head from the camera)?
4. How large is the largest character in frame (rule of thumb: at most 45 % of the frame height if several are in it)?
5. Does the room leave enough space for the camera (distance to the wall ≥ 1.8 m in small rooms)?
6. Light: is the light of the place enough, or does the scene need its own?
7. Sound: carrying sound, silence, music?

**Action** (one short sentence, at most about 45 characters) and **Sound** appear under each picture in the storyboard. For a large movement set
`"stills": 2` in the `SHOTS` entry (start and end).

## Table
| ID | Duration s | Action | Framing | Lens | Movement | Characters (gaze, face visible?) | Prop (position) | Light | Sound | Carries | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S01-01 | 3.0 | A puts the pot down | close | 35 | fixed | A: gaze east, yes | pot in front of A | kitchen 60 W | dripping | | … |
