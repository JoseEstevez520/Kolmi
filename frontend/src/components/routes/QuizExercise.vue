<script setup>
import { ref } from 'vue'
import { Check, X } from '@lucide/vue'
import { useGate } from './reader.js'
import RText from './RText.vue'

// One question, one good answer. Every option explains itself when it is picked, right or not.
// Keys: A–D or 1–4 pick an option while the focus is inside.
const props = defineProps({
  question: { type: String, required: true },
  options: { type: Array, required: true }, // [{ text, ok, why }]
})
const gate = useGate()
const opened = ref(new Set())
const shaking = ref(-1)

function pick(i) {
  if (opened.value.has(i) || !props.options[i]) return
  opened.value = new Set(opened.value).add(i)
  if (props.options[i].ok) return gate.setCount(1)
  gate.wrong()
  shaking.value = i
  setTimeout(() => (shaking.value = -1), 320)
}
function onKey(e) {
  if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest?.('input, textarea')) return
  const i = 'abcd'.includes(e.key.toLowerCase()) && e.key.length === 1 ? 'abcd'.indexOf(e.key.toLowerCase()) : Number(e.key) - 1
  if (i >= 0 && i < props.options.length) {
    e.preventDefault()
    pick(i)
  }
}
</script>

<template>
  <div data-exercise="quiz" @keydown="onKey">
    <p class="!mb-3 !font-medium"><RText :text="question" /></p>
    <div class="grid gap-2" role="group" :aria-label="question">
      <button
        v-for="(o, i) in options"
        :key="i"
        type="button"
        class="rt-choice block w-full rounded-[14px] px-4 py-3 text-left"
        :class="[!opened.has(i) ? 'bg-bg hover:bg-bg-inset' : o.ok ? 'bg-success/15' : 'bg-danger/10', shaking === i && 'rt-shake']"
        :aria-expanded="opened.has(i)"
        @click="pick(i)"
      >
        <span class="flex items-center gap-3">
          <span class="grid size-6 flex-none place-items-center rounded-full text-label font-semibold" :class="opened.has(i) && o.ok ? 'bg-success text-bg' : 'bg-bg-inset'">{{ 'ABCD'[i] }}</span>
          <span class="flex-1"><RText :text="o.text" /></span>
          <template v-if="opened.has(i)">
            <Check v-if="o.ok" class="size-5 flex-none text-success" aria-label="Correcto" />
            <X v-else class="size-5 flex-none text-danger" aria-label="Incorrecto" />
          </template>
        </span>
        <span v-if="opened.has(i)" class="rt-appear mt-2 block pl-9 text-label text-fg-secondary"><RText :text="o.why" /></span>
      </button>
    </div>
  </div>
</template>
