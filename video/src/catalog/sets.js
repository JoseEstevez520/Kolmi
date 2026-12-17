import { z } from 'zod'
import { LIMITS as L } from './limits.js'

// A subject's set: pieces added beside the core. A set is data: its descriptions and schemas, with
// the parts' names; the renderers are in render/sets/<name>.js under the same names. To add a
// subject, write both files and list it here. Nothing in core.js changes.
export const SETS = {
  programming: {
    summary: 'code and data structures',
    parts: {
      Array: {
        description: `A row of values, as cells: an array, a list, a tuple. The cell at \`mark\` (0-based) is lit. Up to ${L.arrayItems} cells of ${L.arrayItem} characters.`,
        props: () =>
          z.object({
            items: z.array(z.string().max(L.arrayItem)),
            label: z.string().max(L.label).optional().describe('What it is, such as "numbers"'),
            mark: z.number().int().optional().describe('Index of the cell to light'),
          }),
      },
      Transform: {
        description: `An operation turning one array into another (map, filter, reduce): the input cells, the operation written as code, the output cells. Up to ${L.arrayItems} cells each.`,
        props: () =>
          z.object({
            input: z.array(z.string().max(L.arrayItem)),
            operation: z.string().max(L.label).describe('Such as "x => x * 2"'),
            output: z.array(z.string().max(L.arrayItem)),
          }),
      },
    },
  },
  maths: {
    summary: 'equations and functions',
    parts: {
      Equation: {
        description: `A derivation: one equation per line, each the result of the one before, in plain Unicode (x², √, ÷). Up to ${L.equationLines} lines of ${L.equationColumns} characters. Lines appear one by one.`,
        props: () => z.object({ lines: z.array(z.string().max(L.equationColumns)) }),
      },
      Plot: {
        description:
          'The graph of a function of x. The expression uses x, numbers, + - * / ^, parentheses and sin, cos, tan, sqrt, abs, exp, ln, pi. The app computes the points.',
        props: () =>
          z.object({
            expression: z.string().max(60),
            from: z.number(),
            to: z.number(),
            label: z.string().max(L.label).describe('What it shows, such as "y = x²"'),
          }),
      },
    },
  },
}

export const SET_NAMES = Object.keys(SETS)
