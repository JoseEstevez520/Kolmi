<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check } from '@lucide/vue'
import { shuffle, useGate } from './reader.js'
import RText from './RText.vue'

// Join each word on the left with what it means, on the right. Pick one of each.
const props = defineProps({
  pairs: { type: Array, required: true }, // [{ id, term, desc, why?, icon, color }]
})
const { t } = useI18n()
const gate = useGate()
const right = shuffle(props.pairs)
const selected = ref(null)
const matched = reactive(new Set())
const shaking = ref('')
const message = ref(null)
const why = ref(false)
const done = computed(() => matched.size)

function left(p) {
  if (matched.has(p.id)) return
  message.value = null
  selected.value = p.id
}
function pickRight(p) {
  if (matched.has(p.id) || !selected.value) return
  message.value = null
  if (selected.value === p.id) {
    matched.add(p.id)
    selected.value = null
    gate.setCount(done.value)
  } else {
    const tried = props.pairs.find((x) => x.id === selected.value)
    // It says what the picked word is not, never which word that description belongs to.
    message.value = tried.why || `Vuelve a mirar qué es «${tried.term}»: ese texto describe otra cosa.`
    why.value = false
    shaking.value = p.id
    setTimeout(() => (shaking.value = ''), 320)
    gate.wrong()
  }
}
</script>

<template>
  <div data-exercise="relate">
    <div class="grid gap-x-4 gap-y-2.5 sm:grid-cols-2">
      <div class="grid content-start gap-2.5">
        <button
          v-for="p in pairs"
          :key="p.id"
          type="button"
          :class="`rt-${p.color}`"
          class="flex items-center gap-2.5 rounded-[14px] px-3.5 py-2.5 text-left transition-colors focus-visible:outline-2 focus-visible:outline-fg"
          :style="selected === p.id || matched.has(p.id) ? { background: 'color-mix(in oklab, var(--c) 20%, var(--color-bg))' } : { background: 'var(--color-bg)' }"
          :aria-pressed="selected === p.id"
          @click="left(p)"
        >
          <span class="rt-ink"><component :is="p.icon" class="size-5" aria-hidden="true" /></span>
          <span class="flex-1 font-medium"><RText :text="p.term" /></span>
          <Check v-if="matched.has(p.id)" class="size-4 text-success" aria-hidden="true" />
        </button>
      </div>
      <div class="grid content-start gap-2.5">
        <button
          v-for="p in right"
          :key="p.id"
          type="button"
          class="rounded-[14px] bg-bg px-3.5 py-2.5 text-left transition-colors hover:bg-bg-inset focus-visible:outline-2 focus-visible:outline-fg disabled:opacity-60"
          :class="shaking === p.id ? 'rt-shake' : ''"
          :disabled="matched.has(p.id)"
          @click="pickRight(p)"
        ><RText :text="p.desc" /></button>
      </div>
    </div>
    <div v-if="message" class="mt-3 flex flex-wrap items-center gap-2 text-label text-danger" role="status">
      {{ t('routes.reader.noMatch') }}
      <button type="button" class="text-fg-secondary underline underline-offset-2 hover:text-fg" @click="why = !why">{{ t('routes.reader.why') }}</button>
      <span v-if="why" class="basis-full text-fg-secondary"><RText :text="message" /></span>
    </div>
  </div>
</template>
