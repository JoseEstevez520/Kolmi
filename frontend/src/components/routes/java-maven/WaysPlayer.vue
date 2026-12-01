<script setup>
import { ref } from 'vue'
import RTerminal from '../RTerminal.vue'

// Ways of starting something, to try one and the other. The ways and what each writes come from the
// lesson's data.
const props = defineProps({
  ways: { type: Array, required: true }, // [{ id, label, lines: [{ text, kind? }] }]
  group: { type: String, default: '' }, // aria label of the buttons
  title: { type: String, default: 'Terminal' },
  rows: { type: Number, default: 4 },
})
const way = ref(props.ways[0])
</script>

<template>
  <div class="mx-auto grid max-w-xl gap-3">
    <div class="flex justify-center gap-2" role="group" :aria-label="group">
      <button
        v-for="w in ways"
        :key="w.id"
        type="button"
        class="rounded-xl px-4 py-2 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="way.id === w.id ? 'bg-fg text-bg' : 'bg-bg-muted hover:bg-bg-inset'"
        :aria-pressed="way.id === w.id"
        @click="way = w"
      >{{ w.label }}</button>
    </div>
    <RTerminal :key="way.id" :lines="way.lines" :rows="rows" :title="title" />
  </div>
</template>
