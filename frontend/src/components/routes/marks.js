// The two marks a lesson's text can carry: `code`, and **a word** that takes the colour of its
// concept (**word|blue**). Kept apart from the component so it can be tested.
export function parseMarks(text) {
  return String(text ?? '')
    .split(/(`[^`]+`|\*\*[^*]+\*\*)/)
    .filter(Boolean)
    .map((p) => {
      if (p.startsWith('`')) return { kind: 'code', value: p.slice(1, -1) }
      if (!p.startsWith('**')) return { kind: 'text', value: p }
      const [value, color] = p.slice(2, -2).split('|')
      return { kind: 'word', value, color }
    })
}

// The same text with the marks taken off, as plain words.
export const plainText = (text) =>
  parseMarks(text)
    .map((p) => p.value)
    .join('')
