<script setup>
import { Table2 } from '@lucide/vue'
import { cell } from './engine.js'

// The Model as a table: each datum has a name and a value. `lit` names the rows to stand out.
defineProps({
  model: { type: Object, required: true },
  lit: { type: Array, default: () => [] },
  empty: { type: String, default: 'vacío' },
})
</script>

<template>
  <div class="rt-part rt-cyan px-3 py-2.5 text-left">
    <div class="mb-1.5 flex items-center gap-2 text-label font-semibold"><Table2 class="size-4 rt-ink" aria-hidden="true" />Model</div>
    <div class="grid gap-1">
      <div v-for="(v, k) in model" :key="k" class="rt-part rt-cyan rt-move flex items-baseline gap-2 !rounded-lg px-2 py-1 font-mono text-meta" :class="lit.includes(k) && 'rt-lit'">
        <span class="font-semibold">{{ k }}</span><span class="ml-auto min-w-0 truncate text-fg-secondary">{{ cell(v) }}</span>
      </div>
      <div v-if="!Object.keys(model).length" class="px-2 py-1 text-meta italic text-fg-muted">{{ empty }}</div>
    </div>
  </div>
</template>
