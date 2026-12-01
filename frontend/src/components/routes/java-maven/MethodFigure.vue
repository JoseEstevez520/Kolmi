<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import RTerminal from '../RTerminal.vue'
import ObjectCard from './ObjectCard.vue'
import { figureData } from './data.js'

// A method runs with the data of the object it is called on; parameters go in, return comes out.
// Each step says which code is on screen, which object and what the terminal writes.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.method'))
// steps: [{ code, title, highlight, card?: 'k' | 'm', terminal?: { title, lines } }]
const s = computed(() => d.value.steps[props.step])
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-4">
    <RCode :code="s.code" :title="s.title" :highlight="s.highlight" />
    <div class="grid min-h-28 grid-cols-2 items-stretch gap-4">
      <ObjectCard
        v-if="s.card"
        :key="s.card"
        class="rt-appear"
        :name="d.cards[s.card].name"
        :color="d.cards[s.card].color"
        :fields="d.cards[s.card].fields"
      />
      <RTerminal v-if="s.terminal" :title="s.terminal.title" :lines="s.terminal.lines" :rows="2" />
    </div>
  </div>
</template>
