---
name: educational-video
description: Plan a short narrated video that teaches one idea from supplied material (a course page, notes, an exercise sheet), including programming and maths videos. Use when asked for an educational or explainer video, a lesson video, or a video from learning material. Builds on the video-engine skill and adds the brief, the content sets and the quality criteria for teaching videos.
---

This is the `educational` domain of the video package. Use it with
[../video-engine/SKILL.md](../video-engine/SKILL.md), which has the plan format, the validator loop,
theming and how to extend. Subjects: `educational` (base parts), `educational/programming`
(adds `Transform`), `educational/maths` (adds `Equation`, `Plot`); `programming` and `maths` also work.

## Make the video

1. Read the material and decide the **one idea** the video teaches; write it as one sentence first. If you need two, make two videos.
2. Pick **one concrete example** that makes sense (a restaurant menu, a shopping cart) and use it all the way through.
3. Write the plan as screens of beats: a `Screen` per topic with its `Code` on the left, a `Beat` per sentence. Name each piece
   once (`page = Browser(...)`, `tree = Tree(...)`) and show the same names in later beats so they move instead of redraw.
   Say what is told, what is shown and what is lit; give no coordinates, times or effects: the engine does all of that.
4. Validate with the engine's loop (`scripts/validate-plan.mjs --subject educational/programming`) until it prints `valid`.
5. Read [references/quality.md](references/quality.md) and apply it to the contact sheet.

## Pitfalls

- A sentence repeated on screen is the commonest failure: the subtitle already shows it. Put the example,
  the structure or the result on screen, not the sentence.
- Do not add facts the material does not contain, and keep its language.
- Nothing is listened to by the validator: say plainly in your report that nobody has listened to the
  take if that is the case.

## Read

- [references/quality.md](references/quality.md): script, image, sound, review, subtitles, Mayer's
  principles, and who enforces each criterion today.
