<script setup>
import { computed } from 'vue'
import RCode from '../RCode.vue'
import RTerminal from '../RTerminal.vue'
import ObjectCard from './ObjectCard.vue'
import { figureData } from './data.js'

// An object born empty, and one that its constructor leaves ready. Each step of the data says the
// code, the object card and the terminal it shows.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.constructor'))
// steps: [{ code, group, title?, highlight?, appear?, card?: { key, name, type, fields }, terminal?: { title?, lines, rows } }]
const s = computed(() => d.value.steps[props.step])
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-4">
    <RCode :key="s.group" :code="s.code" :title="s.title" :highlight="s.highlight" :class="s.appear ? 'rt-appear' : ''" />
    <!-- The room under the code is only kept when something goes in it. -->
    <div class="grid grid-cols-2 gap-4" :class="s.card || s.terminal ? 'min-h-28' : ''">
      <ObjectCard v-if="s.card" :key="s.card.key" :name="s.card.name" :type="s.card.type" :fields="s.card.fields" class="rt-appear" />
      <RTerminal v-if="s.terminal" :title="s.terminal.title" :lines="s.terminal.lines" :rows="s.terminal.rows" />
    </div>
  </div>
</template>
