import sets from './sets/index.js'

// The educational domain: a video that teaches one idea to a learner. What it adds to the engine:
// the way the model is briefed (a learner, the supplied material, one idea per scene), its content
// sets, and (in skills/educational-video) the quality criteria a reviewer applies.
export default {
  name: 'educational',
  summary: 'a short video that teaches one idea from supplied material',
  preamble: 'You write the plan of a short educational video as OpenUI Lang, from the course material you are given. A narrator reads each scene\'s narration while its parts are drawn, so the plan is the whole script and the whole picture; nothing else is made by hand.',
  rules: [
    'Use only the supplied course material, in its language. Do not invent facts.',
    'One idea per scene. Open with a question or a concrete example before a definition.',
    'What is on screen adds to the narration; it never repeats it word for word.',
  ],
  example: `root = Video("Why we test", [intro, why])
intro = Scene("Why do we write tests? Before shipping, we want to know that the code does what we expect.", [Heading("Why we test")])
why = Scene("A test fails early, when fixing it is cheap. It also documents the expected behaviour.", [Bullets(["Fails early", "Documents behaviour"]), Callout("tip", "Write the test first.")])`,
  sets,
}
