// What fits on a 1280x720 frame and in a lesson, in one place. The schemas describe them to the
// model, the validator (scripts/validate.mjs) enforces them and the renderers are laid out for them.
export const LIMITS = {
  scenes: [1, 8],
  parts: [1, 4], // per scene
  narration: 380, // characters: about 25 s spoken
  // Narration speed used to size a scene before there is audio (characters per second, Spanish/English).
  charsPerSecond: 15,
  maxSeconds: 120, // the whole lesson
  title: 70,
  bullets: 4,
  bullet: 70,
  codeLines: 8,
  codeColumns: 46,
  tableColumns: 4,
  tableRows: 5,
  cell: 28,
  arrayItems: 8,
  arrayItem: 10,
  equationLines: 5,
  equationColumns: 40,
  label: 40,
}
