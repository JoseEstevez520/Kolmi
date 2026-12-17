A video is one ES module, `export default { title, beats, checks? }`, in the format of the js-study-videos series. It imports the helpers of `lib.mjs`
(`box, txt, line, cells, out, vars, table, tree, win, items`) and describes the video as a list of beats.

- `title`: the title shown at the top left of the first screen.
- `beats`: an array. Each beat is one sentence of narration and one state of the picture:
  - `say`: what the narrator says (the subtitle is the same text).
  - `code`: an array of strings, one per line, that STARTS A NEW CODE SCREEN (the code is shown on the left, it is inherited by the following beats until another beat gives `code`).
  - `title`: a new on-screen title (inherited until changed; usually given together with `code`).
  - `hl`: array of the 0-based code lines lit in this beat.
  - `v`: the array of visual primitives shown on the right in this beat. Each primitive is `{k, x, y, w, h, t, c}` (a box) or `{k, l:[x1,y1,x2,y2], c}` (a line), built with the helpers. `k` is a stable key: between beats the same key glides to its new position and changes class; a new key fades in; one that is gone fades out. Give `v` in full every beat (everything that must stay on screen).
  - `pause`: seconds of silence after the beat (default 0.55).
- Coordinates are in the 1920x1080 frame of the stage layer: the right column is x 1085..1865, y 150..930; the code is on the left (x 60..1060). Classes: `solid` (blue), `hi` (light blue), `ok`, `bad`, `off`, `strike`, `ghost`, `muted`, `mono`, `center`, `small`, `big`.
- `checks` (optional): `[[javascript, expectedValue], ...]` run for real to verify what the video says.
- Text must fit its box: a box 90 px wide holds 3 characters of monospace, a 780 px wide box about 38.
