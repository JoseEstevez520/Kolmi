<script setup>
import {
  BookOpen, ChevronLeft, ChevronRight, Expand, FileText, Map, MousePointer2,
  Network, PanelLeft, Search,
} from '@lucide/vue'
import { ref } from 'vue'
import { Button, Diagram, DiagramChip, ScrollIndicator, StickyHeader } from 'elastic-ui'
import copy from './copy.en.js'

const demoUrl = '/explore-demo/index.html'
const curio = 'https://curio-landing-phi.vercel.app'
const honey = '#a65b12'
const demoFrame = ref(null)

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
        <p class="question">{{ copy.question }}</p>
        <p>{{ copy.lead }}</p>
        <p class="text-fg-secondary">
          We built Explore for OpenUI’s <a :href="copy.contest">Burn The Chat</a> contest.
        </p>

        <figure class="mt-7">
          <Diagram label="From topic to page, then from a linked idea to the map">
            <ol class="flex flex-wrap items-center gap-x-1 gap-y-2 sm:gap-x-2" aria-hidden="true">
              <li><DiagramChip :icon="Search" :color="honey">Topic</DiagramChip></li>
              <li class="flex items-center gap-1 sm:gap-2">
                <ChevronRight class="size-3 text-[#a65b12] sm:size-4" />
                <DiagramChip :icon="FileText" color="#426d68">Page</DiagramChip>
              </li>
              <li class="flex items-center gap-1 sm:gap-2">
                <ChevronRight class="size-3 text-[#a65b12] sm:size-4" />
                <DiagramChip :icon="MousePointer2" :color="honey">Idea</DiagramChip>
              </li>
              <li class="flex items-center gap-1 sm:gap-2">
                <ChevronRight class="size-3 text-[#a65b12] sm:size-4" />
                <DiagramChip :icon="Map" color="#426d68">Map</DiagramChip>
              </li>
            </ol>
          </Diagram>
        </figure>
      </header>

      <section id="simulation" class="scroll-mt-20 space-y-4" aria-labelledby="simulation-title">
        <h2 id="simulation-title">{{ copy.demo.title }}</h2>
        <p>{{ copy.demo.intro }}</p>
        <figure class="mt-5">
          <iframe
            ref="demoFrame"
            :src="demoUrl"
            title="Interactive Kolmi Explore demo"
            class="h-[34rem] w-full rounded-2xl border border-border sm:h-[39rem]"
            allowfullscreen
          />
          <figcaption class="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm text-fg-muted">
            <span>{{ copy.demo.caption }}</span>
            <Button :href="demoUrl" target="_blank" rel="noopener" variant="ghost" size="sm" :icon="Expand" @click="openFullScreen">
              Open full screen
            </Button>
          </figcaption>
        </figure>
      </section>

      <section class="space-y-7" aria-labelledby="how-title">
        <div class="space-y-3">
          <h2 id="how-title">How it works</h2>
          <p>Kolmi uses OpenUI to assemble a page from its components. Left-click any word to look it up. Right-click to see what you can do with that piece of the page.</p>
          <iframe :src="demoUrl + '?guide=gestures'" title="Explore’s gesture menu and What if selector" loading="lazy"
            class="h-[18.5rem] w-full rounded-xl bg-bg-subtle sm:h-[15rem]" />
        </div>

        <div class="space-y-2">
          <h3 class="flex items-center gap-2 font-medium">
            <Search class="size-4 text-[#a65b12]" aria-hidden="true" />
            <span>Look up a word with <a :href="curio">Curio</a></span>
          </h3>
          <p>Click a word to read its explanation in place. Follow it into its own page when you want to go deeper.</p>
          <iframe :src="demoUrl + '?guide=curio'" title="Look up the word memex" loading="lazy"
            class="h-[11rem] w-full rounded-xl bg-bg-subtle" />
        </div>
        <div class="space-y-2">
          <h3 class="flex items-center gap-2 font-medium">
            <BookOpen class="size-4 text-[#426d68]" aria-hidden="true" /> Check where it came from
          </h3>
          <p>Explore uses <a href="https://monid.ai">Monid</a> to find sources, pictures and real data. Pictures can lead a page, and data can become a chart. Open the receipt to see where the picture came from.</p>
          <iframe :src="demoUrl + '?guide=sources'" title="The first Web server and its source receipt" loading="lazy"
            class="h-[17.5rem] w-full rounded-xl bg-bg-subtle" />
        </div>
        <div class="space-y-2">
          <h3 class="flex items-center gap-2 font-medium">
            <Map class="size-4 text-[#426d68]" aria-hidden="true" /> Find your way back
          </h3>
          <p>The mind map groups visited pages into branches. Open a branch to see its pages, then pick one to return to it.</p>
          <picture class="block">
            <source media="(max-width: 459px)" srcset="/explore-media/hypertext-map-mobile.webp" width="300" height="575" />
            <img
              src="/explore-media/hypertext-map.webp"
              alt="Explore’s mind map connecting the seven pages in the Hypertext demo"
              class="w-full rounded-xl border border-border"
              loading="lazy"
              width="1136"
              height="235"
            />
          </picture>
        </div>
      </section>

      <section class="space-y-4" aria-labelledby="references-title">
        <h2 id="references-title">Where the idea comes from</h2>
        <p>The idea predates the Web. Give readers choices about what to follow, and help them find their way back.</p>
        <ul class="divide-y divide-border">
          <li v-for="reference in copy.references" :key="reference.href" class="grid grid-cols-[2.4rem_minmax(0,1fr)] gap-x-3 py-3.5">
            <span v-if="reference.year" class="pt-1 text-xs tabular-nums text-[#a65b12]" aria-hidden="true">{{ reference.year }}</span>
            <BookOpen v-else class="mt-1 size-4 text-[#426d68]" aria-hidden="true" />
            <div>
              <a :href="reference.href" class="font-medium">{{ reference.title }}</a>
              <p class="mt-1 text-fg-secondary">
                {{ reference.text }}
                <a v-if="reference.extra" :href="reference.extra.href">{{ reference.extra.title }}</a>
              </p>
            </div>
          </li>
        </ul>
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
        <Button href="https://github.com/JoseEstevez520/Kolmi/tree/explore/next" variant="ghost" size="sm" class="-ml-2">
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

.question {
  font-family: Georgia, ui-serif, serif;
  font-style: italic;
  color: var(--color-fg-secondary);
}

a:not([class*="inline-flex"]) {
  text-decoration: underline;
  text-decoration-color: var(--color-fg-muted);
  text-underline-offset: 0.2em;
}
</style>
