# Explore mode: UX research and decisions

Research for the Explore mode (`explore.md`, the shared build contract and prototype J). It answers
seven UX questions with primary sources where possible, then states a decision for Kolmi. The
sources are numbered and listed at the end; caveats are in "Not verified".

The product shape is fixed: one generated view in focus, replaced in place; a semantic map you zoom
out to; mostly clicks and natural gestures; a fixed bottom input; minimal UI with no hint copy;
cached views open instantly and generated views stream in.

## 1. How many gestures and signals at once

**Findings**

- Choice reaction time grows logarithmically with the number of alternatives (Hick–Hyman law)
  [1][2]. The cost is per decision, not per screen, so six clearly different actions on one selected
  piece are workable; a second row or ten equal options is not.
- Choice overload is real but conditional. The jam study found 6 options led to more purchases than
  24 [4], but a meta-analysis (50 studies) shows the effect depends on choice set complexity, task
  difficulty, preference certainty and time pressure [5]. Fewer, more meaningful actions win when
  the user is deciding what to explore next under uncertainty.
- Contextual menus should hold a small, focused set of actions tied to the selected element, and
  the same actions should also be reachable from a visible control, because hidden menus and
  gestures are missed [6]. Progressive disclosure keeps the default view light and reveals
  secondary options on request [7].
- Recognition beats recall: actions and options should be visible in context instead of remembered
  [8].
- Pointing cost depends on target size and distance (Fitts's law) [3]. Small icon-only buttons far
  from the cursor are slow, especially repeated on every piece.

**Decision for Kolmi**

- Keep prototype J's six gestures and no more: *deeper*, *beside*, *compare with…*, *what if…*,
  *rewrite*, *I know this*. Show the bar only on an explicit selection (click, text selection or
  keyboard focus), anchored next to the piece, with 32 px minimum targets and tooltips that name
  the action and shortcut. No permanent toolbar and no per-hover buttons on every block.
- Put *deeper* and *beside* first (the common moves); the rest follow. If a seventh action is ever
  needed, it goes in one overflow menu, not a longer row. Compare's "pick another view" picker and
  the preference profile stay in popovers, not on the bar.
- On small screens or narrow windows, keep three primary actions plus an overflow; mobile touch is
  a later pass.

## 2. How a topic opens by default: breadth, depth or setup

**Findings**

- Information foraging: users follow information scent, choosing the next click by its perceived
  relevance and cost [9]. Scent comes from labels, context and prior experience, so door labels and
  relation words matter more than the number of doors [10].
- In hypermedia learning, novices tend to browse breadth-first (overview before detail) to avoid
  disorientation, while experts use depth-first moves to locate specific detail [11]. This is a
  learning-navigation study, not GenUI, but it matches the overview-first principle in information
  visualization: overview first, zoom and filter, details on demand [12].
- Curiosity is aroused by a perceived information gap [13]; a small gap focuses attention and
  improves memory for the answer [14]. Showing the territory and a few named openings creates gaps;
  dumping a full subtopic closes the search too early.
- Serendipity research treats unexpected-but-relevant recommendations as its own goal, separate
  from novelty and diversity [15]. Relevance keeps the user oriented; a controlled surprise keeps
  exploration going.

**Decision for Kolmi**

- Default to breadth: the first view for a topic opens as one overview with a visual anchor, a
  one-line orientation, and the topic's 4–7 regions as visible doors (icon, title, relation). The
  related list adds 3–5 typed openings. Each door has enough scent to judge it, not a paragraph.
- Go straight to depth only when the query is already narrow (a specific molecule, person, event,
  equation) or when the first setup says "deep". The setup's overview/balanced/deep choice sets
  this default for future starts; "balanced" is the default.
- Do not use the first view for a quiz or a long text wall. The goal is to make the next click
  obvious and leave gaps visible on the map.

## 3. Discoverability of gestures without hints or onboarding copy

**Findings**

- The paradox of the active user: people start using software without reading instructions, and
  minimal manuals designed for learning by doing can outperform full documentation [16]. Tutorials
  interrupt, are often skipped and are quickly forgotten; pull revelations shown in context when
  relevant work better [17].
- Hidden menus and gesture-only actions are a known discoverability failure; there must be a
  visible alternative path to the same action [6].
- Gesture studies (surface computing) show that gestures derived from users' existing mental models
  are easier to guess and remember than arbitrary designer-defined sets [18][19]. Desktop wheel,
  pinch, drag and click are already conventional, so they need visible fallbacks, not teaching
  copy.
- Elicitive UI findings: low-fidelity or unfinished-looking elements invite modification, while
  polished, finished surfaces make users assume nothing can change. Interruptive marks were acted
  on more than ambient ones (50% vs 37% in Study 1), though preferences differ by person [20].

**Decision for Kolmi**

- No tutorial, coach marks, hint text or onboarding copy. Make actions visible instead: a piece
  shows a subtle handle/outline on hover or focus, a click opens the gesture bar in place, and text
  selection opens the same bar next to the span. The bar is always the complete, primary path.
- Keep the map button, zoom/fit buttons and back/forward visible with short tooltips (names and
  shortcuts, e.g. "Map (Esc)"). Wheel/pinch out, `Esc`, `+`/`−`/`0` and drag are accelerators with a
  visible equivalent; never the only route. Use grab/zoom cursors over the map.
- Let the screen teach by structure: typed relation labels on related items, numbered trail and
  typed edges on the map, fog and ghosts showing that more exists. Keep motion reversible and
  interruptible; the UI responds locally at once even while generation runs.

## 4. Perceived latency for generated UI that takes 5–30 s

**Findings**

- The classic limits: ~0.1 s feels like direct manipulation; ~1 s keeps the flow of thought; ~10 s
  is the limit of focused attention, after which users need visible progress and a way to
  interrupt [21].
- In a controlled chatbot study (240 adults), a 2 s time-to-first-token was rated less thoughtful
  and less useful than 9 s or 20 s; 9 s was rated most useful and 20 s added nothing [22]. This is
  a chat setting with a single text answer; it does not mean generated UI should be delayed.
- In field data (French compar:IA arena, 324k conversations, plus WildChat), showing the same
  answer instantly as a replay instead of streaming it cut its chance of winning a decisive blind
  vote by 25.8 points; the identical text won 57% when streamed vs 29% when replayed. Slower
  streamed answers earned no detectable vote credit, and a slower first exchange reduced the
  chance of a follow-up question (about 1.3 points per doubling of the wait, most loss in the
  slowest fifth) [23]. Streaming real output matters; waiting costs continuation.
- Showing work can raise perceived value ("labor illusion") [24], but it must be real work: tool
  names, sources and streamed content, not a fake progress animation.
- Skeleton evidence is mixed. A controlled study found skeleton screens scored higher on perceived
  speed and ease of navigation than spinners [26]; a 136-person test found the skeleton was
  perceived as the longest wait (2.82 s vs 2.41 s spinner vs 2.29 s blank) [27]. NN/g recommends
  skeletons for full-screen loads under 10 s, spinners for small modules of 2–10 s, and progress
  bars with a visible state for waits over 10 s [25].
- Web performance guidance (RAIL) targets ~100 ms for input response and 16 ms frames for
  animation; the same order of magnitude as the direct-manipulation limit [21][28].
- Optimistic updates make reversible local actions feel immediate before the server confirms [29].
  Prefetching/prerendering likely next navigations is a standard web pattern [30]. Google's
  dynamic view already warns that generated UI "can take a minute or more" [31]; Explore's 5–30 s
  path has to keep the screen usable throughout.

**Decision for Kolmi**

- Use these latency states (targets, not guarantees):

  | Time | What the screen does |
  |---|---|
  | 0–100 ms | Local feedback always: selection highlight, gesture bar, pressed states, map pan/zoom, drag, `I know this` toggle, slider movement follows the pointer. No waiting on the network. |
  | 100 ms–1 s | Cached view swaps in whole and instantly (map jump, back/forward, re-open); this is navigation, so keep it instant. Regenerating one piece keeps the old piece visible until the replacement is streamed, then swaps in place. |
  | 1–10 s | For an unvisited view: `plan` arrives (<2 s per contract) and swaps in the header/icon/region plus a structural skeleton. Real tool status lines ("Searching recent papers"), source chips and streamed OpenUI statements appear as they arrive. Stream statement by statement; never dump the whole finished view at once. The user can select, scroll, open the map, or press back while it generates. |
  | Over 10 s | Keep the last good content (or the planned skeleton) on screen with the current real status and a clear stop/cancel control. Do not show a fake percent bar; show what is being searched and let the user leave/redirect. |

- Prefetch on intent: when a related item, ghost or map node is hovered/focused for ~150–300 ms, or
  when the map is opened, warm the session cache and compute cheap embeddings/candidate metadata.
  Cache views and per-piece generations keyed by `(session, view, gesture, piece)`; `what_if` and
  `rewrite` must regenerate only the affected statement (`replaced: true`).
- Do not add artificial delay to look thoughtful. Streaming the real view, showing real tool
  activity and keeping controls live is the design; a blank spinner over the whole screen is not.

## 5. Semantic zoom and spatial memory on the map

**Findings**

- Pad++ introduced semantic zoom: zooming out replaces objects with simplified representations
  rather than just shrinking them [32]. A review of overview+detail, zooming and focus+context
  found multi-scale interfaces reduce navigation time when users shift between global and local
  tasks, with trade-offs per technique [33]. Zoomable UIs with an overview show mixed usability
  results, so an overview helps orientation but is not a free win [34].
- Spatial memory depends on stable layouts and repeated practice; users anchor locations to
  boundaries and landmarks [35][36]. Re-flowing a graph after every addition destroys that memory.
- Multilevel abstraction helps exploration: Sensecape's within-subject study found users explored
  more topics and built more hierarchical structure when levels of abstraction were externalized
  [37]. Graphologue turns linear LLM text into a live node-link diagram for non-linear exploration
  [38]. Luminate generates dimensions to browse many responses instead of converging on the first
  [39]. Co-STORM keeps a dynamic mind map while agents uncover unknown unknowns [40].

**Decision for Kolmi**

- Use three semantic zoom levels in `SpatialMap`, with continuous motion between them but labels
  that switch at fixed thresholds:
  - **Far**: region names, dots/landmarks, fog, the numbered trail, faint ghosts.
  - **Mid**: node titles, typed edges, trail numbers, current-node highlight, ghosts labeled.
  - **Near**: mini cards (title, icon, source count, one-line summary, "open").
- Keep node positions stable for the life of a session: new views are placed deterministically near
  their parent/region by the embedding layout and never trigger a full re-layout on revisit.
  Persist positions, restore the previous map viewport when zooming back from focus, and keep
  regions and the trail as fixed landmarks. A fit button recenters; no automatic re-arrange.
- Fog: one fog field per region, clearing when a node in it is opened (not on hover). Ghosts: show
  at most 3–4 at once, only at the edge of cleared territory or between explored clusters; faint,
  dashed, label+icon only, click to generate (header/skeleton first). Ghosts never enter the trail
  or count as seen until opened. Keyboard `+`/`−`/`0`/arrows and `prefers-reduced-motion` are
  required.

## 6. Eliciting preferences while exploring (Elicitive UIs)

**Findings**

- The Elicitive UIs paper (Kim, Min, Xia & Kim, 2026) proposes generating elicitation techniques
  inside the interface along six axes: **fidelity** (how finished the UI looks), **salience** (how
  noticeable the ask is), **amount** (how much is asked at once), **frequency** (how often it
  appears or returns), **assertiveness** (how strongly it pushes for an answer) and **placement**
  (how directly it points at the part to change) [20]. (The brief lists these as fidelity,
  salience, quantity, frequency, assertiveness and placement; the paper's axis is "amount".)
- Study 1 (12 participants, 36 sessions): 330 elicitation marks shown, 139 acted on (42%);
  63% of rated preferences (n=169) emerged from seeing the mark, not from being already on the
  user's mind. Action was 24% on first showing and fell to 13–15% when a passed-over mark
  reappeared. Interruptive marks were acted on more than ambient ones (50% vs 37%), but tolerance
  varied by person. "Alternatives" was the technique users most wanted more of (9 more, 0 drop);
  the Squiggle mark was most often wanted removed (6 drop among 11 votes). Propositional marks
  (showing an alternative) beat marks that only signaled uncertainty. Placement on a component
  clarified the scope of a change; 79% of preference actions picked one of the shown alternatives
  [20].
- Study 2 (3-day deployment, N=3): several elicitation-profile coordinates stabilized by the
  second session; participants preferred steering a profile with sliders over rating individual
  marks; the profile read as a user-level default that could be adjusted for a task. Responses
  varied more by person than by task, though the variance tests were not significant (p=.057–.64)
  [20].
- In mixed-initiative interfaces, the system should weigh the value of asking against the user's
  attention and uncertainty, and prefer low-interruption when confidence is low [41]. Preference
  elicitation in recommender systems costs user effort; early, lightweight signals and implicit
  behavior reduce it [42].

**Decision for Kolmi**

- First setup: one light, skippable screen (text vs visual, overview/balanced/deep, known-topic
  chips, pace). Store it with `explore_prefs` as the user default. Do not repeat it later.
- During exploration, ask at most one inline preference per new view, ambient (revealed on the
  piece or on hover/selection), propositional ("less text", "show another", a what-if control),
  placed on the exact piece, and never blocking generation. Retire the ask once answered or
  skipped; re-ask only when a later change creates a new decision (e.g., after a rewrite). If two
  asks in a session go unanswered, stop asking for the rest of that session.
- Prefer behavior over questions: opens, skips, `known`, compare choices, what-if values, rewrite
  requests and typed text all update the profile silently. The profile button shows 3–4 plain
  sliders (text↔visual, broad↔deep, ask less↔more, maybe pace) rather than a checklist of
  techniques. Keep assertiveness low and frequency low by default.

## 7. Repetition and convergence risk of LLM-generated exploration

**Findings**

- Deng, Brucks & Toubia (2026) find independent LLM ideation sessions are less diverse than
  independent human samples, through two mechanisms: LLMs aggregate knowledge into one
  distribution rather than partitioned human knowledge, and early outputs cause fixation that
  constrains later ideas. Persona modifiers improve partitioning but amplify fixation; combining
  personas with chain-of-thought prompting produced the highest diversity [43].
- Chen et al. (2026, ACL Findings) show "diversity collapse" in multi-agent systems is driven
  primarily by interaction structure: dense communication accelerates premature convergence;
  preserving independence and disagreement helps [44].
- Field and lab studies agree that model assistance can raise individual quality while reducing
  collective diversity: stories written with AI ideas are more similar across writers [45], and
  LLM-assisted essay writing increases similarity between authors and reduces lexical/content
  diversity [46].
- Curiosity can be modeled as semantic information gaps in a topic network: Hopp et al. (ACL
  2025) predict reader curiosity from topic-network topology, improving explained deviance from
  30% to 73% over baseline [47]. InfraNodus uses a related idea: show clusters and bridges/gaps in
  a concept graph [49]. This supports choosing next topics at the boundary of what has been seen
  rather than next to the most recent one.
- Embedding similarity and diversity reranking are established tools: sentence embeddings give
  semantic similarity [50], and maximal marginal relevance (MMR) scores candidates by relevance
  minus redundancy against already-selected items [48].

**Decision for Kolmi**

- Reuse the app's existing embedder (`get_embedder`, default `text-embedding-3-small`, 1536 dims)
  on each view's title+summary (optionally related titles). Compute novelty for a candidate as its
  similarity against all views already in the session. Suppress exact title repeats and
  near-duplicates (start with cosine ≥0.90; tune from logs). If `EMBEDDING_API_KEY` is absent,
  fall back to normalized title-token overlap + region/relation diversity; Explore still works.
- Rank the 4–6 related items and ghosts with MMR-style scoring: relevance to the current piece
  minus similarity to seen views, plus an explicit coverage term (prefer under-represented regions
  and different relation types). Hard-cap 1–2 suggestions per region so a view does not offer five
  doors into the same cluster. Place ghosts at boundaries: low-coverage regions adjacent to the
  current one, or bridges between two visited clusters that are semantically close but not yet
  connected. Known/dismissed items are negative signals and are not re-suggested.
- Counter fixation structurally: generate related/ghosts from independent candidate sets (not
  conditioned on earlier suggested titles), never pass previous suggestions as examples to copy,
  vary the angle for `beside` (deliberately another region or relation), and keep the UI agent
  independent of the orchestrator's suggestion list. Log repeats (same title/region, pairwise
  title similarity) and distinct regions per session; test the same topic start 3 times to see
  whether suggestions converge. The 0.90 threshold and MMR weight are starting heuristics, not
  validated constants.

## Not verified

- Elicitive UIs (arXiv 2609.23642) is a September 2026 preprint; its own authors note small
  samples, no task-quality measure and non-significant variance tests. Its tasks were chat-to-UI
  learning/writing/planning, not free spatial exploration. The HTML was read; supplementary code
  was not inspected.
- Deng, Brucks & Toubia (2602.20408) and Chen et al. (2604.18005) are 2026 preprints; Chen et al.
  is listed on arXiv as accepted at ACL 2026 Findings. Full PDFs were not read for this doc; claims
  come from their abstracts and the previous brief.
- "Worth the Wait?" (arXiv 2611.33050, 24 Nov 2026) is a v1 preprint; its numbers come from the
  abstract and HTML. It measures chat answers, not generated UI, and uses field data from a French
  chatbot arena; treat the 25.8-point replay penalty as strong context, not a direct GenUI result.
- Tan et al. (CHI 2026) findings come from the abstract and metadata, not the full paper.
- Viget's 2017 skeleton-screen post returned HTTP 429 during this research; the 136-participant
  result and numbers (2.82 s / 2.41 s / 2.29 s) were read from multiple secondary summaries.
- Chen, Fan & Macredie is cited as 2002 in some papers but Crossref lists the DOI volume as 2006;
  its breadth-first/depth-first finding comes from indexed summaries, not the full text.
- NN/g articles are practitioner guidance based on research, not controlled experiments. Some
  exact study sizes and dates on NN/g pages were not independently checked.
- Fog and ghost-node patterns on knowledge maps have little direct experimental literature that I
  could find; the recommendation is inferred from spatial-memory, overview+detail and multilevel
  exploration research plus prototype J.
- Adaptive/embedding thresholds (cosine 0.90, MMR lambda, hover prefetch delay 150–300 ms, ask
  caps) are design starting points to calibrate with logs; they are not findings from a study.

## Sources

1. Hick, W. E. (1952). On the rate of gain of information. *Quarterly Journal of Experimental Psychology*. https://doi.org/10.1080/17470215208416600
2. Hyman, R. (1953). Stimulus information as a determinant of reaction time. *Journal of Experimental Psychology*. https://doi.org/10.1037/h0056940
3. Fitts, P. M. (1954). The information capacity of the human motor system in controlling the amplitude of movement. *Journal of Experimental Psychology*. https://doi.org/10.1037/h0055392
4. Iyengar, S. S., & Lepper, M. R. (2000). When choice is demotivating: Can one desire too much of a good thing? *Journal of Personality and Social Psychology*. https://faculty.washington.edu/jdb/345/345%20Articles/Iyengar%20%26%20Lepper%20(2000).pdf
5. Chernev, A., Böckenholt, U., & Goodman, J. (2015). Choice overload: A conceptual review and meta-analysis. *Journal of Consumer Psychology*. https://doi.org/10.1016/j.jcps.2014.08.002
6. Nielsen Norman Group. Contextual Menus: Delivering Relevant Tools for Tasks. https://www.nngroup.com/articles/contextual-menus/
7. Nielsen Norman Group. Progressive Disclosure. https://www.nngroup.com/articles/progressive-disclosure/
8. Nielsen, J. 10 Usability Heuristics for User Interface Design (Recognition rather than recall). https://www.nngroup.com/articles/ten-usability-heuristics/
9. Pirolli, P., & Card, S. (1999). Information foraging. *Psychological Review*. https://doi.org/10.1037/0033-295X.106.4.643
10. Nielsen Norman Group. Information Scent: How Users Decide Where to Go Next. https://www.nngroup.com/articles/information-scent/
11. Chen, S. Y., Fan, J.-P., & Macredie, R. D. (2006). Navigation in hypermedia learning systems: experts vs. novices. *Computers in Human Behavior*. https://doi.org/10.1016/j.chb.2004.06.004
12. Shneiderman, B. (1996). The Eyes Have It: A Task by Data Type Taxonomy for Information Visualizations. https://www.cs.umd.edu/~ben/papers/Shneiderman1996eyes.pdf
13. Loewenstein, G. (1994). The psychology of curiosity: A review and reinterpretation. *Psychological Bulletin*. https://doi.org/10.1037/0033-2909.116.1.75
14. Kang, M. J., Hsu, M., Krajbich, I. M., Loewenstein, G., McClure, S. M., Wang, J. T., & Camerer, C. F. (2009). The Wick in the Candle of Learning. *Psychological Science*. https://doi.org/10.1111/j.1467-9280.2009.02402.x
15. Jafari Ziarani, R., & Ravanmehr, R. (2021). Serendipity in Recommender Systems: A Systematic Literature Review. *Journal of Computer Science and Technology*. https://doi.org/10.1007/s11390-020-0135-9
16. Carroll, J. M., & Rosson, M. B. (1987). Paradox of the active user. *Interfacing Thought*. https://dl.acm.org/doi/10.5555/28446.28451 (also NN/g: https://www.nngroup.com/articles/paradox-of-the-active-user/)
17. Nielsen Norman Group. Onboarding Tutorials vs. Contextual Help. https://www.nngroup.com/articles/onboarding-tutorials/
18. Wobbrock, J. O., Morris, M. R., & Wilson, A. D. (2009). User-Defined Gestures for Surface Computing. *CHI 2009*. https://faculty.washington.edu/wobbrock/pubs/chi-09.02.pdf
19. Nacenta, M. A., Kamber, Y., Qiang, Y., & Kristensson, P. O. (2013). Memorability of pre-designed and user-defined gesture sets. *CHI 2013*. https://dl.acm.org/doi/abs/10.1145/2470654.2466142
20. Kim, E., Min, B., Xia, H., & Kim, J. (2026). Elicitive User Interfaces: Designing How Users Shape Generative Interfaces. arXiv:2609.23642. https://arxiv.org/abs/2609.23642 (HTML: https://arxiv.org/html/2609.23642v1)
21. Nielsen, J. (1993). Response Times: The 3 Important Limits. Nielsen Norman Group. https://www.nngroup.com/articles/response-times-3-important-limits/
22. Tan, F. F., Messerschmidt, M. A., Yin, W., & Nov, O. (2026). The Impact of Response Latency and Task Type on Human-LLM Interaction and Perception. *CHI 2026*. https://doi.org/10.1145/3772318.3790716
23. Chen, Z., Zhu, D., & Zheng, L. N. (2026). Worth the Wait? How Response Time and Streaming Shape Judgments of Generative AI Answers and Chatbot Engagement. arXiv:2611.33050. https://arxiv.org/abs/2611.33050
24. Buell, R. W., & Norton, M. I. (2011). The Labor Illusion: How Operational Transparency Increases Perceived Value. *Management Science*. https://doi.org/10.1287/mnsc.1110.1376
25. Nielsen Norman Group. Skeleton Screens 101. https://www.nngroup.com/articles/skeleton-screens/
26. Mejtoft, T., Långström, A., & Söderström, U. (2018). The effect of skeleton screens. *ECCE 2018*. https://doi.org/10.1145/3232078.3232086
27. Viget (2017). A Bone to Pick with Skeleton Screens. https://www.viget.com/articles/a-bone-to-pick-with-skeleton-screens/ (secondary summaries used; original returned 429)
28. web.dev. RAIL: Measure and optimize performance. https://web.dev/articles/rail
29. Apollo GraphQL Docs. Optimistic mutation results. https://www.apollographql.com/docs/react/performance/optimistic-ui
30. MDN Web Docs. Speculation Rules API. https://developer.mozilla.org/en-US/docs/Web/API/Speculation_Rules_API
31. Google Research (2025-11-18). Generative UI: a rich, custom, visual interactive user experience for any prompt. https://research.google/blog/generative-ui-a-rich-custom-visual-interactive-user-experience-for-any-prompt/
32. Bederson, B. B., & Hollan, J. D. (1996). Pad++: A Zoomable Graphical Sketchpad For Exploring Alternate Interface Physics. *Journal of Visual Languages and Computing*. https://mrl.cs.nyu.edu/publications/jvlc-96-pad/jvlc-96-pad.pdf
33. Cockburn, A., Karlson, A., & Bederson, B. B. (2009). A review of overview+detail, zooming, and focus+context interfaces. *ACM Computing Surveys*. https://doi.org/10.1145/1456650.1456652
34. Hornbæk, K., Bederson, B. B., & Plaisant, C. (2002). Navigation patterns and usability of zoomable user interfaces with and without an overview. *ACM Transactions on Computer-Human Interaction*. https://kasperhornbaek.dk/papers/TOCHI2002_ZUI.pdf
35. Scarr, J., Cockburn, A., & Gutwin, C. (2013). Supporting and Exploiting Spatial Memory in User Interfaces. *Foundations and Trends in Human-Computer Interaction*. https://doi.org/10.1561/1100000046
36. Nielsen Norman Group. Spatial Memory: Why It Matters for UX Design. https://www.nngroup.com/articles/spatial-memory/
37. Suh, S., Min, B., Palani, S., & Xia, H. (2023). Sensecape: Enabling Multilevel Exploration and Sensemaking with Large Language Models. *UIST 2023*. https://arxiv.org/abs/2305.11483
38. Jiang, P., Rayan, J., Dow, S. P., & Xia, H. (2023). Graphologue: Exploring Large Language Model Responses with Interactive Diagrams. *UIST 2023*. https://arxiv.org/abs/2305.11473
39. Suh, S., Chen, M., Min, B., Li, T. J. J., & Xia, H. (2024). Luminate: Structured Generation and Exploration of Design Space with Large Language Models for Human-AI Co-Creation. *CHI 2024*. https://arxiv.org/abs/2310.12953
40. Jiang, Y., Shao, Y., Ma, D., Semnani, S. J., & Lam, M. (2024). Into the Unknown Unknowns: Engaged Human Learning through Participation in Language Model Agent Conversations (Co-STORM). *EMNLP 2024*. https://arxiv.org/abs/2408.15232
41. Horvitz, E. (1999). Principles of mixed-initiative user interfaces. *CHI 1999*. https://doi.org/10.1145/302979.303030
42. Rashid, A. M., Albert, I., Cosley, D., Lam, S. K., McNee, S. M., Konstan, J. A., & Riedl, J. (2002). Getting to know you: Learning new user preferences in recommender systems. *IUI 2002*. https://cs.cornell.edu/~danco/research/papers/getting-to-know.pdf
43. Deng, Y., Brucks, M., & Toubia, O. (2026). A Cognitive Framework for Idea Diversity in Large Language Models. arXiv:2602.20408v2. https://arxiv.org/abs/2602.20408
44. Chen, N., Tong, Y., Yang, Y., He, Y., Zhang, X., Zou, Q., Wang, Q., & He, B. (2026). Diversity Collapse in Multi-Agent LLM Systems: Structural Coupling and Collective Failure in Open-Ended Idea Generation. arXiv:2604.18005 (ACL 2026 Findings). https://arxiv.org/abs/2604.18005
45. Doshi, A. R., & Hauser, O. P. (2024). Generative AI enhances individual creativity but reduces the collective diversity of novel content. *Science Advances*. https://doi.org/10.1126/sciadv.adn5290
46. Padmakumar, V., & He, H. (2024). Does Writing with Language Models Reduce Content Diversity? *ICLR 2024*. https://openreview.net/forum?id=Feiz5HtCD0
47. Hopp, M. D. S., Labatut, V., Amalvy, A., Dufour, R., Stone, H., Jach, H., & Murayama, K. (2025). Persistent Homology of Topic Networks for the Prediction of Reader Curiosity. *ACL 2025*. https://arxiv.org/abs/2506.11095
48. Carbonell, J. G., & Goldstein, J. (1998). The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries. *SIGIR 1998*. https://doi.org/10.1145/290941.291025
49. InfraNodus. How it works. https://infranodus.com/about/how-it-works
50. Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. *EMNLP-IJCNLP 2019*. https://arxiv.org/abs/1908.10084
