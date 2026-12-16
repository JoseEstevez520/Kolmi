<script setup>
import { ref } from 'vue'
import { Order } from 'elastic-ui'
import { useGate, useSolution } from './reader.js'
import { orderSolution } from './solutions.js'
import RText from './RText.vue'

// Put the steps in order: the library's Order, shown shuffled and moved by each step's grip (or
// Alt with the arrows). Checking settles the steps in place and marks the rest with the first
// one's reason; once all are in place, the explanation says why that is the order.
const props = defineProps({
  steps: { type: Array, required: true }, // [{ text, why, icon, color }] in the right order
  explanation: { type: String, default: '' },
})
const gate = useGate()
useSolution(() => orderSolution(props))
const values = props.steps.map((_, i) => String(i))
const solved = ref(false)

function onCheck({ right, total }) {
  if (right < total) return gate?.wrong()
  solved.value = true
  gate?.setCount(gate.total)
}
</script>

<template>
  <div data-exercise="order">
    <Order :items="values" @check="onCheck">
      <template #default="{ value }">
        <span class="inline-flex items-start gap-2">
          <span v-if="steps[value].icon" :class="`rt-${steps[value].color} rt-ink mt-1`"><component :is="steps[value].icon" class="size-4" aria-hidden="true" /></span>
          <RText :text="steps[value].text" />
        </span>
      </template>
      <template #why="{ value }"><RText :text="steps[value].why" /></template>
    </Order>
    <p v-if="solved && explanation" class="rt-appear !mt-1 text-label text-fg-secondary"><RText :text="explanation" /></p>
  </div>
</template>
