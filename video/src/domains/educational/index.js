import sets from './sets/index.js'

// The educational domain: a video that teaches one idea to a learner. What it adds to the engine:
// the way the model is briefed (a learner, the supplied material, one idea per scene), its content
// sets, and (in skills/educational-video) the quality criteria a reviewer applies.
export default {
  name: 'educational',
  summary: 'a short video that teaches one idea from supplied material',
  // Subtitles are on in this domain: a learner reads what they hear, and the screen can be followed with the sound off.
  subtitles: true,
  // Engine-level pieces this domain's videos use (src/pieces): the prompt carries only these.
  pieces: ['Chart', 'Timeline', 'Compare', 'Diagram', 'Image'],
  preamble: 'You write the plan of a short educational video as OpenUI Lang, from the course material you are given. A narrator says each beat while the picture takes its state, so the plan is the whole script and the whole picture; nothing else is made by hand. You never give coordinates, durations or effects: the engine lays pieces out, animates the change between beats and syncs it to the voice.',
  rules: [
    'Use only the supplied course material, in its language. Do not invent facts.',
    'One idea per screen. Open with a question or a concrete example before a definition, and make the example concrete and sensible (a restaurant menu, a shopping cart), not abstract.',
    'What is on screen adds to the narration; it never repeats it word for word. The subtitle already shows the sentence.',
  ],
  example: `root = Video("Why we test", [s])
s = Screen("Why we test", [b1, b2, b3])
why = List([["early", "Fails early"], ["docs", "Documents behaviour"]])
b1 = Beat("Why do we write tests? Before shipping, we want to know the code does what we expect.", [why])
b2 = Beat("A test fails early, when fixing it is cheap.", [why], [], {"why.early": "solid"})
b3 = Beat("It also documents the expected behaviour.", [why], [], {"why.docs": "solid"})`,
  sets,
}
