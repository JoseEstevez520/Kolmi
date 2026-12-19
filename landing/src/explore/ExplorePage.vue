<script setup>
import {
  BookOpen, ChevronLeft, ChevronRight, FileText, GitBranch, Layers, Map,
  MousePointer2, Pencil, Search, Sparkles,
} from '@lucide/vue'
import { Button, Diagram, DiagramChip, ScrollIndicator, StickyHeader } from 'elastic-ui'
import ExploreSimulation from './ExploreSimulation.vue'
import copy from './copy.en.js'

const gestureIcons = [Search, GitBranch, Layers, Sparkles, Pencil, BookOpen]
const honey = '#a65b12'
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

  <main class="px-4 pt-8 pb-16 sm:pt-12">
    <article class="mx-auto max-w-[42rem] space-y-10 text-base leading-relaxed sm:space-y-12">
      <header class="space-y-3">
        <h1 class="text-[1.75rem] font-semibold leading-tight tracking-tight">{{ copy.title }}</h1>
        <p>
          {{ copy.question }}
          We built Explore for OpenUI’s <a :href="copy.contest">Burn The Chat</a> contest to try it out.
        </p>
        <p>{{ copy.lead }}</p>

        <figure class="mt-5">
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
                <DiagramChip :icon="Map" color="#426d68">Trail</DiagramChip>
              </li>
            </ol>
          </Diagram>
          <figcaption class="mt-2 text-xs text-fg-muted">Start anywhere. Each idea you open adds a page to your map.</figcaption>
        </figure>
      </header>

      <section id="simulation" class="scroll-mt-20 space-y-3" aria-labelledby="simulation-title">
        <h2 id="simulation-title">{{ copy.simulation.title }}</h2>
        <p>{{ copy.simulation.intro }}</p>
        <ExploreSimulation />
      </section>

      <section class="space-y-3" aria-labelledby="how-title">
        <h2 id="how-title">How it works</h2>
        <p>
          Kolmi uses OpenUI to put together a page from its own components. A page can include text,
          images and sound. Explore uses <a href="https://monid.ai">Monid</a> to fetch outside material and
          lists the sources it used so you can open them yourself.
        </p>
        <h3 class="font-medium">Work with a piece of the page</h3>
        <p>Right-click a piece or select a span of text to act on it.</p>
        <dl class="space-y-2">
          <div v-for="(gesture, index) in copy.gestures" :key="gesture.label" class="grid grid-cols-[1rem_minmax(0,1fr)] items-baseline gap-x-2">
            <component :is="gestureIcons[index]" class="size-4 translate-y-0.5 text-[#a65b12]" aria-hidden="true" />
            <div>
              <dt class="inline font-medium">{{ gesture.label }}</dt>
              <dd class="ml-2 inline text-fg-secondary">{{ gesture.note }}</dd>
            </div>
          </div>
        </dl>
        <h3 class="pt-2 font-medium">Look up a word with Curio</h3>
        <p>Open an unfamiliar term to read its explanation in place. If you want to keep going, open the idea as its own page.</p>
        <h3 class="pt-2 font-medium">Find your way back</h3>
        <p>The map gathers the pages you’ve visited and the connections between them. Open an earlier page to pick up a lead you left behind.</p>
      </section>

      <section class="space-y-3" aria-labelledby="references-title">
        <h2 id="references-title">Where the idea comes from</h2>
        <p>Explore borrows an old idea from hypertext. Let the reader decide what to follow, and give them a way back to where they started.</p>
        <ul class="space-y-4">
          <li v-for="reference in copy.references" :key="reference.href">
            <a :href="reference.href" class="font-medium">{{ reference.title }}</a>
            <p class="mt-0.5 text-fg-secondary">
              {{ reference.text }}
              <a v-if="reference.extra" :href="reference.extra.href">{{ reference.extra.title }}</a>
            </p>
          </li>
        </ul>
      </section>

      <section class="space-y-3" aria-labelledby="try-title">
        <h2 id="try-title">Try Explore in Kolmi</h2>
        <p>In a Kolmi instance with Explore enabled, open it from the sidebar and enter a topic. For a first trail, try hypertext and see which idea you want to follow.</p>
        <Button href="https://github.com/JoseEstevez520/Kolmi/tree/explore/next" variant="ghost" size="sm" class="-ml-2">
          Explore branch on GitHub <ChevronRight class="text-[#a65b12]" aria-hidden="true" />
        </Button>
      </section>
    </article>
  </main>
  <ScrollIndicator />
</template>

<style scoped>
h2 {
  font-size: 1.25rem;
  font-weight: 600;
  line-height: 1.3;
}

p a,
li > a {
  text-decoration: underline;
  text-decoration-color: var(--color-fg-muted);
  text-underline-offset: 0.2em;
}
</style>
