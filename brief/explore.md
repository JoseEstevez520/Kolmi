# Explore

A space to wander through any topic. Not a tutor: no tests, no progress, no set path. You type a
topic once ("What do you want to learn today?" → "neuroscience") and from then on you explore it
mostly by clicking, while the interface keeps generating itself around what you pick.

Everything here is open. It's the direction, not a spec.

## What it is

- **Exploration, not teaching.** Curiosity drives it, like getting lost in an encyclopedia or a
  museum. Nothing is graded and nothing has to be finished.
- **Generated UI, continuously.** It isn't one screen generated once: every click grows or
  changes what's already there. The pieces are the same ones the pages use (the OpenUI catalogue
  over elastic-ui: diagrams, cards, interactive pieces), so it looks like the rest of Kolmi.
- **Clicks over chat.** Most of the exploring is clicking, dragging, picking and combining, with a
  place to type kept for when words are faster. It doesn't look like a chat.
- **Real material through tools.** Each step can pull real things through tools (recent papers,
  images, data, news), so you find things instead of reading only what the model already knows.
  A tool layer such as [Monid](https://monid.ai) (many paid-per-use tools behind one key, over MCP)
  is the candidate.
  Which tools a view uses isn't fixed: the agent picks whatever fits the topic and the moment.
- **Kept for you, apart from the notes.** Exploring doesn't write into the notes or the pages. A
  session (its map and its trail) is saved for the person who made it, to come back to another
  day. It isn't shared.
- **Desktop first.** Mouse, trackpad and keyboard come first; it works on a phone, but touch
  isn't the priority yet.
- **Its own screen, a free start.** Explore is a screen of its own, reached from the sidebar, and
  starts from a blank field: no suggestions, no tie to the class tree.

## Shape: focus and map

You explore zoomed in and can always zoom out. Not a line: a trail or a column of panels limits
where you can go next.

- **Focus** — one full generated view at a time, replacing the last in place (like
  [Monogram](https://www.monogram.ai/)). Any piece in it, or any span of text you select, offers
  a few gestures: *deeper* (the view grows out of that piece), *beside* (a related topic), *compare
  with…* (another view you've seen), *what if…* (a control appears that changes one variable and
  regenerates only that piece) and *I know this* (dims that branch).
- **Map** — zooming out shrinks the focus into its place among everything you've seen. Jump to
  any view (cached, instant) or pick two to compare.
- **Ghosts** — at the map's edges, faint half-made nodes for what's near but unseen. Opening one
  generates it.

Three variants of the map are still open, all liked:

1. **Constellation** — a graph of the views, edges marked by the gesture that made them.
2. **Atlas with fog** — the topic as a territory of regions (molecules, cells, circuits, brain,
   behaviour, disease); exploring clears the fog. No score, just the map.
3. **Portals** — the views as live mini-cards, freely arranged; dropping one on another compares
   them.

Tried and dropped: a self-scrolling canvas (a trail, not a space), infinite zoom on its own (one
purpose only), a table of objects to combine, and side branches (linear).

## Typing, always there

Text still matters. A reserved space at the bottom centre (like Monogram's) takes anything you
type, at any time. It isn't a chat: there are no bubbles and no history, and the answer is
always UI. It acts on what's in focus. With a piece or a span selected, it changes only that piece. With
nothing selected, it adds to the current view, or opens a new view (an "asked" edge on the map)
when it's a different topic. What you type is also a signal for personalisation.

## Interactions beyond the click

Clicking is the floor, not the whole vocabulary. Interactions should feel natural and physical:
select a piece or a span and change it, drag, pinch to zoom out, scrub a value and watch the
piece follow. Motion is continuous and interruptible (a gesture can be reversed halfway), and
what you touch responds at once even while the model is still generating.

## Personalisation

People explore differently: some want a lot of text, others a diagram first, some go deep,
others wide. So the space adapts to the person.

- **A light first setup** — a few questions the first time (more text or more visuals, how deep,
  what you already know). Nothing heavy.
- **Preferences that emerge while exploring** — following Elicitive User Interfaces
  ([arXiv 2609.23642](https://arxiv.org/abs/2609.23642)): the generated view itself carries small
  ways to state a preference (a "less text" toggle on a piece, a half-made alternative to pick),
  since most preferences only form when you see something. Its six axes (fidelity, salience,
  quantity, frequency, assertiveness, placement) decide how much and how often to ask.
- **What you do** — what you open, skip, mark as known or compare tells the agent how you
  explore, without asking.

## What exists

From a survey in December 2026:

- **Generated UI per query:** Gemini's dynamic view and Google's generative UI research, and
  "Imagine with Claude" (UI generated on the fly as you click). The closest in spirit; neither
  feeds each step with outside tools nor uses a product's own component catalogue.
- **Maps that grow from a node:** Stanford's Co-STORM (a concept tree that grows while agents
  talk, MIT code), NotebookLM's mind maps (from your own sources), Connected Papers and
  ResearchRabbit (paper graphs).
- **Canvases you build yourself:** Heptabase, Scrintal, Flowith, Albus.
- **Tutors:** ChatGPT Study Mode, Claude's learning mode, Khanmigo, Oboe. Not this.

The gap: a free topic, explored by clicking through a continuous generated interface built from
real components, fed by real tools, without touching your notes.

## ML around it

Beyond the model that writes the UI, small learned pieces could help:

- Embeddings over what's been opened, to suggest the next thing to click and avoid repeats.
- Gaps in the topic's concept network, to surface what's near but unseen (the idea behind
  InfraNodus and recent work on curiosity as a gap in a topic network).
- Ordering concepts by what comes before what (prerequisite graphs from embeddings), so the
  space opens from the ground up when that helps.

## Open questions

- Which map: constellation, portals, or both laid out by meaning with the trail on top.
- The gesture vocabulary beyond the click, and how it works on touch.
- What the first setup asks, and where preferences are kept.
- How a topic opens by default: wide (many doors), deep (straight into something), or set by
  the first setup. Needs research on what feels most intuitive.
- Cost per session and per tool call, and how it's limited (later, after the prototypes).
