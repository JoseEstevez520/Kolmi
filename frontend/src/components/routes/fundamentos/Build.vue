<script setup>
import { computed, ref } from 'vue'
import { Check, PenLine } from '@lucide/vue'
import { logo } from './icons.js'

// The chores of an application, and who does each one with each way of building it. Switch
// between the ways and watch how many stay yours.
const props = defineProps({
  aria: { type: String, default: '' },
  modes: { type: Array, required: true }, // [{ id, label, logo }]
  jobs: { type: Array, required: true }, // [{ text, mine: { [mode id]: true when it is left to you } }]
  mine: { type: String, required: true },
  done: { type: String, required: true },
  summary: { type: Array, required: true }, // [before the number, between the number and the total]
})
const mode = ref(props.modes[0].id)
const left = computed(() => props.jobs.filter((j) => j.mine[mode.value]).length)
</script>

<template>
  <div class="mx-auto mt-5 grid max-w-xl gap-4">
    <div class="mx-auto flex gap-1.5 rounded-full bg-bg-muted p-1" role="group" :aria-label="aria">
      <button
        v-for="m in modes"
        :key="m.id"
        type="button"
        :data-mode="m.id"
        class="inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="mode === m.id ? 'bg-fg text-bg' : 'hover:bg-bg-inset'"
        @click="mode = m.id"
      >
        <component :is="logo(m.logo)" class="size-4" aria-hidden="true" />{{ m.label }}
      </button>
    </div>

    <ul class="grid gap-1.5">
      <li
        v-for="j in jobs"
        :key="j.text"
        class="rt-part rt-move flex items-center gap-3 px-4 py-2.5"
        :class="j.mine[mode] ? 'rt-amber' : 'rt-green'"
      >
        <PenLine v-if="j.mine[mode]" class="size-4 flex-none rt-ink" aria-hidden="true" />
        <Check v-else class="size-4 flex-none rt-ink" aria-hidden="true" />
        <span class="flex-1">{{ j.text }}</span>
        <span class="text-label text-fg-secondary">{{ j.mine[mode] ? mine : done }}</span>
      </li>
    </ul>

    <p class="text-center text-lg" role="status">
      {{ summary[0] }} <b :key="left" class="rt-appear inline-block font-mono text-2xl">{{ left }}</b> {{ summary[1] }} {{ jobs.length }}
    </p>
  </div>
</template>
