<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import ObjectCard from './ObjectCard.vue'
import { figureData } from './data.js'

// Each «new» makes an object of its own; the dot reaches into one of them. The program at each step
// and what each object holds come from the lesson's data.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.object'))
// [{ name, type, color, from, fields: [{ name, values: [per step], changed: [steps] }] }]
const cards = computed(() =>
  (d.value.cards || []).map((c) => ({
    ...c,
    fields: c.fields.map((f) => ({ name: f.name, value: f.values[props.step] ?? '', changed: (f.changed || []).includes(props.step) })),
  })),
)
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-4">
    <div class="h-44">
      <RCode :code="d.programs[step].join('\n')" :highlight="d.marked[step]" />
    </div>
    <div class="grid h-28 grid-cols-2 gap-4">
      <ObjectCard v-for="c in cards" :key="c.name" :name="c.name" :type="c.type" :color="c.color" :fields="c.fields" class="rt-move" :class="step >= c.from ? '' : 'rt-gone'" />
    </div>
  </div>
</template>
