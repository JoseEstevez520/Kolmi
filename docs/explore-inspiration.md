# Explore mode: inspiration and readings

Research for Explore mode (`explore.md`, the shared build contract and prototype J). The earlier
UX brief (`docs/explore-research.md`) already covers Co-STORM, NotebookLM mind maps, Connected
Papers, ResearchRabbit, Google Dynamic view, Learn Your Way, Sensecape, Graphologue, Luminate,
Pad++, Infinite Craft, Ink & Switch's malleable-software essay, Elicitive UIs and the core
usability literature. This file adds prototypes, people and readings from 2022–2026 that were not
in that brief, chosen for what they suggest about clicking through a generated space fed by real
tools. Every "Borrow" line is a concrete move for Explore, not a summary.

## Inspiration

- **Prism and the computational notebook for ideas** — Linus Lee, 2024.
  <https://thesephist.com/posts/prism/> · <https://thesephist.com/posts/spc/>
  **What:** Decomposes text into interpretable concepts/features, lets you edit along semantic
  directions, and in the notebook pivots a media library around shared concepts, composes new
  concepts, and views the library through that lens. **Borrow:** make "related" items and *what
  if* pivots concept-first: selecting a concept in a piece filters/regroups related items by that
  shared idea, and combining two concepts creates a temporary lens. **verified.**

- **Learning Sandbox** — Amelia Wattenberger & Eirini Kalliamvakou, GitHub Next, 2024.
  <https://githubnext.com/projects/learning-sandbox/>
  **What:** Generates a personal interactive coding sandbox with bite-sized, skippable
  explanations that update as the learner asks questions. **Borrow:** *deeper* should produce a
  small runnable playground inline (change one value, see the effect) rather than another block of
  prose. **verified.**

- **Chat is AI's command line** — Amelia Wattenberger, 2026.
  <https://wattenberger.com/thoughts/ai-is-still-in-its-terminal-era>
  **What:** Argues chat is good for rough direction, while fine-grained adjustments need direct
  manipulation like Sketchpad and VisiCalc: grab the timeline/parameters and see consequences.
  **Borrow:** every generated view should carry at least one direct handle (slider, drag, toggle)
  so the fixed input stays for coarse shifts and the piece itself handles tweaks. **verified.**

- **Language Model Sketchbook** — Maggie Appleton, 2023.
  <https://maggieappleton.com/lm-sketchbook>
  **What:** Small non-chat writing prototypes: background "daemons" that suggest edits,
  cause/consequence "branches", and "Epi" span actions (rephrase, critique, find evidence).
  **Borrow:** span selection offers typed intellectual moves (cause, consequence, counterexample,
  evidence) and opens a small cause→effect chain for that span. **verified.**

- **Chopin** — Maggie Appleton & Krzysztof Cieślak, GitHub Next, 2026.
  <https://githubnext.com/projects/chopin/> · <https://github.com/githubnext/chopin>
  **What:** Multiplayer planning document where the agent extracts decisions into first-class
  cards with options, comparison tables and recorded answers, separate from the prose and
  durable across rewrites. **Borrow:** *compare* and *what if* can emit a decision card that
  aligns criteria across two views and records the pick in the trail; saved choices survive later
  view regeneration. **verified.**

- **Embark** — Paul Sonnentag, Alexander Obenauer & Geoffrey Litt, Ink & Switch, 2023.
  <https://www.inkandswitch.com/embark/>
  **What:** Dynamic travel-planning outline mixing mentions, spreadsheet-like formulas and rich
  views (map, calendar, routes, weather) that pull live external data into one document.
  **Borrow:** a *what if* control can recompute against live Monid data (weather, route, price,
  date) and display the result as an inline chart/timeline inside the same piece. **verified.**

- **Figma Weave (formerly Weavy)** — Weavy team, acquired by Figma, 2024–2025.
  <https://www.figma.com/blog/welcome-weavy-to-figma/> ·
  <https://help.figma.com/hc/en-us/articles/35965787376919-Figma-Weave-FAQ>
  **What:** Node canvas where outputs branch, remix and feed the next generation step, with each
  step editable and a full workflow publishable as a simplified tool. **Borrow:** persist a chain
  of *what if*/*rewrite* edits on a piece as a reusable mini-tool, and show branching provenance
  as edges/nodes on the map. **verified.**

- **Krea Realtime** — Krea, 2025.
  <https://www.krea.ai/blog/announcing-realtime-video> · <https://www.krea.ai/docs/realtime>
  **What:** Canvas whose output updates continuously while you draw, type or change parameters;
  no render button, with a strength control and last-result preview. **Borrow:** dragging a *what
  if* handle should stream updates into only that piece (debounced, last good content kept until
  the next arrives) so the control feels live during latency. **verified.**

- **Wiki Explorer** — Kanishk Sachdev, 2026.
  <https://www.kanishksachdev.com/blog/wiki-explorer>
  **What:** Whole-Wikipedia graph (7.2M articles, 707M links) with click-to-expand article
  neighborhoods, shortest-path races, and an Atlas map where communities form named continents
  and zoom replaces region names with article names. **Borrow:** copy its semantic-zoom ladder
  (far: region continents; mid: node labels; near: cards) and add "path between two seen views"
  as a discovery gesture on the map. **verified.**

- **RabbitHole** — Aly Abou-Zaid, 2025–2026.
  <https://getrabbithole.io/>
  **What:** Browser extension that grows a tree of every Wikipedia article read and keeps a
  minimap plus history so a rabbit hole can be revisited. **Borrow:** keep a persistent minimap
  and current-node marker on the focus screen; opening a branch should fork the trail rather than
  silently overwrite the path. **verified.**

- **WhereWiki** — independent project, 2025.
  <https://wherewiki.org/> ·
  <https://googlemapsmania.blogspot.com/2025/11/mapping-wikipedia-rabbit-hole.html>
  **What:** Maps Wikipedia links onto a geographic map and adds a slider that hides low-value
  pages by a computed interestingness score so the graph stays readable. **Borrow:** replace a
  fixed ghost cap with a map-density/relevance threshold or small clutter slider that hides weak
  ghosts; users tune how much unknown territory is visible. **verified.**

- **Imagine with Claude** — Anthropic, 2025.
  <https://x.com/claudeai/status/1972706820306112695> ·
  <https://reidbarber.com/blog/reverse-engineering-imagine-with-claude>
  **What:** Research preview where Claude generates software on the fly in a browser desktop
  through MCP DOM tools (`window_new`, `dom_replace_html`, `dom_append_html`, streamed HTML); no
  app code is prewritten and each interaction triggers new generation. **Borrow:** give the agent
  a tiny patch toolset that updates just the clicked block (and can call Monid for that block)
  instead of regenerating a whole view; clicking a generated control can generate its response on
  demand. **verified.**

- **Learn About** — Google Labs / LearnLM, 2024–2025.
  <https://learning.google.com/experiments/learn-about> ·
  <https://blog.google/outreach-initiatives/education/learning-in-the-ai-era>
  **What:** Topic-to-learning-companion with interactive expandable guides, images/videos pulled
  from Search, misconception callouts and questions. Reviewers noted consecutive suggestions can
  steer a single linear path. **Borrow:** start-view doors can be an expandable list where a row
  opens in place into a visual overview plus a contrast/misconception callout, with Monid source
  thumbnails attached. **verified.**

- **Nutshell** — Nicky Case, 2022.
  <https://ncase.me/nutshell/>
  **What:** "Expandable, embeddable explanations": click a marked phrase to expand a short
  explanation inline, recursively, even pulling snippets from other pages; after an interruption
  it recaps the sentence. **Borrow:** selecting a span and choosing *deeper* can expand an
  interactive mini-explanation inline inside the current view, with a one-line recap, instead of
  leaving the reading context. **verified.**

- **Dynamicland / Realtalk** — Bret Victor and the Dynamicland community, 2017–2024.
  <https://dynamicland.org/> · <https://dynamicland.org/2024/FAQ/>
  **What:** A communal computing room where programs live on physical paper, projectors make
  objects active, everything is visible and editable by everyone, and you act by pointing at real
  things. **Borrow:** treat the map as a room with stable, named landmarks and views as objects
  in place; zooming/pointing should feel like stepping back from and toward a shared place, not
  switching apps. **verified.**

- **Orca** — Peiling Jiang & Haijun Xia, CHI 2026 Honorable Mention.
  <https://hci.ucsd.edu/orca> · <https://arxiv.org/abs/2505.22831>
  **What:** Spatial browser canvas treating webpages as malleable materials: overview/grid,
  contextual expansion that opens relevant pages from the current context, parallel starting
  points, and AI feedforward option lists while the user keeps steering. **Borrow:** add a
  contextual-expansion handle on any piece that opens 3–4 parallel candidate views/sources with
  Monid thumbnails, and let a new topic start with several generated doors before committing.
  **verified.**

- **ImaginationVellum** — Marquardt et al., Microsoft Research, UIST 2025 Honorable Mention.
  <https://dl.acm.org/doi/10.1145/3746059.3747631>
  **What:** Ideation canvas where arrangement and proximity act as prompt; "generative strokes"
  interpolate outputs between nearby intent tags (semantic, style, variation), and provenance is
  replayable as ideation history. **Borrow:** *what if* on a piece can be a slider or stroke
  between two named poles (e.g. molecular ↔ behavioural, simple ↔ formal) that interpolates the
  piece, with every variant kept in the trail. **verified.**

- **Generative UI Playbook** — Gordon Brander & Ben Follington, 2024.
  <https://github.com/gordonbrander/generative-ui-playbook>
  **What:** Patterns for generative systems: find building blocks, give them a universal
  interface, compose for emergence, keep parts pure/stateless where possible. **Borrow:** give
  every piece the same gesture API and stable id, and keep views as source + data so any piece
  can compose with, compare to, or replace any other safely. **verified.**

- **Do What I Mean / AI buttons** — Matt Webb (after David Galbraith), Interconnected, 2025.
  <https://interconnected.org/home/2025/08/29/dwim>
  **What:** Argues AI removes interface bureaucracy by letting outcomes be described and saved as
  buttons; more context lets the system do what is meant rather than what is literally asked.
  **Borrow:** when a person repeats a *what if* or *rewrite* instruction, pin that outcome as a
  small persistent control on the piece, automatically sending the current piece, selection and
  trail as context. **verified.**

- **Orbit and "situated ideas"** — Andy Matuschak, 2020–2024.
  <https://withorbit.com/> · <https://andymatuschak.org/situated-idea-memory-system>
  **What:** Research platform for memory prompts embedded in context; "situated ideas" attach
  machine-generated prompts to a highlighted span with a pointer back to the full source context.
  **Borrow:** *I know this* stores a pointer to the exact piece/span with timestamp, dims the
  related map region and removes it from future ghost/suggestion candidates, without adding any
  quiz or review loop. **verified.**

## Readings

1. **Explorable Explanations** — Bret Victor, 2011.
   <https://worrydream.com/ExplorableExplanations/> — An explanation should still read as a
   coherent argument when untouched; interaction is an optional nudge into a model, not a blank
   sandbox. Every generated view needs a readable default state and integrated, skippable controls.

2. **Up and Down the Ladder of Abstraction** — Bret Victor, 2011.
   <https://worrydream.com/LadderOfAbstraction/> — Insight comes from moving between levels:
   directly control parameters, step up to a representation over all their values, step down by
   pointing at a concrete case. Map zoom levels should each show a different useful
   representation, not smaller copies; *what if* is explicit parameter control.

3. **Direct Manipulation: A Step Beyond Programming Languages** — Ben Shneiderman, 1983.
   <https://doi.org/10.1109/MC.1983.1654471> — Direct manipulation means visible objects,
   physical/incremental actions and rapid, reversible results. A *what if* handle should change
   the piece continuously, preview reversibly and never require a command dialog.

4. **As We May Think** — Vannevar Bush, 1945.
   <https://www.theatlantic.com/magazine/archive/1945/07/as-we-may-think/303881/> — The Memex's
   core artifact is the trail, not the page: links built by association and kept for later
   consultation. Save the trail as the session's main object; the scrubber should let people
   inspect branch points and jump back into any visited view.

5. **Feedforward in Generative AI: Opportunities for a Design Space** — Bryan Min & Haijun Xia,
   2025. <https://arxiv.org/abs/2502.14229> — Showing an anticipated outline/minimap of the
   model's response before submit reduces blind turn-taking and lets users edit the expectation.
   While typing in the fixed input, preview the coming view's shape or piece candidates as ghost
   blocks/chips the person can trim before submitting.

6. **Visual Comparison for Information Visualization** — Michael Gleicher et al., 2011.
   <https://graphics.cs.wisc.edu/Papers/2011/GAWJHR11/> — Comparisons use juxtaposition,
   superposition and explicit encoding; computed encodings show subtle differences directly.
   *Compare* should offer more than two thumbnails: align shared dimensions and highlight
   computed differences in one summary. (See also L'Yi et al., 2020,
   <https://doi.org/10.1109/TVCG.2020.3030419>.)

7. **Navigation Patterns and Usability of Zoomable User Interfaces With and Without an Overview**
   — Kasper Hornbæk, Benjamin Bederson & Catherine Plaisant, 2002.
   <https://dl.acm.org/doi/10.1145/586081.586086> — Users preferred an overview and used it to
   keep their position; animated zoom helps build a spatial model, though overview switching adds
   effort. Keep a lightweight overview visible during focus and animate focus↔map transitions.

8. **Response Times: The 3 Important Limits** — Jakob Nielsen, 1993/2010.
   <https://www.nngroup.com/articles/response-times-3-important-limits/> — 0.1 s feels instant,
   1 s keeps flow, 10 s is where attention leaves. Local selection feedback stays under 0.1 s,
   plan/skeleton appears under 1 s, streamed content before 10 s, with cancel for longer calls.

9. **The Effect of Skeleton Screens** — Mejtoft, Långström & Söderström, ECCE 2018.
   <https://dl.acm.org/doi/10.1145/3232078.3232086> — Skeletons did not reliably beat spinners
   on perceived speed in first visits, though they help reserve layout; results across studies
   are mixed. Use skeletons mainly to hold geometry, pair them with real tool status and
   streaming, and delay them briefly so fast cached views never flash.

10. **Understanding WCAG 2.2 SC 2.5.1: Pointer Gestures** — W3C, 2023.
    <https://www.w3.org/WAI/WCAG22/Understanding/pointer-gestures> — Any multipoint or
    path-based gesture (pinch zoom, drag) must have a single-pointer alternative. Every pinch and
    drag on the map or piece needs visible buttons and keyboard equivalents.

11. **The Design of Everyday Things** — Don Norman, 1988/2013.
    <https://jnd.org/books/the-design-of-everyday-things-revised-and-expanded-edition/> — The
    gulfs of execution and evaluation: people need to see what actions are possible and what
    happened. Selection must show a clear signifier for the available gestures, and every
    generated/replaced piece must visibly announce its new state.

12. **Easing and Duration** — Material Design 3, 2024.
    <https://m3.material.io/styles/motion/easing-and-duration/tokens-specs> — Small utility
    feedback runs 50–200 ms and medium transitions 250–400 ms with eased motion; desktop sits on
    the shorter end. Use quick eased zoom between focus and map, keep positions stable, and let an
    active gesture interrupt or reverse any transition.

13. **Generative and Malleable User Interfaces with Generative and Evolving Task-Driven Data
    Model** — Yining Cao, Peiling Jiang & Haijun Xia, CHI 2025.
    <https://dl.acm.org/doi/10.1145/3706598.3713285> — Generate and keep a small task data model,
    then map it to UI so direct manipulation and language edits change the model rather than
    throwing away the interface. Keep a piece's variables/sources as structured data so a *what
    if* slider edits one field and re-renders only that statement.

14. **Our Interfaces Have Lost Their Senses** — Amelia Wattenberger, 2023.
    <https://wattenberger.com/thoughts/our-interfaces-have-lost-their-senses> — Chat washed away
    texture, colour, shape and controls; different questions want different modalities. Pick the
    piece format by what is being shown (diagram for structure, slider for a continuous variable,
    cards for alternatives) instead of answering everything with text.

## Top 8 ideas to borrow

1. **Live *what if* handle on a selected piece:** a slider/stroke interpolating between two
   concept poles that streams changes into only that piece while dragging (Linus Lee, Krea
   Realtime, ImaginationVellum, Wattenberger).
2. **Feedforward in the fixed input:** while typing, show a ghost outline/minimap of the view or
   piece to come, with editable chips, before Enter is pressed (Min & Xia; Orca).
3. **Span expands in place, Nutshell-style:** select a phrase → it unfolds an interactive
   mini-explainer inline with a recap line, keeping the rest of the view intact (Nicky Case).
4. **Contextual expansion with real Monid material:** one handle on a piece opens 3–4 parallel
   candidate views/sources with live thumbnails and snippets to pick from (Orca, Wiki Explorer).
5. **Compare as an explicit diff:** dragging one view onto another aligns shared dimensions and
   shows computed differences plus a one-line summary, not just two side-by-side cards (Gleicher;
   Chopin decision cards).
6. **Semantic map with named continents and a minimap:** far zoom shows the topic's regions,
   mid shows node labels, near shows mini cards, with animated zoom and a persistent "you are
   here" overview (Wiki Explorer, Hornbæk et al., Victor).
7. **On-demand patching of clicked controls:** clicking a generated control triggers a small
   patch + Monid fetch for just that block, streamed in place, instead of regenerating the screen
   (Anthropic Imagine with Claude).
8. **Trail as a replayable provenance path:** numbered path with branching edits, animated replay
   or scrub between views, and instant jump to cached nodes (Memex, ImaginationVellum, RabbitHole).
