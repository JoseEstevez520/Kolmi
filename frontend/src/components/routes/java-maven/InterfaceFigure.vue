<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import { figureData } from './data.js'

// The contract, and a class that signs it. The code at each step comes from the lesson's data.
const props = defineProps({ step: { type: Number, required: true } })
const s = computed(() => figureData('java-maven.interface').steps[props.step]) // { code, highlight }
</script>

<template>
  <div class="mx-auto flex h-64 max-w-2xl items-center">
    <div :key="step" class="rt-appear w-full"><RCode :code="s.code" :highlight="s.highlight" /></div>
  </div>
</template>
