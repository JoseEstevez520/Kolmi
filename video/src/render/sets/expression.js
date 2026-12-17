// A small evaluator for `Plot`: a model writes the expression, so it is parsed here with a fixed
// grammar (numbers, x, + - * / ^, parentheses, a few functions) and never reaches eval().
const FUNCTIONS = { sin: Math.sin, cos: Math.cos, tan: Math.tan, sqrt: Math.sqrt, abs: Math.abs, exp: Math.exp, ln: Math.log }

export function parseExpression(source) {
  const tokens = String(source).match(/\d+\.?\d*|\.\d+|[a-z]+|[-+*/^()]|\S/gi) ?? []
  let pos = 0
  const peek = () => tokens[pos]
  const take = () => tokens[pos++]
  const fail = (message) => {
    throw new Error(message)
  }

  function primary() {
    const t = take()
    if (t === undefined) fail('The expression ends too soon')
    if (/^(\d|\.)/.test(t)) return () => Number(t)
    if (t === 'x') return (x) => x
    if (t === 'pi') return () => Math.PI
    if (t === '(') {
      const inner = sum()
      if (take() !== ')') fail('A parenthesis is not closed')
      return inner
    }
    if (t === '-') {
      const inner = power()
      return (x) => -inner(x)
    }
    if (FUNCTIONS[t]) {
      if (take() !== '(') fail(`${t} needs parentheses: ${t}(x)`)
      const inner = sum()
      if (take() !== ')') fail('A parenthesis is not closed')
      return (x) => FUNCTIONS[t](inner(x))
    }
    return fail(`"${t}" is not allowed: use x, numbers, + - * / ^, parentheses, sin, cos, tan, sqrt, abs, exp, ln, pi`)
  }
  function power() {
    const base = primary()
    if (peek() === '^') {
      take()
      const exponent = power()
      return (x) => base(x) ** exponent(x)
    }
    return base
  }
  function product() {
    let left = power()
    while (peek() === '*' || peek() === '/') {
      const op = take()
      const right = power()
      const l = left
      left = op === '*' ? (x) => l(x) * right(x) : (x) => l(x) / right(x)
    }
    return left
  }
  function sum() {
    let left = product()
    while (peek() === '+' || peek() === '-') {
      const op = take()
      const right = product()
      const l = left
      left = op === '+' ? (x) => l(x) + right(x) : (x) => l(x) - right(x)
    }
    return left
  }
  const result = sum()
  if (pos < tokens.length) fail(`Unexpected "${tokens[pos]}"`)
  return result
}

export function evaluate(source, x) {
  return parseExpression(source)(x)
}
