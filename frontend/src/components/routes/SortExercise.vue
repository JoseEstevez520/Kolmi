<script setup>
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check } from '@lucide/vue'
import { useGate } from './reader.js'
import RText from './RText.vue'

// Each statement goes to one of two sides. A wrong side says so and can say why.
const props = defineProps({
  items: { type: Array, required: true }, // [{ text, answer, why }]
  choices: { type: Array, required: true }, // [{ id, label }]
})
const { t } = useI18n()
const gate = useGate()
const state = reactive(props.items.map(() => ({ ok: false, wrong: false, why: false })))

function pick(i, id) {
  const s = state[i]
  if (s.ok) return
  if (props.items[i].answer === id) {
    s.ok = true
    s.wrong = false
    gate.setCount(state.filter((x) => x.ok).length)
  } else {
    s.wrong = true
    s.why = false
    gate.wrong()
  }
}
const label = (id) => props.choices.find((c) => c.id === id)?.label
</script>

<template>
  <div data-exercise="sort" class="grid gap-2.5">
    <div v-for="(it, i) in items" :key="i" class="rounded-2xl px-4 py-3 transition-colors" :class="state[i].ok ? 'bg-success/15' : state[i].wrong ? 'bg-danger/10' : 'bg-bg'">
      <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <span><RText :text="it.text" /></span>
        <span v-if="state[i].ok" class="inline-flex items-center gap-1.5 text-label font-medium text-success">
          <Check class="size-4" aria-hidden="true" />{{ label(it.answer) }}
        </span>
        <span v-else class="flex gap-2">
          <button
            v-for="c in choices"
            :key="c.id"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-xl bg-bg-muted px-3.5 py-1.5 text-label font-medium hover:bg-bg-inset focus-visible:outline-2 focus-visible:outline-fg"
            @click="pick(i, c.id)"
          ><component :is="c.icon" v-if="c.icon" class="size-4" aria-hidden="true" />{{ c.label }}</button>
        </span>
      </div>
      <div v-if="state[i].wrong && !state[i].ok" class="mt-2 flex flex-wrap items-center gap-2 text-label text-danger">
        {{ t('routes.reader.notThat') }}
        <button type="button" class="text-fg-secondary underline underline-offset-2 hover:text-fg" @click="state[i].why = !state[i].why">{{ t('routes.reader.why') }}</button>
        <span v-if="state[i].why" class="basis-full text-fg-secondary"><RText :text="it.why" /></span>
      </div>
    </div>
  </div>
</template>
