<script setup>
import { SquareTerminal } from '@lucide/vue'

// A terminal window: commands typed and what comes back. Lines appear one after another.
defineProps({
  lines: { type: Array, default: () => [] }, // [{ text, kind: 'cmd' | 'out' | 'ok' | 'err' }]
  title: { type: String, default: 'Terminal' },
  rows: { type: Number, default: 3 },
})
</script>

<template>
  <figure class="rt-window w-full text-left">
    <figcaption><SquareTerminal class="size-4" aria-hidden="true" />{{ title }}</figcaption>
    <div class="px-4 pb-3.5 font-mono text-ui leading-relaxed" :style="{ minHeight: `${rows * 1.65 + 0.9}rem` }" aria-live="polite">
      <div
        v-for="(l, i) in lines"
        :key="`${i}-${l.text}`"
        class="rt-appear whitespace-pre-wrap [overflow-wrap:anywhere]"
        :class="{ 'text-fg': l.kind === 'cmd', 'text-fg-secondary': !l.kind || l.kind === 'out', 'text-success': l.kind === 'ok', 'text-danger': l.kind === 'err' }"
        :style="{ animationDelay: `${i * 0.12}s` }"
      ><span v-if="l.kind === 'cmd'" class="select-none text-fg-muted">$ </span>{{ l.text }}</div>
    </div>
  </figure>
</template>
