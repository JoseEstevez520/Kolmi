<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import { figureData } from './data.js'

// The pom.xml, one part at a time, with a map of where that part sits in the file. The parts, the
// code of each step and the file's names come from the lesson's data.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.pom'))
// steps: [{ code, title, on: [part indexes] }]
const s = computed(() => d.value.steps[props.step])
</script>

<template>
  <div class="grid items-center gap-4 md:grid-cols-[10rem_1fr]">
    <div class="rt-window p-3">
      <div class="mb-2 font-mono text-meta text-fg-muted">{{ d.file }}</div>
      <div class="grid gap-1.5">
        <div v-for="(p, i) in d.parts" :key="p" class="rt-part rt-move !rounded-xl px-3 py-2 text-label font-semibold" :class="s.on.includes(i) ? 'rt-pink rt-lit' : 'rt-grey'">{{ p }}</div>
      </div>
    </div>
    <div :key="step" class="rt-appear min-w-0"><RCode :code="s.code" lang="xml" :title="s.title" /></div>
  </div>
</template>
