# Explore improvement prototypes — shared spec

Goal: Jose wants to *see and feel* each improvement option before choosing. Build clickable,
animated HTML prototypes (no backend, no build step), one standalone file per option, in
`/home/agent/explore-work/proto/<LETTER>.html`. Desktop 1440×900 first.

## Look (match Kolmi / prototype J exactly)
Copy the CSS tokens, fonts, icon set (the `P` icon paths + `ico()` helper), the bar/focus/map
styles and the honey trail colour from `/home/agent/explore-work/brief/explorar.html` (prototype J:
`protoFM(..., 'J')`). Warm greys, depth by tone (no borders/shadows), icons over text, minimal copy,
one thing moving at a time, smooth interruptible motion, `prefers-reduced-motion` respected.
Screenshots of the real app for reference: `/home/agent/explore-work/shots/final-focus.png`,
`final-map.png`, `icons-view.png`, `v2-provisional.png`.

## Data (real, use it)
`/home/agent/explore-work/proto/passkeys-trace.json`: a real Monid trace for the topic **"passkeys"**
(exa /search news with dates, parallel /image-search images with `image_url`, Wikipedia "WebAuthn"
text, a Scholar call that failed with a provider 503). Use these real titles, dates, URLs and images
(remote https images are fine). Where a prototype needs content the trace lacks (a second view, a
chart's numbers), write plausible content and mark it with a tiny `sim` chip so it's clear it's
simulated. Never invent a source URL.

## Each prototype
- Opens on the same base: the "Passkeys" focus view (header, source chips "via Monid · …",
  a hero card with the web.dev diagram image, short text, related list with relation icons, the
  bottom input) — then demonstrates its option with real interaction (click/drag/type/hover)
  and timed simulated latency where it matters (use realistic times from the trace).
- A tiny "▶ demo" button in a corner that plays the interaction automatically (for recording);
  also works by hand.
- No explanatory copy on the screen beyond one small label with the option letter and name in the
  top bar.

## Options
A. The wait fills with real material: after typing "passkeys", header + skeleton at once; as each
   Monid call returns (timings from the trace) its items appear inside the skeleton (dated headline
   rows, image thumbnails, the Wikipedia line), then the view writes itself over them.
B. Live "what if" handle: select a piece (e.g. "How long does a passkey sign-in take vs a password?"
   or "adoption by year") → a slider/handle appears on it; dragging it updates only that piece
   continuously (simulate streaming: the piece's text/chart morphs while dragging).
C. Fan of paths with real material: "beside" on a piece opens 3–4 candidate cards (thumbnail +
   snippet + "via Monid · provider") fanned out; hovering previews, clicking one grows into the view.
D. Live data in a chart: a piece fetches real numbers (status "Fetching data · Monid") and draws a
   chart with date and source (sim numbers marked `sim` if not in the trace).
E. A phrase unfolds in place (Nutshell): select "phishing-resistant" in the text → an inline
   expandable mini-explainer opens inside the paragraph with a one-line recap; collapse returns.
F. Compare as a difference: drag one view card onto another (e.g. Passkeys vs Passwords) → aligned
   rows of dimensions with differences highlighted and a one-line summary.
G. Always-visible minimap: a small map in a corner with regions, trail and "you are here"; it
   updates as you move; click it to zoom out to the full map (animated).
H. Continuous zoom piece → view: "deeper" on a piece makes the piece grow into the new view (FLIP
   animation), and zooming out shrinks back to it.
I. Replayable trail: a play button animates the session's path across the map node by node,
   showing each view's thumbnail as it passes; scrub to any step.
J. Feedforward while typing: typing in the bottom input shows a faint outline of what will come
   (a ghost header + block outlines + which tools would be called) that updates as you type; Enter
   materialises it.
