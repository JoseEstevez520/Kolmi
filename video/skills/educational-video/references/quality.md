# Quality criteria for an educational video

What "good" means here comes from a reference series of narrated JavaScript study videos (1:00 to
1:30 each, code on the left, a step-by-step picture on the right, a Spanish voice with subtitles),
read from its sources and its rendered videos, then checked against Mayer's multimedia principles and
HyperFrames' own guidance (see Sources). Each line says who enforces it today.

- `validator` — `src/validate.js` (the plan fails with a message the model can fix).
- `layout` — the browser measure (`stage.js` `measureOverflow`) and the engine's layout run inside the validator.
- `audio gate` — the worker (`backend/app/video/audio.py`): level, peak, silences, lengths.
- `rubric` — a person's or an agent's judgement on the frames; nothing checks it.

Nothing here is checked by listening. Say so in your report when nobody has listened.

## What the reference does (the source of these criteria)

1. **The video is a list of beats.** One sentence, one state of the picture. 22 beats in 77 s: a
   change every 3 to 4 seconds. `validator`: at most 160 characters a beat, about 15 characters of speech per second.
2. **A fixed layout that fills the frame.** Title top-left, code on the left with the current line lit,
   the picture on the right, the subtitle at the bottom. Large type (title 52, code 32, subtitle 44 px at
   1920x1080). White, one blue accent. No shadows, gradients or ornaments. The model never places anything:
   `layout` + the stage do. Theme tokens (`src/theme.css`) carry the look.
3. **The same thing moves; the new thing enters; the old thing leaves.** Between beats a piece with the
   same name glides to its new place and changes colour (500 ms, ease in-out); a new piece fades in rising
   18 px; a piece that is gone fades out. Nothing appears from nowhere, nothing flies off to a corner.
   Done by the stage from the plan's statement names; `validator` rejects a piece written inline (no name, no identity).
4. **The lit code line and the picture are the same idea.** `hl` lights the line, `mark` lights the element
   it talks about, in the window and in the tree at once. `validator`: a mark that lands on nothing fails.
5. **One concrete, sensible example for the whole video** (a restaurant menu: soup, octopus, flan), never
   an abstract `foo`/`bar`. `rubric`.
6. **Pieces that name what they are**: cells for an array or a string, variables, a table, a tree, a browser
   window, a list, console output. Few props each. A result that closes a screen is shown (a console line), not only said.
7. **The sentence is the subtitle** and is what is spoken: what is on screen adds (the example, the structure,
   the result) and never repeats it word for word. Subtitles are on in this domain; the sound can be off.
8. **Terms are pronounced, not spelled**: an API name goes through the language's pronunciation list
   (`backend/app/video/pronunciation.py`) while the subtitle keeps the real term. `rubric` (transcribe each take
   and grow the list).
9. **Sound**: the voice at -16 LUFS / peak below -1.5 dBFS, three light synthesised effects about 20 dB under the voice
   (a tick for a new piece or line, a swell at a code change, two soft notes when a result closes a screen), pushed
   down while the voice speaks, never covering it. `audio gate` measures the level, peak, silences over 1 s and the audio/video lengths.
10. **The code is real and says what the video says.** The reference runs every snippet and compares it with the
    narration. Not built here yet: when the topic has code, run it and check the numbers you state. `rubric` for now.

## Script

One idea per video; open with the situation, show a concrete example before the rule; then the rule in one
sentence; close with the common mistake (the reference ends on "it looks like an array but it is not"). 3 to 6 screens, a screen
is one topic with its own code. No announcer tone, no unexplained jargon. `rubric`.

## Review

Look at the contact sheet of every beat (`scripts` and the worker produce one): no overflow, one change per beat, nothing
shown before its sentence, the lit line matches the lit element. `layout` catches overflow; the rest is `rubric`.
Audio and video the same length, no silence over 1 s, the file decodes: `audio gate`. A person listens to it.

## Theme vs content

Colours, type scale and radius are the theme (`src/theme.css`, `src/theme.dark.css`): restyle there, never per piece.
What is shown, in what order, and what is said is content.

## Sources and what we took

- **Mayer, R. E.** (2014). *The Cambridge Handbook of Multimedia Learning*, 2nd ed., Cambridge
  University Press — the chapter "Principles for Reducing Extraneous Processing in Multimedia
  Learning: Coherence, Signaling, Redundancy, Spatial Contiguity, and Temporal Contiguity
  Principles" (also Mayer, *Multimedia Learning*, Cambridge UP, 2001). We took: **coherence**
  (one idea, cut extraneous words and pictures — the clean image rules), **signaling** (the
  question and the key idea are cued), **spatial and temporal contiguity** (a change enters with
  the sentence that explains it, the example sits with the definition), **segmenting** (one idea
  per scene), and **redundancy** (narration and a caption never repeat the same words; subtitles
  repeat the sentence, which is why a screen never repeats it a third time). The "pause on the key idea" and "concrete example first" are
  segmenting and signaling applied to a spoken lesson.
- **HyperFrames' official skills** (`hyperframes@0.10.46`, `dist/skills/hyperframes/references/`):
  `story.md` (one idea; the hook; copy and voice; "show, don't list"; no announcer tone),
  `look.md` (clean background, one ink and one accent, single radius, no shadows or gradients),
  `sound.md` (voice never covered; −16 to −14 LUFS; soft effects over visible actions; music well
  under the voice), `review.md` (a contact sheet; "the sound was measured, not heard"), and
  `captions.md` (subtitles optional, no box, broken by meaning). We reused the criteria and the
  enforcement split, and adapted them to this package's OpenUI Lang plans; HyperFrames' HTML
  contract (clips, `data-start`, compositions) does not apply here and was not copied.
- **chalkreel** ([iwyusdaz/chalkreel](https://github.com/iwyusdaz/chalkreel), MIT) — a skill that
  turns a learning objective into a Remotion explainer with written Mayer-principle QC. We took,
  with attribution: the segment budgets (10–30 s per idea, ~145 words per 60 s), "on-screen text
  never duplicates the narration verbatim", negative fixtures that prove a check fails when it
  should, labelling anything synthetic or unlistened, and the pass/fail-with-evidence rubric. How
  this package differs: the plan is a typed OpenUI Lang program checked by a real parser with
  limits (code-checkable gates whose errors a model can fix), per-subject sets extend the
  catalogue without touching the core, HyperFrames renders instead of Remotion, the voice is
  selectable (local CC0 Piper / Google / Monid, outside this package) instead of macOS `say`, and
  the video is one of the app's queued actions with storage, with measured loudness and layout
  gates. None of this is novel — an earlier in-app draft (`backend/app/agents/video.py`) already
  wrote a video plan as loose JSON.
