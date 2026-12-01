<script setup>
import { Box } from '@lucide/vue'

// A few marks side by side, each with the role it tells and the colour of its concept.
defineProps({ items: { type: Array, required: true } }) // [{ mark, who, color }]
</script>

<template>
  <div class="mt-5 grid gap-3 sm:grid-cols-2">
    <div v-for="(r, i) in items" :key="r.mark" class="rt-part rt-appear flex items-center gap-3 px-4 py-3" :class="`rt-${r.color}`" :style="{ animationDelay: `${i * 0.12}s` }">
      <Box class="size-6 flex-none rt-ink" aria-hidden="true" />
      <span class="font-mono font-semibold">{{ r.mark }}</span>
      <span class="ml-auto text-right text-label text-fg-secondary">{{ r.who }}</span>
    </div>
  </div>
</template>
