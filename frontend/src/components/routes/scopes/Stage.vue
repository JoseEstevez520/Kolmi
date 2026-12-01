<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import Graph from './Graph.vue'

// The figure of every scene of the lesson: a step is some code and/or a drawing of who asks and what
// answers. What it shows comes from the scene's `data` (steps: [{ code?, nodes, links, heads? }]).
const props = defineProps({
  step: { type: Number, default: 0 },
  data: { type: Object, required: true },
})
const s = computed(() => props.data.steps[Math.min(props.step, props.data.steps.length - 1)] || {})
</script>

<template>
  <div :key="step" class="grid w-full items-center gap-4" :class="s.code && s.nodes?.length ? 'md:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]' : ''" data-stage>
    <RCode v-if="s.code" :code="s.code.text" :title="s.code.title" :highlight="s.code.highlight || ''" class="rt-small sc-code" />
    <Graph v-if="s.nodes?.length" :nodes="s.nodes" :links="s.links || []" :heads="s.heads || []" />
  </div>
</template>

<style>
.sc-code pre { font-size: 0.75rem; }
</style>
