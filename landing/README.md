# Landing

Kolmi's public page: what it is, how it works and where its code is, for whoever is thinking of
bringing it to their class. It is not part of a class's instance. `docker-compose.yml` never
builds it, and a class that deploys Kolmi doesn't need it.

## What it says

It follows the [README](../README.md) section by section. Where the README shows a screenshot,
the landing shows the real thing, built from the app's own parts:

| README | Landing |
|---|---|
| `before-after` | the two notes as cards with their status, and the page the pass wrote from them, with its diagram |
| How it works | an `AgentReplay` of that night's pass (made up and shortened, and it says so), then the table |
| `chat` | a made-up conversation drawn with `ChatMessage` and `ChatProposal`; the card works (Confirm and Cancel move it through its states) with nothing behind it |
| (not in the README yet) The AI in a note | a scripted scene of the note editor (`NoteAiDemo`): a student types, and a question becomes an answer with a heading, a line, a `Diagram` of the way from click to pixel and a `Table` of the steps. Made up, and it says so; it plays once in view, pauses when it leaves and shows its end under reduced motion |
| Your own AI, connected | one small `Diagram` (material read by your AI, notes left in Kolmi) and the command for a client |
| Around the notes | six small cards |

The README's `page` image has no live part: it is a plain screenshot of invented content. The
README's `chat.*.png` is a capture of the landing's own chat part, cropped, so it contains no
class data.

The texts live in `src/locales/en.js` and `es.js`, taken from `README.md` and `README.es.md`.
When the README changes, the landing changes in the same commit, in both languages.

## How it looks

Everything in [frontend/design.md](../frontend/design.md) and
[docs/brand-visuals.md](../docs/brand-visuals.md) applies: elastic-ui's parts, the app's
tokens, grey by default, no shadows of our own, one width and one column.

One exception, on purpose: **the honey aurora is the landing's decoration**. The app keeps it
for AI at work. The landing uses it the way the class invitation does: it fills the first screen
and the closing one, and `AgentReplay` brings its own in between. Two rules still hold. Text on
it is `fg` or `fg-secondary` only, with no card or fill of our own over it. And there is always
a grey section between two auroras.

The tokens at the top of `src/style.css` are a copy of `frontend/src/style.css`'s. Keep them in
step. The library's Spanish labels are not copied: they are read from the app's
`frontend/src/locales/elastic-ui.es.js`.

## How it is built

[Astro](https://astro.build) with `@astrojs/vue`, reusing the Vue components in `src/sections/`
and `src/components/`. Every page is rendered to HTML at build time, so the text is in the page
for crawlers and AIs that run no JavaScript. The sections ship no JavaScript; only the parts that
move or answer a click are islands, in `src/islands/` plus `HiveScene`, each passed into its
section's slot in `src/layouts/LandingPage.astro` and hydrated with the lightest `client:*` that
works: the header and the scroll indicator when the browser is idle, the scenes when they come
into view, the footer's links only where there is a pointer to open them. `src/vue-app.js`
installs elastic-ui in every Vue app; each root takes the page's language as a prop and gives the
library its labels (`useCopy` in `src/i18n.js`).

## Languages

Spanish at `/` and English at `/en/`, one page each (`src/pages/`). Each carries its canonical
URL, `hreflang` alternates (`es`, `en`, `x-default` on Spanish) and `og:locale`, and the language
switch is a link to the other page. A small script in the `<head>` opens the visitor's language
before the page paints: the one they picked with the switch (saved as `kolmi.locale`, the app's
key), else Spanish for a Spanish browser and English for any other. Crawlers are skipped, so each
URL keeps one language for search engines, which send readers to theirs through `hreflang`.

## Search engines and AIs

Besides the page itself, crawlers read the `<head>` (`src/layouts/LandingPage.astro`) and the
files in `public/`: the canonical URL, the Open Graph tags and their image (`og.png`, the logo
and slogan on the honey aurora, 1200×630), the JSON-LD, `robots.txt`, `sitemap.xml` (both pages,
with their alternates) and `llms.txt` (the project in Markdown, from the README, as llmstxt.org
lays it out). When the README changes what Kolmi is or does, update `llms.txt` in the same
commit.

## Run it

```bash
cd landing
npm install
npm run dev      # on :4321
npm run build    # a static site in dist/
```

Astro needs Node 22.23.4 or later. It installs elastic-ui from the app's packed copy, `../frontend/vendor/`. When the app bumps the
library, bump `package.json` here too.

## Deploy it

`npm run build` gives a static folder, `dist/`, that any web server can serve, as long as it
answers `/en/` with `en/index.html`. `deploy/landing.Dockerfile` builds it and serves it with
nginx (`deploy/landing.nginx.conf`). Where yours runs
(the server, the domain, the certificate) is personal setup and goes in `LOCAL.md`, never here.

Visits are counted by the script in `src/layouts/LandingPage.astro`, which points at a self-hosted Umami: no cookies,
no personal data. Its explanation lives here, not in a comment there: the built page ships its
comments, and to a crawler that runs no JavaScript they are most of what the page says.

## Explore article demo

The article at `/explore/` embeds the static app at `/explore-demo/index.html`.
The same app renders the article's gesture, word explanation and source examples.
It runs Explore's Vue components against prepared Hypertext responses. Read-only
source links still go to their original publications.

The checked-in static build comes from Kolmi's `explore/demo-mode` branch at
`e6cb77e9d615ee6178015a9fb0baf350df2dede9`. Landing builds copy it from `public/explore-demo/`, so they do
not require the demo branch or an app server. To update the snapshot, run
`npm ci` and `npm run build:explore-demo` from that branch's `frontend/`, then
run the following from the article branch's `landing/`:

```bash
node scripts/install-explore-demo.mjs /path/to/demo/frontend/dist/explore-demo
```

Update the recorded commit and commit the regenerated assets with the article.
