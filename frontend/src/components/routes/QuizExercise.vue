<script setup>
import { ref } from 'vue'
import { Check, X } from '@lucide/vue'
import { useGate } from './reader.js'
import RText from './RText.vue'

// One question, one good answer. Every option explains itself when it is picked, right or not.
const props = defineProps({
  question: { type: String, required: true },
  options: { type: Array, required: true }, // [{ text, ok, why }]
})
const gate = useGate()
const opened = ref(new Set())

function pick(i) {
  if (opened.value.has(i)) return
  opened.value = new Set(opened.value).add(i)
  if (props.options[i].ok) gate.setCount(1)
  else gate.wrong()
}
</script>

<template>
  <div data-exercise="quiz">
    <p class="!mb-3 !font-medium"><RText :text="question" /></p>
    <div class="grid gap-2">
      <button
        v-for="(o, i) in options"
        :key="i"
        type="button"
        class="block w-full rounded-[14px] px-4 py-3 text-left transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="!opened.has(i) ? 'bg-bg hover:bg-bg-inset' : o.ok ? 'bg-success/15' : 'bg-danger/10'"
        :aria-expanded="opened.has(i)"
        @click="pick(i)"
      >
        <span class="flex items-center gap-3">
          <span class="grid size-6 flex-none place-items-center rounded-full text-label font-semibold" :class="opened.has(i) && o.ok ? 'bg-success text-bg' : 'bg-bg-inset'">{{ 'ABCD'[i] }}</span>
          <span class="flex-1"><RText :text="o.text" /></span>
          <template v-if="opened.has(i)">
            <Check v-if="o.ok" class="size-5 text-success" aria-hidden="true" />
            <X v-else class="size-5 text-danger" aria-hidden="true" />
          </template>
        </span>
        <span v-if="opened.has(i)" class="mt-2 block pl-9 text-label text-fg-secondary"><RText :text="o.why" /></span>
      </button>
    </div>
  </div>
</template>
