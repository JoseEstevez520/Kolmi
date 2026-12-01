<script setup>
import { ChromeLogo } from './logos.js'

// A browser window, drawn: the address bar and what the page shows.
defineProps({
  url: { type: String, default: '' },
  lit: { type: Boolean, default: false },
})
</script>

<template>
  <figure class="rt-window w-full text-left transition-shadow" :class="lit ? 'ring-2 ring-[var(--c)]' : ''">
    <figcaption>
      <ChromeLogo class="size-4 flex-none" />
      <span class="min-w-0 flex-1 truncate rounded-full bg-bg px-3 py-1 font-mono text-meta text-fg">
        <slot name="url">{{ url || ' ' }}</slot>
      </span>
    </figcaption>
    <div class="mx-1.5 mb-1.5 rounded-[12px] bg-bg p-3"><slot /></div>
  </figure>
</template>
