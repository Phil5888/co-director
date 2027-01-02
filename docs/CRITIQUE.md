# Story and image critique

A fresh agent plays the test viewer (agent `film-story-critic`). It sees **only what the film shows**: no story file, no decisions,
no character sheets. Whoever knows the backstory fills the gaps in their head and does not find them.
Its counterpart is the **rule checker**, which knows everything and looks for contradictions. One finds what is missing, the other what clashes.

| Run | When | Input |
|---|---|---|
| Critique 1 | P1, after the scene list | `./film blind docs/story/SCENES.md` |
| Critique 2 | P3, after the shot list; again after every change to the shot list | `./film blind` |
| Critique 3 | P4, after the layout animatic; in a revision on the finished film | contact sheet (one picture per shot, IDs only) plus sound per shot |
| Image critique | P6, with every block presentation | contact sheet of the block; the agent describes what it sees |

## Procedure (level A, the result is presented)
1. Make the input: `cd ~/repos/<FILM> && ./film blind [LIST]` → `renders/blind_input.txt`. Names the film never says out loud are listed
   in `docs/story/BLIND_GLOSSARY.md` ("name = what it looks like").
2. Leak check: read the file; no abbreviations, names or intentions ("so that it is clear that …") may remain. Otherwise extend the glossary.
3. Start the critic as its own agent; it gets only this text.
4. The main session compares the result with the story: what is intended but does not come across is a gap. Adjust severities
   (the critic does not know the intention).
5. Add the result as a new section at the top of the film's `docs/story/CRITIQUE.md`; the decision per gap is level C.

## Severity and verdict (image and continuity critique)
Levels: critical (−25), high (−15), medium (−8), low (−3); what they mean is defined in each agent file.
Per scene: points = 100 − deductions. **Block** from one critical finding, **Hold** from one high finding or below 70 points, otherwise **Pass**.

| Verdict | What the assistant does |
|---|---|
| Block | stop (stop rule 4); after the allowed fix round do not present it as finished |
| Hold | fix critical and high in the one fix round, present the rest with a proposal |
| Pass | present; fix medium and low only if it needs no render round of its own |

The verdict is a hint, sign-off stays with the director. Compare points only between sheets with the same shots.
Story and rule critique keep high/medium/low.

## Before/after comparison
Only for sign-off sheets. A reviewer is influenced by the order, so the assistant asks twice.
1. Copy the old pictures into their own folder **before** rendering the new ones. Both folders need the same file names (`S03-02.png`).
2. `cd ~/repos/<FILM> && ./film compare OLD_DIR NEW_DIR` → `renders/sheets/compare_run1*.png`, `…_run2*.png` (A and B swapped)
   and `compare_key.txt`.
3. Two **fresh** `film-image-critic` agents, one per run, with the word "compare" in the task. Neither gets the key.
4. Per ID only what points to the same version in both runs counts (key). Otherwise: "no clear difference".
