# Domains

A domain adapts the engine to one kind of video: how the model is briefed, which extra parts it
may use, and what "good" means. The engine knows nothing about any of them.

A domain is `src/domains/<name>/index.js` exporting

```js
export default {
  name: 'educational',          // equals the folder name
  summary: '...',               // one line
  preamble: '...',              // how the model is briefed (replaces the engine's default)
  rules: ['...'],               // extra rules, added after the engine's
  example: '...',               // a complete plan using only base parts
  sets: { programming, maths }, // optional: content sets, one module each (see ../../docs/set-contract.md)
}
```

and is listed in `src/domains/index.js` (or passed to `registerDomain()`). It also ships its own
skill in `skills/<domain>-video/` (workflow + `references/quality.md`: the criteria, with who
enforces each). Subjects are addressed as `<domain>`, `<domain>/<set>`, or a set's bare name when
it is unique; `general` is the engine alone.

## Status

| Domain | State |
|---|---|
| `educational` | Done: Mayer-based criteria, sets `programming` and `maths` |
| `exercise-review` | Stub: [exercise-review/README.md](exercise-review/README.md) |
| `product-showcase` | Stub: [product-showcase/README.md](product-showcase/README.md) |
