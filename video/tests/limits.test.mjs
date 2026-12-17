import test from 'node:test'
import assert from 'node:assert/strict'
import { validatePlan } from '../src/validate.js'

// Every limit message of validate.js. Each case is a minimal plan that triggers exactly one
// message, and names the scene/part where it is reported (`where`). Messages are exact: they are
// written for the model that wrote the plan, so a wording change here is a behaviour change.

const errors = (source, subject = 'general') => validatePlan(source, subject).errors
const has = (list, where, message) => list.some((e) => e.where === where && e.message === message)

const scene = (narration, parts) => `root = Lesson("T", [s])\ns = Scene(${JSON.stringify(narration)}, [${parts}])`

const cases = [
  // Core parts
  { name: 'Heading text too long', source: scene('ok', `Heading(${JSON.stringify('a'.repeat(71))})`), where: 'Scene 1, part 1 (Heading)', message: 'Heading: the text is 71 characters; keep it to 70' },
  { name: 'Bullets too many points', source: scene('ok', `Bullets(["a", "b", "c", "d", "e"])`), where: 'Scene 1, part 1 (Bullets)', message: 'Bullets: 5 points; at most 4' },
  { name: 'Bullet too long', source: scene('ok', `Bullets([${JSON.stringify('a'.repeat(71))}])`), where: 'Scene 1, part 1 (Bullets)', message: 'Bullets: a point is 71 characters; keep it to 70' },
  { name: 'Callout text too long', source: scene('ok', `Callout("note", ${JSON.stringify('a'.repeat(161))})`), where: 'Scene 1, part 1 (Callout)', message: 'Callout: the text is 161 characters; keep it to 160' },
  { name: 'Code too many lines', source: scene('ok', `Code("${Array(9).fill('x').join('\\n')}", "js")`), where: 'Scene 1, part 1 (Code)', message: 'Code: 9 lines; at most 8. Show only the lines the narration talks about' },
  { name: 'Code line too wide', source: scene('ok', `Code(${JSON.stringify('a'.repeat(47))}, "js")`), where: 'Scene 1, part 1 (Code)', message: 'Code: a line is 47 characters; at most 46' },
  { name: 'Table too many columns', source: scene('ok', `Table(["a", "b", "c", "d", "e"], [["a", "b", "c", "d", "e"]])`), where: 'Scene 1, part 1 (Table)', message: 'Table: 5 columns; at most 4' },
  { name: 'Table too many rows', source: scene('ok', `Table(["a"], [["x"], ["x"], ["x"], ["x"], ["x"], ["x"]])`), where: 'Scene 1, part 1 (Table)', message: 'Table: 6 rows; at most 5' },
  { name: 'Table row and header mismatch', source: scene('ok', `Table(["a", "b"], [["x"]])`), where: 'Scene 1, part 1 (Table)', message: 'Table: every row needs as many cells as there are headers' },
  { name: 'Table cell too long', source: scene('ok', `Table(["a"], [[${JSON.stringify('a'.repeat(29))}]])`), where: 'Scene 1, part 1 (Table)', message: 'Table: a cell is 29 characters; keep it to 28' },
  { name: 'Table header too long', source: scene('ok', `Table([${JSON.stringify('a'.repeat(29))}], [["x"]])`), where: 'Scene 1, part 1 (Table)', message: 'Table: a header is 29 characters; keep it to 28' },

  // Lesson and scene structure
  { name: 'Lesson title too long', source: `root = Lesson(${JSON.stringify('a'.repeat(71))}, [s])\ns = Scene("ok", [Heading("A")])`, where: 'Lesson', message: 'The title is 71 characters; keep it to 70' },
  { name: 'Too many scenes', source: `root = Lesson("T", [${Array.from({ length: 9 }, (_, i) => `s${i}`).join(', ')}])\n${Array.from({ length: 9 }, (_, i) => `s${i} = Scene("ok", [Heading("A")])`).join('\n')}`, where: 'Lesson', message: '9 scenes; between 1 and 8' },
  { name: 'Narration empty', source: scene('', `Heading("A")`), where: 'Scene 1', message: 'The narration is empty' },
  { name: 'Narration too long', source: scene('a'.repeat(381), `Heading("A")`), where: 'Scene 1', message: 'The narration is 381 characters; at most 380. Split the idea in two scenes' },
  { name: 'Narration has unreadable symbols', source: scene('see https://x.com now', `Heading("A")`), where: 'Scene 1', message: 'The narration has symbols that cannot be read aloud (markup, code, links); say it in words' },
  { name: 'Too many parts in a scene', source: scene('ok', `Heading("A"), Heading("A"), Heading("A"), Heading("A"), Heading("A")`), where: 'Scene 1', message: '5 parts; between 1 and 4' },
  {
    name: 'Narration too long in total',
    source: `root = Lesson("T", [${Array.from({ length: 5 }, (_, i) => `s${i}`).join(', ')}])\n${Array.from({ length: 5 }, (_, i) => `s${i} = Scene("${'a'.repeat(380)}", [Heading("A")])`).join('\n')}`,
    where: 'Lesson',
    message: 'About 127 seconds of narration; at most 120',
  },

  // Programming set
  { name: 'Array too many cells', subject: 'programming', source: scene('ok', `Array(${JSON.stringify(['1', '2', '3', '4', '5', '6', '7', '8', '9'])})`), where: 'Scene 1, part 1 (Array)', message: 'Array: 9 cells; at most 8' },
  { name: 'Array cell too long', subject: 'programming', source: scene('ok', `Array([${JSON.stringify('a'.repeat(11))}])`), where: 'Scene 1, part 1 (Array)', message: 'Array: a cell is 11 characters; keep it to 10' },
  { name: 'Array label too long', subject: 'programming', source: scene('ok', `Array(["1"], ${JSON.stringify('a'.repeat(41))})`), where: 'Scene 1, part 1 (Array)', message: 'Array: the label is 41 characters; keep it to 40' },
  { name: 'Array mark out of range', subject: 'programming', source: scene('ok', `Array(["1", "2"], "nums", 3)`), where: 'Scene 1, part 1 (Array)', message: 'Array: mark 3 is not a cell index (0 to 1)' },
  { name: 'Transform too many input cells', subject: 'programming', source: scene('ok', `Transform(${JSON.stringify(['1', '2', '3', '4', '5', '6', '7', '8', '9'])}, "op", ["1"])`), where: 'Scene 1, part 1 (Transform)', message: 'Transform: 9 input cells; at most 8' },
  { name: 'Transform input cell too long', subject: 'programming', source: scene('ok', `Transform([${JSON.stringify('a'.repeat(11))}], "op", ["1"])`), where: 'Scene 1, part 1 (Transform)', message: 'Transform: an input cell is 11 characters; keep it to 10' },
  { name: 'Transform too many output cells', subject: 'programming', source: scene('ok', `Transform(["1"], "op", ${JSON.stringify(['1', '2', '3', '4', '5', '6', '7', '8', '9'])})`), where: 'Scene 1, part 1 (Transform)', message: 'Transform: 9 output cells; at most 8' },
  { name: 'Transform output cell too long', subject: 'programming', source: scene('ok', `Transform(["1"], "op", [${JSON.stringify('a'.repeat(11))}])`), where: 'Scene 1, part 1 (Transform)', message: 'Transform: an output cell is 11 characters; keep it to 10' },
  { name: 'Transform operation too long', subject: 'programming', source: scene('ok', `Transform(["1"], ${JSON.stringify('a'.repeat(41))}, ["1"])`), where: 'Scene 1, part 1 (Transform)', message: 'Transform: the operation is 41 characters; keep it to 40' },

  // Maths set
  { name: 'Equation too many lines', subject: 'maths', source: scene('ok', `Equation(["1", "2", "3", "4", "5", "6"])`), where: 'Scene 1, part 1 (Equation)', message: 'Equation: 6 lines; at most 5' },
  { name: 'Equation line too long', subject: 'maths', source: scene('ok', `Equation([${JSON.stringify('a'.repeat(41))}])`), where: 'Scene 1, part 1 (Equation)', message: 'Equation: a line is 41 characters; keep it to 40' },
  { name: 'Plot label too long', subject: 'maths', source: scene('ok', `Plot("x", -1, 1, ${JSON.stringify('a'.repeat(41))})`), where: 'Scene 1, part 1 (Plot)', message: 'Plot: the label is 41 characters; keep it to 40' },
  { name: 'Plot from not less than to', subject: 'maths', source: scene('ok', `Plot("x", 5, 1, "l")`), where: 'Scene 1, part 1 (Plot)', message: 'Plot: from must be less than to' },
  { name: 'Plot expression not allowed', subject: 'maths', source: scene('ok', `Plot("y + 2", -1, 1, "l")`), where: 'Scene 1, part 1 (Plot)', message: 'Plot: "y" is not allowed: use x, numbers, + - * / ^, parentheses, sin, cos, tan, sqrt, abs, exp, ln, pi' },
]

for (const c of cases) {
  test(c.name, () => {
    const list = errors(c.source, c.subject ?? 'general')
    assert.ok(has(list, c.where, c.message), `expected "${c.message}" at "${c.where}", got ${JSON.stringify(list)}`)
  })
}

test('a valid plan reports no errors', () => {
  const source = scene('A test fails early.', `Heading("Why we test")`)
  assert.deepEqual(errors(source), [])
  assert.equal(validatePlan(source).ok, true)
})
