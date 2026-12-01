<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import RTerminal from '../RTerminal.vue'

// The ways asking for a bean goes wrong, with Spring's own words, and the ways out. Its data:
// { steps: [{ code, highlight, title, lines: [terminal lines] }], terminal (the terminal's title) }
const props = defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
const at = computed(() => props.data.steps[props.step])
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-3">
    <div :key="step" class="rt-appear"><RCode :code="at.code" :title="at.title" :highlight="at.highlight" /></div>
    <RTerminal :key="`t-${step}`" :lines="at.lines" :rows="4" :title="data.terminal" />
  </div>
</template>
