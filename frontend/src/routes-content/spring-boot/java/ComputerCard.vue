<script setup>
import { FileCode2, Laptop, Package, SquareTerminal } from '@lucide/vue'
import { JavaLogo } from '../../../components/routes/logos.js'

// A computer of the «will it run?» exercise: its system, what it has and what is typed on it.
defineProps({
  os: { type: String, required: true },
  has: { type: Array, required: true }, // [{ text, kind: 'file' | 'tool' | 'none' }]
  command: { type: String, required: true },
})
const icons = { file: FileCode2, tool: Package, none: Package }
</script>

<template>
  <div class="mb-3 rounded-[16px] bg-bg px-4 py-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="mr-1 inline-flex items-center gap-2 font-semibold"><Laptop class="size-5" aria-hidden="true" />{{ os }}</span>
      <span
        v-for="h in has"
        :key="h.text"
        class="rt-part inline-flex items-center gap-1.5 !rounded-full px-3 py-1 text-label"
        :class="h.kind === 'file' ? 'rt-pink' : h.kind === 'none' ? 'rt-grey line-through opacity-70' : 'rt-cyan'"
      >
        <JavaLogo v-if="h.kind === 'tool'" class="size-4" />
        <component :is="icons[h.kind]" v-else class="size-4 rt-ink" aria-hidden="true" />{{ h.text }}
      </span>
    </div>
    <div class="mt-2.5 flex items-center gap-2 font-mono text-ui"><SquareTerminal class="size-4 text-fg-muted" aria-hidden="true" />{{ command }}</div>
  </div>
</template>
