# How a screen is written

A screen is `{"blocks": [...]}`. The student sees one block at a time, each taking the whole
screen, and scrolls to the next. A block is `{"title": "...", "children": [...]}`: the title
names it in the progress bar (it is not shown as a heading), the children are drawn in order.

A block with an exercise in it closes what follows: the next block shows once it is solved. Put
each exercise in a block of its own; the app counts the attempts and the progress.

## What a block can hold

Text, written with two marks: `code` and **a word** that stands out (**word|blue** gives it a
colour: blue, amber, green, red, violet, cyan, pink). Nothing else is drawn: a formula is
written as plain text, x² + 3·x or √(x² + 1), never LaTeX.

- `{"type": "heading", "text": "...", "level": 2}`
- `{"type": "text", "text": "..."}`
- `{"type": "list", "items": ["...", "..."]}`
- `{"type": "terminal", "lines": [{"text": "mvn test", "kind": "cmd"}, {"text": "BUILD SUCCESS", "kind": "ok"}]}` (kind: cmd, out, ok, err)

A richer piece of theory or a visual, as a page in OpenUI Lang (the catalogue below): code with
its explanation, a table, a comparison, steps, a chart, a diagram. The source starts with
`root = Page([...])`.

- `{"type": "openui", "source": "root = Page([...])\n..."}`

Exercises. Every `why` says why that answer is the right or wrong one, in a sentence.

- Quiz, one right answer among a few:
  `{"type": "quiz", "question": "...", "options": [{"text": "...", "ok": true, "why": "..."}, {"text": "...", "ok": false, "why": "..."}]}`
- Sort each item into one of a few groups:
  `{"type": "sort", "choices": [{"id": "a", "label": "..."}], "items": [{"text": "...", "answer": "a", "why": "..."}]}`
- Relate each term to its description:
  `{"type": "relate", "pairs": [{"id": "x", "term": "...", "desc": "...", "why": "..."}]}`
- Put steps in order (given here in the right order; the app shuffles them):
  `{"type": "order", "steps": [{"text": "...", "why": "why it goes here"}], "explanation": "..."}`
- Predict what happens, one or more rounds, each with optional code and the output shown once solved:
  `{"type": "predict", "rounds": [{"ask": "...", "code": "...", "lang": "java", "output": [{"text": "...", "kind": "out"}], "options": [{"text": "...", "ok": true, "why": "..."}]}]}`
- Fill the gaps of a piece of code, `[[id]]` marking each gap, with the accepted answers:
  `{"type": "gaps", "ask": "...", "lang": "java", "code": "int total = [[a]];", "gaps": {"a": {"accept": ["0"], "why": "..."}}}`
  A gap is a short piece the student types (a word, a value, an annotation), and "accept" lists
  every way of writing it that is right.
- Build a line from pieces, one or more rounds (`extra` are pieces that don't belong):
  `{"type": "blocks", "rounds": [{"ask": "...", "answer": ["piece", "piece"], "extra": ["trap"], "why": "..."}]}`

## The OpenUI catalogue

What an `openui` source may use. It is a page of its own, drawn inside the block: keep each one
to one idea, as short as the idea allows. A Diagram or an Artifact is written as a brief; a
drawing model makes it afterwards.

