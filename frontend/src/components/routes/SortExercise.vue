<script setup>
import { reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, X } from '@lucide/vue'
import { useGate } from './reader.js'
import ExFeedback from './ExFeedback.vue'
import RText from './RText.vue'

// Each statement goes to one of a few sides. A wrong side is marked on its own button and can say
// why; the row stays open for another try.
const props = defineProps({
  items: { type: Array, required: true }, // [{ text, answer, why }]
  choices: { type: Array, required: true }, // [{ id, label, icon?, color? }]
})
const { t } = useI18n()
const gate = useGate()
const state = reactive(props.items.map(() => ({ ok: false, tried: [], shake: '' })))

function pick(i, id) {
  const s = state[i]
  if (s.ok || s.tried.includes(id)) return
  if (props.items[i].answer === id) {
    s.ok = true
    gate.setCount(state.filter((x) => x.ok).length)
    return
  }
  s.tried = [...s.tried, id]
  s.shake = id
  setTimeout(() => (s.shake = ''), 320)
  gate.wrong()
}
const choice = (id) => props.choices.find((c) => c.id === id)
</script>

<template>
  <div data-exercise="sort" class="grid gap-2">
    <div
      v-for="(it, i) in items"
      :key="i"
      class="rounded-2xl px-4 py-2.5 transition-colors"
      :class="state[i].ok ? 'bg-success/15' : 'bg-bg'"
    >
      <!-- The choices sit beside the item while both fit; long ones drop below it instead of
           squeezing the item to a word per line. -->
      <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1.5">
        <span class="min-w-0 flex-[1_1_14rem]"><RText :text="it.text" /></span>
        <span v-if="state[i].ok" class="inline-flex items-center gap-1.5 text-label font-medium text-success">
          <Check class="size-4" aria-hidden="true" />{{ choice(it.answer).label }}
        </span>
        <span v-else class="ml-auto flex flex-wrap justify-end gap-1.5">
          <button
            v-for="c in choices"
            :key="c.id"
            type="button"
            class="rt-btn !px-3 !py-1"
            :class="[state[i].tried.includes(c.id) && '!bg-danger/10', state[i].shake === c.id && 'rt-shake']"
            :disabled="state[i].tried.includes(c.id)"
            @click="pick(i, c.id)"
          >
            <X v-if="state[i].tried.includes(c.id)" class="size-4 text-danger" aria-hidden="true" />
            <component :is="c.icon" v-else-if="c.icon" class="size-4" aria-hidden="true" />{{ c.label }}
          </button>
        </span>
      </div>
      <ExFeedback v-if="state[i].tried.length && !state[i].ok" class="!min-h-0 pt-1" kind="bad" :text="t('routes.reader.notThat')" :why="it.why" />
    </div>
  </div>
</template>
