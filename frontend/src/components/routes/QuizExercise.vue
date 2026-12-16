<script setup>
import { Quiz, QuizOption } from 'elastic-ui'
import { useGate, useSolution } from './reader.js'
import { quizSolution } from './solutions.js'
import RText from './RText.vue'

// One question, one good answer: the library's Quiz, which opens each option's reason as it is
// picked. The gate counts the right answer and the misses made before it.
const props = defineProps({
  question: { type: String, required: true },
  options: { type: Array, required: true }, // [{ text, ok, why }]
})
const gate = useGate()
useSolution(() => quizSolution(props))

function onAnswer({ correct, settled }) {
  if (settled || !gate) return
  if (correct) gate.setCount(1)
  else gate.wrong()
}
</script>

<template>
  <div data-exercise="quiz">
    <p class="!mb-3 !font-medium"><RText :text="question" /></p>
    <Quiz :label="question" @answer="onAnswer">
      <QuizOption v-for="(o, i) in options" :key="i" :value="String(i)" :correct="!!o.ok">
        <RText :text="o.text" />
        <template v-if="o.why" #why><RText :text="o.why" /></template>
      </QuizOption>
    </Quiz>
  </div>
</template>
