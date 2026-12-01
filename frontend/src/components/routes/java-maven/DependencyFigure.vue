<script setup>
import { computed } from 'vue'
import { Bell, Mail } from '@lucide/vue'
import RCode from '../RCode.vue'
import { figureData } from './data.js'

// One object that needs another: making it inside ties them; receiving it does not. The code at
// each step and the two names come from the lesson's data.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.dependency'))
const s = computed(() => d.value.steps[props.step]) // { code, highlight }
</script>

<template>
  <div class="grid items-center gap-5 md:grid-cols-[1.35fr_1fr]">
    <div class="rt-appear" :key="s.code"><RCode :code="s.code" :highlight="s.highlight" /></div>
    <div class="relative h-52">
      <div class="rt-part rt-violet rt-move absolute left-0 top-0 flex w-full flex-col items-center gap-2 pt-3" :style="{ height: step <= 1 ? '13rem' : '5.5rem' }">
        <span class="flex items-center gap-2 font-semibold"><Bell class="size-6 rt-ink" aria-hidden="true" />{{ d.outer }}</span>
      </div>
      <!-- The mail object: welded inside, or outside and handed over. -->
      <div class="rt-part rt-blue rt-move absolute flex h-20 items-center justify-center gap-2" :class="step === 1 ? 'rt-lit rt-red' : ''" :style="step <= 1 ? { left: '12%', top: '5rem', width: '76%' } : { left: '12%', top: '8rem', width: '76%' }">
        <Mail class="size-6 rt-ink" aria-hidden="true" /><span class="font-semibold">{{ d.inner }}</span>
      </div>
      <span class="rt-move absolute left-1/2 top-[5.6rem] h-[2.3rem] w-0.5 bg-fg" :class="step >= 2 ? '' : 'rt-gone'" />
    </div>
  </div>
</template>
