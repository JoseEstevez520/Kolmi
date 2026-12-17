# Explore design options

Six self-contained HTML mockups for the owner to choose from: three maps and three richer
views. Each is a single HTML file with inline CSS, local images under `assets/` and a 1920×1080
screenshot beside it (the two taller view options are captured full page). Open any `.html`
directly in a browser; `index.html` links them all.

## Maps

All three name every node, keep the trail in amber, and use flat tonal fills only — no blurred
regions, no shadows.

| Option | File | Screenshot | Direction |
| --- | --- | --- | --- |
| A · Constellation | `map-a-constellation.html` | `map-a-constellation.png` | A calm spatial field with labelled pill nodes, curved relation lines and quiet region labels. |
| B · Regional atlas | `map-b-atlas.html` | `map-b-atlas.png` | Four tinted region lanes with compact named cards and relation words between them. |
| C · Pathway | `map-c-pathway.html` | `map-c-pathway.png` | A left-to-right journey through the regions with the trail marked as numbered stops. |

## Richer views

Each view uses real openly licensed images with attribution, warm Kolmi tones, minimal copy,
and concept links that look clickable without explanation (pills/tags/arrowed solid links, not
dotted underlines).

| Option | File | Screenshot | Direction |
| --- | --- | --- | --- |
| A · Editorial spread | `view-a-editorial.html` | `view-a-editorial.png` | Serif-led magazine spread: large hero plate, a striking fact, two-column prose and a photo pair. |
| B · Annotated plate | `view-b-plate.html` | `view-b-plate.png` | A labelled study plate: big neuron diagram with numbered clickable callouts, notes and image strip. |
| C · Field notes | `view-c-fieldnotes.html` | `view-c-fieldnotes.png` | Quiet notebook: text with arrowed concept links and a stack of photo cards with captions. |

## Image credits

All images are from Wikimedia Commons and are stored locally in `assets/` for the mockups.

| File | Source | Author | Licence |
| --- | --- | --- | --- |
| `assets/neuron.png` | [Blausen 0657 MultipolarNeuron.png](https://commons.wikimedia.org/wiki/File:Blausen_0657_MultipolarNeuron.png) | BruceBlaus | CC BY 3.0 |
| `assets/synapse.jpg` | [Chemical synapse schema.jpg](https://commons.wikimedia.org/wiki/File:Chemical_synapse_schema.jpg) | Christy Krames, MA, CMI, for NIH / NIA | Public domain |
| `assets/brain.jpg` | [Brain autopsy lateral view.jpg](https://commons.wikimedia.org/wiki/File:Brain_autopsy_lateral_view.jpg) | Jensflorian | CC BY-SA 4.0 |
| `assets/glia.png` | [Glial Cell Types.png](https://commons.wikimedia.org/wiki/File:Glial_Cell_Types.png) | Holly Fischer | CC BY 3.0 |
| `assets/mri.jpg` | [MRI brain.jpg](https://commons.wikimedia.org/wiki/File:MRI_brain.jpg) | Wikimedia Commons contributor | Public domain |

Each HTML file also shows the credit and a link back to the Commons page under the image.

## Research behind the options

- **OpenUI, “State of Generative UI in 2026”** — declarative component catalogues with richer
  media and editorial layouts read better than raw HTML or plain chat bubbles:
  https://www.openui.com/blog/state-of-generative-ui-report
- **OpenUI Trip Planner / Nebius cookbook** — editorial spreads, moodboards, and keyless
  Wikipedia/Wikimedia photos with attribution by subject:
  https://github.com/thesysdev/burn-the-chat-cookbook/tree/main/nebius
- **OpenUI Open Intelligent UI** — `SearchImage`/rich-media primitives and mixed card/visual
  answers: https://github.com/thesysdev/open-intelligent-ui
- Kolmi's own research notes and contract: `docs/explore-research.md` §4 and `docs/explore.md`.

The goal is to avoid a generic AI look (chat bubbles, purple gradients, glass cards, walls of
copy) and keep the screen in Kolmi's warm paper/ink palette with real material.
