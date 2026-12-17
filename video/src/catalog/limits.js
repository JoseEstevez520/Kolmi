// What fits on a 1920x1080 frame and in a video, in one place. The schemas describe them to the
// model, the validator enforces them and the layout (engine/layout.js) is built for them.
export const LIMITS = {
  screens: [1, 6],
  beats: [1, 12], // per screen
  totalBeats: 40,
  say: 160, // characters: one or two sentences, and two subtitle lines
  charsPerSecond: 15, // narration speed used to size a video before there is audio
  pause: 0.55, // seconds of silence after each beat's voice
  maxSeconds: 150,
  title: 48,
  title_video: 80,
  codeLines: 10,
  codeColumns: 50,
  cells: 8,
  cell: 12,
  vars: 6,
  varName: 12,
  varValue: 28,
  tableRows: 6,
  tableKey: 12,
  tableValue: 28,
  treeNodes: 9,
  treeLeaves: 4,
  treeLabel: 11,
  browserItems: 5,
  browserTitle: 24,
  itemText: 34,
  consoleLines: 4,
  consoleLine: 38,
  note: 40,
  label: 30,
  idLength: 12,
}

export const STATES = ['hi', 'solid', 'ok', 'bad', 'off', 'strike', 'hide']
