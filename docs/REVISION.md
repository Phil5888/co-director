# Revising an existing film

For a film that is (partly) rendered and has received critique or counter-proposals, from people or from critic agents.
The way back and levels L0–L7: `CHANGES.md`. Who decides what: `STEP_SIZES.md`.
A film's concrete plan is in its roadmap (revision phase), its findings in `docs/feedback/`.

**When:** before sound and edit; sound is fitted to the picture, so every picture change afterwards costs twice.

**No fixed budget, but rounds:** a revision is one **round** from R1 to the screening in R7. Cost is information, not a limit: R5 shows it,
the director approves the revision list. What is not decided or built in a round goes under "Not in this round" and feeds the next one.
Any number of rounds; the director sets **picture lock** explicitly. Context or tokens running low: stop rules in `STEP_SIZES.md`.

## Steps
| Step | Content | Level |
|---|---|---|
| **R1 Record** | inbox `human_input/` → checked transcript → follow-up questions → `docs/feedback/` (section "Inbox and recording"). Translate times into shots (`./film where MM:SS`) | A, transcript and questions B |
| **R2 Agents** | blind critic (on the shot list and on a contact sheet of the film), rule checker; **cross-check** of whole counter-proposals (below). Results in `docs/story/CRITIQUE.md` | A |
| **R3 Triage** | all findings and deviations in `docs/feedback/FINDINGS.md` (two tables below), merge duplicates, propose level and severity; take counter-proposals apart, check the threshold for the whole-version option | A, then B |
| **R4 Decide per level** | one grilling session per level, **from the top**: first the whole-version option if any (L0), then L0 story → L1/L2 scenes and shots → L3/L5 layout and animation → L4/L6 assets, light. Per finding and deviation: change (CR) · keep on purpose · discard · not in this round | C |
| **R5 Impact and cost** | impact analysis per CR, from that the **revision list**: per shot `change` · `new` · `check` · `untouched`; total as cost (shots, affected blocks, rough render runs). The director approves the list as a whole | A, then B → C |
| **R6 Build per block** | like P6 in `NEW_PROJECT.md`, only affected shots; final render of just these (`./film final SCENE --shots ID --overwrite`), then `./film assemble` | A, presentation per block B |
| **R7 Wrap-up** | new cut as `Film_v2.mp4` (the old version stays), screening (screening 3), tick off findings, lessons; picture lock or next round | B, C |

## Inbox and recording
- **Inbox** `human_input/` (git-ignored): originals, photos, sketches, voice notes, names. Stays local.
- **Automatically read material** (handwriting, speech, photos) counts only after the director has checked the transcript against the original.
  The automatic transcript contains **only what is in the original**: no structure, diagrams, names or interpretations added; unreadable
  parts as `(?)`. Better than proof-reading: the director reads the original aloud with the person, the assistant only structures it and compares
  with the original afterwards.
- **Recorded** word for word, without interpretation, in `docs/feedback/YYYY-MM-DD_<initials>.md` (initials instead of a name; the mapping
  is only in `human_input/`). Header: initials, date, what was seen (file, with/without sound, screening), kind (critique · counter-proposal · both).
- **Unclear: ask instead of guessing.** Unclear parts stay marked `(?)`; the assistant does not fill gaps from its own film.
  All `(?)` are collected in a **question list** at the end of the file; the director settles them once with the person, **before** triage.
  Answers go below as a dated **addendum**, word for word; the original text stays. What stays unclear gets at most severity "low".

## Getting feedback from people
- **Regular test viewer:** one fixed person (or a few) who sees intermediate results but does not develop the film.
  After the first screening they are no longer unbiased; the **fresh-eyes check** is done by the blind critic (`CRITIQUE.md`).
- **Three screenings per film**, no involvement in between:
  1. **Story sign-off** (story as text, or contact sheet of the shot list); counter-proposals are cheapest here.
  2. **Layout animatic** (silent).
  3. **Finished cut before sound** (candidate for picture lock); triggers a revision round.
- **Order of every screening:** (a) let them retell it ("What happens?"; from screening 2 "What did you notice as different or new?"),
  (b) their questions, (c) what they like and what bothers them, (d) counter-proposals only last. Do not explain, do not defend;
  the viewer's questions are findings themselves. Write everything down word for word into `human_input/`.
- **Evidence:** "real" means a person **and** the blind critic name the same thing, even if their solutions differ.
  Severity **high** only with evidence from a retelling or from the blind critic. One person's taste is not an obligation.

## Counter-proposals
A counter-proposal is a solution, often for unspoken problems. It is never adopted as a whole but treated like this:
1. **Record** as above, kind "counter-proposal".
2. **Take apart** (R3): compare with the current film → deviations `DV01` … (table below). For each deviation **the assistant proposes** which
   viewer problem it solves; the proposal goes on the question list ("What bothered you that made you change X?"). Only the answer makes it a
   finding (source `Counter-proposal DVnn`). No problem recognisable → `Solves = —` (idea list, only an option in R4).
3. **Whole-version option:** if the counter-proposal affects about **half of the shots or more**, R4 additionally offers it as a whole
   on L0: "revision" versus "new version". If the new version is chosen, go back to `NEW_PROJECT.md` from the affected phase.
4. **Cross-check** (R2): if the counter-proposal is a complete story or a whole-version option, it gets its own run of the blind critic
   **on the same level** as the film: both as a short scene list (L1), the counter-proposal converted into scene format first and proof-read
   by the director. R4 then sees: gaps of the film, gaps of the counter-proposal, which ones it closes.
   Small counter-proposals (one scene, one gesture) get no run of their own.

## `docs/feedback/FINDINGS.md`
One file, two tables. The idea list is the filter "Solves = —" of the deviations.

**Findings**
| Column | Content |
|---|---|
| F-No | `F01` … |
| Source | person (file) · critic run · rule checker · `Counter-proposal DVnn`; number of mentions |
| Shots | where it shows |
| Finding | as a viewer problem ("You don't understand why …"), not as a solution |
| Root level | L0–L7, by the test in `CHANGES.md` |
| Severity | high (plot incomprehensible, only with evidence) · medium (irritating) · low (taste, unresolved) |
| Proposal | cheapest solution in the picture, if known; also DV-No |
| Decision | change (CR no.) · keep (reason) · discard · not in this round |

**Deviations** (one section per counter-proposal, at the end the total "Affected" against the total number of shots)
| Column | Content |
|---|---|
| DV-No | `DV01` … (numbered across all counter-proposals) |
| Source | file in `docs/feedback/` |
| Deviation | what differs from the film, briefly, without judging |
| Level | L0–L7, by the test |
| Solves | F-No (confirmed by asking) or `—` |
| Affected | rough: number of shots to change / new |
| Decision | as for findings |
