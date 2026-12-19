<script setup>
import {
  BookOpen, ChevronLeft, ChevronRight, Expand, FileText, Map, MousePointer2,
  Network, PanelLeft, Search, GitBranch, Layers, ListTree, MessageCircle, Pencil, EyeOff, SlidersHorizontal,
} from '@lucide/vue'
import { ref } from 'vue'
import { Button, Diagram, DiagramChip, ScrollIndicator, StickyHeader } from 'elastic-ui'
import copy from './copy.en.js'
import ExploreClip from './ExploreClip.vue'

const demoUrl = '/explore-demo/index.html'
const curio = 'https://curio-landing-phi.vercel.app'
const honey = '#a65b12'
const demoFrame = ref(null)
const gestures = [
  { label: 'Deeper', outcome: 'A new page about this piece', icon: ListTree, color: '#426d68' },
  { label: 'Beside', outcome: 'A new page on a related topic', icon: GitBranch, color: '#426d68' },
  { label: 'What if…', outcome: 'Change one variable and rebuild the piece', icon: SlidersHorizontal, color: honey },
  { label: 'Rewrite', outcome: 'Revise this piece in place', icon: Pencil, color: honey },
  { label: 'I know this', outcome: 'Dim this part of the trail', icon: EyeOff, color: '#426d68' },
]

function openFullScreen(event) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || !document.fullscreenEnabled) return
  const frame = demoFrame.value
  if (!frame?.requestFullscreen) return
  event.preventDefault()
  frame.requestFullscreen().catch(() => window.location.assign(demoUrl))
}
</script>

<template>
  <StickyHeader label="Kolmi">
    <template #logo>
      <Button href="/" variant="ghost" size="sm" class="-ml-2">
        <ChevronLeft aria-hidden="true" />
        <img src="/logo.svg" alt="" width="24" height="24" class="size-6" />
        Kolmi
      </Button>
    </template>
  </StickyHeader>

  <main class="px-4 pt-12 pb-20 sm:pt-16">
    <article class="mx-auto max-w-[42rem] space-y-14 text-base leading-relaxed sm:space-y-16">
      <header class="space-y-4">
        <div class="flex items-center gap-3">
          <Network class="size-6 text-[#a65b12]" aria-hidden="true" />
          <h1 class="text-[1.75rem] font-semibold leading-tight tracking-tight">{{ copy.title }}</h1>
        </div>
        <p>Explore is Kolmi’s entry for OpenUI’s <a :href="copy.contest">Burn The Chat</a>. What could exploring with AI look like outside a chat? Type a topic and Explore builds a page you can read, change and branch from.</p>
        <!-- The launch film, whole and with its sound: it plays only when the reader presses play.
             The clips further down are cut from it and stay silent. -->
        <figure class="wide-figure">
          <video class="block aspect-video w-full rounded-xl border border-border bg-white"
            width="1280" height="720" poster="/explore-media/film.webp" preload="none" controls playsinline
            aria-label="Explore, the launch film for Burn The Chat">
            <source src="/explore-media/film.mp4" type="video/mp4" />
          </video>
          <figcaption class="mt-1 text-xs text-fg-muted">The launch film, with sound.</figcaption>
        </figure>
      </header>

      <section class="space-y-4" aria-labelledby="trail-title">
        <h2 id="trail-title">From a thread to a trail</h2>
        <p>A chat keeps questions and answers in order. In Explore, ideas on the page become links. The map shows where each link took you.</p>
        <figure>
          <div class="comparison">
            <div class="space-y-3">
              <h3 class="flex items-center gap-2 font-medium"><MessageCircle class="size-4 text-[#a65b12]" aria-hidden="true" /> Chat</h3>
              <img src="/explore-media/chat-thread.svg" width="320" height="200" alt="One thread in sequence: Hypertext, answer, follow-up, next answer." />
            </div>
            <div class="space-y-3">
              <h3 class="flex items-center gap-2 font-medium"><Network class="size-4 text-[#426d68]" aria-hidden="true" /> Explore</h3>
              <img src="/explore-media/explore-trail.svg" width="320" height="200" alt="The Hypertext page branches into Memex and Xanadu. Memex opens a further page on associative trails." />
            </div>
          </div>
        </figure>
      </section>

      <section id="simulation" class="scroll-mt-20 space-y-4" aria-labelledby="simulation-title">
        <h2 id="simulation-title">{{ copy.demo.title }}</h2>
        <p>{{ copy.demo.intro }}</p>
        <figure class="mt-5">
          <iframe
            ref="demoFrame"
            :src="demoUrl"
            title="Interactive Kolmi Explore demo"
            class="h-[34rem] w-full rounded-2xl border border-border sm:h-[39rem]"
            loading="lazy"
            allowfullscreen
          />
          <figcaption class="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-fg-muted">
            <span>{{ copy.demo.caption }}</span>
            <Button :href="demoUrl" target="_blank" rel="noopener" variant="ghost" size="sm" :icon="Expand" @click="openFullScreen">
              Open full screen
            </Button>
          </figcaption>
        </figure>
      </section>

      <section class="space-y-5" aria-labelledby="how-title">
        <h2 id="how-title">How a page takes shape</h2>
        <p>The orchestrator makes a brief from your topic, trail and latest gesture. The page can start streaming while research is still running.</p>
        <Diagram label="How Explore builds a page">
          <ol class="pipeline">
            <li><Search aria-hidden="true" /><div><strong>Topic, trail and gesture</strong><span>What you’re exploring and where you are in it.</span></div></li>
            <li>
              <Network aria-hidden="true" />
              <div>
                <strong>Orchestrator</strong>
                <div class="pipeline-branches">
                  <div><strong>Quick plan</strong><span>Writes the brief.</span></div>
                  <div><strong>Monid research, when available</strong><span>Finds and runs tools, then collects source receipts.</span></div>
                </div>
              </div>
            </li>
            <li><BookOpen aria-hidden="true" /><div><strong>Brief and sources</strong><span>Sources can arrive while the page is already taking shape.</span></div></li>
            <li><Layers aria-hidden="true" /><div><strong>UI agent</strong><span>Writes OpenUI Lang using Kolmi’s page components.</span></div></li>
            <li><FileText aria-hidden="true" /><div><strong>Streamed page</strong><span>Pieces appear as they’re ready.</span></div></li>
          </ol>
        </Diagram>
        <p><a href="https://monid.ai">Monid</a> can bring in sources, pictures and real data for charts. Open the sources panel to see where the material came from.</p>
        <ExploreClip class="wide-figure" name="sources" caption="Pictures arrive on the page. The sources panel lists the material behind it." />
      </section>

      <section class="space-y-5" aria-labelledby="gestures-title">
        <h2 id="gestures-title">Change a piece of the page</h2>
        <p>Right-click a piece to see which gestures are available for it.</p>
        <Diagram label="From a piece through a gesture to its result">
          <div class="flex flex-wrap items-center gap-2">
            <DiagramChip :icon="FileText" color="#426d68">Page piece</DiagramChip>
            <ChevronRight class="size-4 text-[#a65b12]" aria-hidden="true" />
            <DiagramChip :icon="MousePointer2" :color="honey">Right-click</DiagramChip>
          </div>
          <ul class="gesture-list">
            <li v-for="gesture in gestures" :key="gesture.label">
              <component :is="gesture.icon" :style="{ color: gesture.color }" aria-hidden="true" />
              <strong>{{ gesture.label }}</strong>
              <ChevronRight class="text-[#a65b12]" aria-hidden="true" />
              <span>{{ gesture.outcome }}</span>
            </li>
          </ul>
        </Diagram>
        <ExploreClip class="wide-figure" name="what-if" caption="What if… changes link direction and rebuilds just the diagram." />
      </section>

      <section class="space-y-5" aria-labelledby="ideas-title">
        <h2 id="ideas-title">Follow an idea</h2>
        <p>Open a linked idea to read about it on its own page. Click a word to look it up in place with <a :href="curio">Curio</a>.</p>
        <div class="wide-figure clip-pair">
          <ExploreClip name="idea" caption="Open Memex from the Hypertext page." />
          <ExploreClip name="word" caption="Look up “trails” without leaving Memex." />
        </div>
      </section>

      <section class="space-y-5" aria-labelledby="map-title">
        <h2 id="map-title">Find your way back</h2>
        <p>The map groups the pages you’ve visited into branches. Open a branch to see its pages and pick one to return to it.</p>
        <ExploreClip class="wide-figure" name="map-walk" caption="Follow the trail back from Associative trails to Hypertext." />
      </section>

      <section class="space-y-5" aria-labelledby="references-title">
        <h2 id="references-title">Where the idea comes from</h2>
        <p>Long before Explore, people were building ways to follow links and return to what they had read.</p>
        <ol class="wide-figure timeline">
          <li v-for="reference in copy.references" :key="reference.year">
            <p class="year">{{ reference.year }}</p>
            <figure>
              <img :src="'/explore-media/history-' + reference.photo.name + '.webp'"
                :alt="reference.photo.alt" :width="reference.photo.width" :height="reference.photo.height"
                loading="lazy" decoding="async" />
              <figcaption class="mt-2 text-xs text-fg-muted">
                <a :href="reference.photo.source">{{ reference.photo.credit }}</a> ·
                <a :href="reference.photo.licenseUrl || reference.photo.source">{{ reference.photo.license }}</a> · Resized and displayed cropped
              </figcaption>
            </figure>
            <h3><a :href="reference.href">{{ reference.title }}</a></h3>
            <p class="text-fg-secondary">{{ reference.text }}</p>
          </li>
        </ol>
        <div class="space-y-3">
          <p class="year">2023</p>
          <h3 class="font-medium">Sensecape and Graphologue</h3>
          <p><a href="https://arxiv.org/abs/2305.11483">Sensecape</a> lets readers move between levels of detail. <a href="https://arxiv.org/abs/2305.11473">Graphologue</a> turns an answer into a diagram you can ask questions about.</p>
          <figure>
            <img class="mx-auto w-full max-w-[26rem]" src="/explore-media/research.svg" width="640" height="230" loading="lazy"
              alt="Sensecape moves between overview, concepts and detail. Graphologue connects concepts, with a follow-up attached to one concept." />
            <figcaption class="mt-2 text-xs text-fg-muted">Two ways to choose where to look next.</figcaption>
          </figure>
          <p class="text-fg-secondary">See also <a href="https://ils.unc.edu/courses/2018_fall/inls509_001/Reading/Marchionini06.pdf">Exploratory Search</a> and Maggie Appleton’s <a href="https://maggieappleton.com/lm-sketchbook/">Language Model Sketchbook</a>.</p>
        </div>
      </section>

      <section class="space-y-4" aria-labelledby="try-title">
        <h2 id="try-title">Try Explore in Kolmi</h2>
        <p>In a Kolmi instance with Explore enabled, open it from the sidebar and enter a topic.</p>
        <Diagram label="Open Explore from Kolmi’s sidebar and enter a topic">
          <ol class="flex flex-wrap items-center gap-2" aria-hidden="true">
            <li><DiagramChip :icon="PanelLeft" color="#426d68">Kolmi sidebar</DiagramChip></li>
            <li class="flex items-center gap-2">
              <ChevronRight class="size-4 text-[#a65b12]" />
              <DiagramChip :icon="Network" :color="honey">Explore</DiagramChip>
            </li>
          </ol>
        </Diagram>
        <Button href="https://github.com/JoseEstevez520/Kolmi/tree/explore/try-local" variant="ghost" size="sm" class="-ml-2">
          Explore branch on GitHub <ChevronRight class="text-[#a65b12]" aria-hidden="true" />
        </Button>
      </section>
    </article>
  </main>
  <ScrollIndicator />
</template>

<style scoped>
iframe:fullscreen {
  width: 100%;
  height: 100%;
  border: 0;
  border-radius: 0;
}

h2 {
  font-size: 1.25rem;
  font-weight: 600;
  line-height: 1.3;
}

.comparison, .clip-pair, .timeline {
  display: grid;
  gap: 1.5rem;
}

.comparison img {
  display: block;
  width: 100%;
  border-bottom: 1px solid var(--color-border);
}

.pipeline {
  display: grid;
  gap: 1.15rem;
}

.pipeline li, .gesture-list li {
  display: grid;
  align-items: start;
  gap: 0.625rem;
}

.pipeline li {
  position: relative;
  grid-template-columns: 1.25rem 1fr;
}

.pipeline li:not(:last-child)::after {
  content: '';
  position: absolute;
  left: 0.47rem;
  top: 1.55rem;
  bottom: -1rem;
  border-left: 1px solid var(--color-border);
}

.pipeline-branches {
  display: grid;
  gap: 0.5rem 1rem;
  margin-top: 0.4rem;
  padding-top: 0.4rem;
  border-top: 1px solid var(--color-border);
}

.pipeline-branches strong {
  font-size: 0.875rem;
  color: #426d68;
}

.pipeline li > svg, .gesture-list li > svg {
  width: 1rem;
  height: 1rem;
  margin-top: 0.25rem;
}

.pipeline li > svg {
  color: #426d68;
}

.pipeline li:nth-child(even) > svg {
  color: #a65b12;
}

.pipeline span {
  display: block;
  color: var(--color-fg-secondary);
}

.gesture-list {
  margin-top: 1rem;
}

.gesture-list li {
  grid-template-columns: 1rem 6rem 0.8rem 1fr;
  padding: 0.45rem 0;
  border-top: 1px solid var(--color-border);
}

.timeline {
  list-style: none;
  padding: 0;
}

.timeline li {
  min-width: 0;
  border-top: 1px solid var(--color-border);
  padding-top: 0.5rem;
}

.year {
  color: #a65b12;
  font-size: 0.875rem;
  font-variant-numeric: tabular-nums;
}

.timeline img {
  display: block;
  width: 100%;
  height: auto;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  object-position: center 35%;
  border-radius: 0.5rem;
  margin-top: 0.5rem;
}

.timeline h3 {
  margin-top: 0.75rem;
  font-weight: 600;
}

@media (min-width: 600px) {
  .comparison, .clip-pair, .timeline, .pipeline-branches {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

a:not([class*="inline-flex"]) {
  text-decoration: underline;
  text-decoration-color: var(--color-fg-muted);
  text-underline-offset: 0.2em;
}
</style>
