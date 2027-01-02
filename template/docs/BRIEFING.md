# Briefing: <FILM>

Status: `[open]` (after the director's OK: `[fixed]` with date)

The rough plan, the first step of every film, before P0. One page, in everyday language.

**Before asking about the style,** show the demo picture of each included style (`open co-director/styles/overview.jpg`) and name the
film's current one (`STYLE` in `film.conf`).

**How the assistant fills it in:** the director tells freely what they have in mind. The assistant writes it down and asks only what is still missing, one
question at a time. If the director wants their own style or names a model, and `references/style/` is empty, encourage them to put example
pictures there (open the folder for them) or offer pictures from a web search to choose from (`co-director/docs/NEW_STYLE.md`): a picture
says more than a description. No field stays empty; the assistant's own assumptions are marked "(proposal)". Then the director reads the page and says
"fine" or what is wrong. What is written here is not asked again later. Answers (and, if the film language is not English, also the
questions) are written in the film language.

| Field | Question to the director | Answer |
|---|---|---|
| 1. The film in one sentence | Who does what, and how does it end? | |
| 2. Occasion | What is the film for, and where will it be shown? | |
| 3. Audience and effect | Who watches it, and what should they feel, know or do afterwards? | |
| 4. Length and format | How long at most? (Format is currently always landscape, 16:9.) | |
| 5. Look and mood | Which style? Included: blocks (voxel), paper-cut, needle felt, anime 1, anime 2 (harder, needs more fine-tuning), watercolor; anything else costs more. Models (`references/`), and what exactly do you like about them? What should it **not** be? | |
| 6. Who and where | Which characters, things and places appear? | |
| 7. Sound | Sound effects, music, speech, text on screen? | |
| 8. Must and must not | What has to be in it, what under no circumstances? | |
| 9. Deadline and done | By when, how much of your time, and how do you know the film is finished? | |

## The assistant's assessment
_Filled in by the assistant, not by the director:_ short path or full process (`co-director/docs/NEW_PROJECT.md`), rough number of scenes,
what is expensive or risky (e.g. many characters, water, talking faces), and what could be left out.
