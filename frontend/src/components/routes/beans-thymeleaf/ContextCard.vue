<script setup>
import { Package } from '@lucide/vue'

// The classes of a small project and what each carries, for the «will it start?» exercise.
defineProps({
  classes: { type: Array, required: true }, // [{ name, marks: [], asks?: '…' }]
  unmarked: { type: String, default: '' }, // what a class with no mark says
  asksLabel: { type: String, default: '' }, // what comes before what a class asks for
})
</script>

<template>
  <div class="mb-3 grid gap-2 sm:grid-cols-3">
    <div v-for="c in classes" :key="c.name" class="rounded-[14px] bg-bg px-3.5 py-2.5">
      <div class="flex items-center gap-2"><Package class="size-4 flex-none text-fg-muted" aria-hidden="true" /><span class="font-mono text-label font-semibold">{{ c.name }}</span></div>
      <div class="mt-1 grid gap-0.5 font-mono text-meta">
        <span v-for="m in c.marks" :key="m" class="font-semibold rt-ink rt-amber">{{ m }}</span>
        <span v-if="!c.marks.length" class="text-fg-muted">{{ unmarked }}</span>
        <span v-if="c.asks" class="text-fg-secondary">{{ asksLabel }} {{ c.asks }}</span>
      </div>
    </div>
  </div>
</template>
