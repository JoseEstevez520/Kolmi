<script setup>
import { ChromeLogo } from '../logos.js'
import RText from '../RText.vue'
import Pieces from './Pieces.vue'

// The bar of a browser with an address in it: the host, and then the rest in pieces (a coloured piece
// is the one being talked about) or as plain text.
defineProps({
  host: { type: String, default: 'localhost:8080' },
  pieces: { type: Array, default: null },
  text: { type: String, default: '' },
  note: { type: String, default: '' },
  lit: { type: Boolean, default: false },
})
</script>

<template>
  <figure class="rt-window mx-auto w-full max-w-xl text-left transition-shadow" :class="lit && 'rt-blue ring-2 ring-[var(--c)]'">
    <figcaption class="!pb-2.5">
      <ChromeLogo class="size-4 flex-none" />
      <span class="min-w-0 flex-1 truncate rounded-full bg-bg px-3.5 py-1.5 font-mono text-label text-fg"><span class="text-fg-muted">{{ host }}</span><Pieces v-if="pieces" :pieces="pieces" /><template v-else>{{ text }}</template></span>
    </figcaption>
    <p v-if="note" class="!mb-0 px-4 pb-3 text-center text-label text-fg-secondary"><RText :text="note" /></p>
  </figure>
</template>
