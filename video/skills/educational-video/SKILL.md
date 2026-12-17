---
name: educational-video
description: Plan a short narrated video that teaches one idea from supplied material (a course page, notes, an exercise sheet), including programming and maths videos. Use when asked for an educational or explainer video, a lesson video, or a video from learning material. Builds on the video-engine skill and adds the brief, the content sets and the quality criteria for teaching videos.
---

This is the `educational` domain of the video package. Use it with
[../video-engine/SKILL.md](../video-engine/SKILL.md), which has the plan format, the validator loop,
theming and how to extend. Subjects: `educational` (base parts), `educational/programming`
(`Array`, `Transform`), `educational/maths` (`Equation`, `Plot`); `programming` and `maths` also work.

## Make the video

1. Read the supplied material and decide the **one idea** the video teaches. Write that as one
   sentence before anything else; if you need two, make two videos.
2. Draft the narration first, as a person would say it: open with a question or a concrete example,
   then the definition, then one pause on the key idea. 3 to 6 scenes, 10 to 30 seconds each.
3. Choose, for each scene, what is shown while it is said and only that: it adds to the narration, it
   never repeats it word for word. A scene with a single heading is fine; so is no code or array.
4. Write the plan and run the engine's validate loop with the subject of the material.
5. Before you finish, read [references/quality.md](references/quality.md) and apply it to the frames.

## Pitfalls

- Bullets that restate the narration are the commonest failure: the viewer reads instead of listening.
  Put the example, the diagram or the key term on screen, not the sentence.
- Do not add facts the material does not contain, and keep its language.
- Nothing is listened to by the validator: say plainly in your report that nobody has listened to the
  take if that is the case.

## Read

- [references/quality.md](references/quality.md): script, image, sound, review, subtitles, Mayer's
  principles, and who enforces each criterion today.
