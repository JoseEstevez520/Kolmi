<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import { figureData } from './data.js'

// Loose data, and the class that puts together what belongs together. The code, the types and the
// names come from the lesson's data.
defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.class'))
</script>

<template>
  <div class="relative h-80">
    <div class="rt-move absolute inset-0 flex flex-col justify-center gap-4" :class="step === 0 ? '' : 'rt-gone'">
      <RCode :code="d.one" class="mx-auto max-w-md" />
      <div class="grid grid-cols-3 gap-3">
        <div v-for="k in d.kinds" :key="k.type" class="rt-part px-3 py-3 text-center" :class="`rt-${k.color}`">
          <div class="font-mono font-semibold rt-ink">{{ k.type }}</div>
          <div class="text-label text-fg-secondary">{{ k.means }}</div>
        </div>
      </div>
    </div>
    <div class="rt-move absolute inset-0 flex items-center justify-center" :class="step === 1 ? '' : 'rt-gone'">
      <div class="flex max-w-lg flex-wrap justify-center gap-3">
        <span v-for="(v, i) in d.loose" :key="v" class="rt-part rt-grey px-4 py-2.5 font-mono font-semibold" :style="{ transform: `rotate(${[-5, 4, 2, -3, 6, -2][i]}deg) translateY(${[0, 14, -10, 8, -6, 10][i]}px)` }">{{ v }}</span>
      </div>
    </div>
    <div class="rt-move absolute inset-0 flex items-center justify-center" :class="step === 2 ? '' : 'rt-gone'">
      <RCode :code="d.klass" :title="d.title" :highlight="step === 2 ? d.mark : ''" class="max-w-md" />
    </div>
  </div>
</template>
