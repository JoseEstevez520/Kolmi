<script setup>
import { Box } from '@lucide/vue'

// One object, drawn: its variable's name and the value each attribute holds right now.
defineProps({
  name: { type: String, required: true },
  type: { type: String, default: '' },
  fields: { type: Array, default: () => [] }, // [{ name, value, changed }]
  color: { type: String, default: 'cyan' },
})
</script>

<template>
  <div class="rt-part rt-move min-w-0 px-4 py-3" :class="`rt-${color}`">
    <div class="mb-2 flex items-center gap-2">
      <Box class="size-5 flex-none rt-ink" aria-hidden="true" />
      <span class="font-mono font-semibold">{{ name }}</span>
      <span v-if="type" class="ml-auto font-mono text-meta text-fg-muted">{{ type }}</span>
    </div>
    <dl class="grid gap-1 font-mono text-label">
      <div v-for="f in fields" :key="f.name" class="flex justify-between gap-3 rounded-lg bg-bg px-2.5 py-1" :class="f.changed ? 'rt-lit' : ''">
        <dt class="text-fg-muted">{{ f.name }}</dt>
        <dd :key="f.value" class="rt-appear truncate font-semibold">{{ f.value }}</dd>
      </div>
    </dl>
  </div>
</template>
