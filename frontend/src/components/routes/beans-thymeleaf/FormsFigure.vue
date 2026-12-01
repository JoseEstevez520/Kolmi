<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'

// The places a dependency can be asked for. Its data: { title, steps: [{ code, highlight, note }] }
// (the first step is the one to write: its note is green, the others amber).
const props = defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
const at = computed(() => props.data.steps[props.step])
</script>

<template>
  <div class="mx-auto grid max-w-2xl items-center gap-4 sm:grid-cols-[1.6fr_1fr]">
    <div :key="step" class="rt-appear"><RCode :code="at.code" :title="data.title" :highlight="at.highlight" /></div>
    <div :key="`n-${step}`" class="rt-appear rt-part px-4 py-4 text-center font-semibold" :class="step === 0 ? 'rt-green' : 'rt-amber'">{{ at.note }}</div>
  </div>
</template>
