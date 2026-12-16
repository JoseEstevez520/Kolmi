<script setup>
import { Sort, SortItem } from 'elastic-ui'
import { useGate, useSolution } from './reader.js'
import { sortSolution } from './solutions.js'
import RText from './RText.vue'

// Each statement goes to one of a few kinds: the library's Sort, where a wrong kind is marked on
// its own button and opens the reason, and the right one settles the statement. The gate counts
// the statements placed and the misses before them.
const props = defineProps({
  items: { type: Array, required: true }, // [{ text, answer, why }]
  choices: { type: Array, required: true }, // [{ id, label, icon?, color? }]
})
const gate = useGate()
useSolution(() => sortSolution(props))
let placed = 0

function onAnswer({ correct }) {
  if (!gate) return
  if (!correct) return gate.wrong()
  placed += 1
  gate.setCount(placed)
}
</script>

<template>
  <div data-exercise="sort">
    <Sort :choices="choices.map((c) => ({ value: c.id, label: c.label }))" @answer="onAnswer">
      <SortItem v-for="(it, i) in items" :key="i" :value="String(i)" :answer="it.answer">
        <RText :text="it.text" />
        <template v-if="it.why" #why><RText :text="it.why" /></template>
      </SortItem>
    </Sort>
  </div>
</template>
