<script setup>
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Check, ChevronDown, ChevronRight, Copy, Plug } from '@lucide/vue'
import { useGate } from './reader.js'
import RText from './RText.vue'

// A long exercise is done outside the page, in the editor, with the person's own agent: the page
// gives the statement and a prompt to paste. The agent gets the starter project from Kolmi over
// the MCP, so the page also leads to where the MCP is connected. In a block with a gate, the
// person marks it done themselves.
const props = defineProps({
  statement: { type: String, required: true },
  todos: { type: Array, default: () => [] },
  prompt: { type: String, required: true },
})
const { t } = useI18n()
const gate = useGate()
const copied = ref(false)
const shown = ref(false)
const copy = () => navigator.clipboard.writeText(props.prompt).then(() => (copied.value = true))
</script>

<template>
  <div data-exercise="long" class="grid gap-3">
    <p class="!mb-0"><RText :text="statement" /></p>
    <ol v-if="todos.length" class="grid gap-2">
      <li v-for="(todo, i) in todos" :key="i" class="flex gap-3 rounded-[14px] bg-bg px-4 py-2.5">
        <span class="grid size-6 flex-none place-items-center rounded-full bg-bg-inset font-mono text-meta">{{ i + 1 }}</span>
        <span><RText :text="todo" /></span>
      </li>
    </ol>
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
      <button
        type="button"
        class="inline-flex items-center gap-2 rounded-xl bg-fg px-4 py-2 text-label font-medium text-bg hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-fg"
        @click="copy"
      >
        <Check v-if="copied" class="size-4" aria-hidden="true" /><Copy v-else class="size-4" aria-hidden="true" />
        {{ copied ? t('routes.reader.copied') : t('routes.reader.copyPrompt') }}
      </button>
      <RouterLink to="/settings" class="inline-flex items-center gap-1.5 text-label font-medium text-fg-secondary hover:text-fg">
        <Plug class="size-4" aria-hidden="true" />{{ t('routes.reader.connectAI') }}<ChevronRight class="size-4" aria-hidden="true" />
      </RouterLink>
      <button type="button" class="ml-auto inline-flex items-center gap-1 text-label text-fg-muted hover:text-fg" :aria-expanded="shown" @click="shown = !shown">
        {{ t('routes.reader.seePrompt') }}<ChevronDown class="size-4 transition-transform" :class="shown ? 'rotate-180' : ''" aria-hidden="true" />
      </button>
    </div>
    <pre v-if="shown" class="max-h-72 overflow-auto whitespace-pre-wrap rounded-[14px] bg-bg px-4 py-3 font-mono text-meta leading-relaxed text-fg">{{ prompt }}</pre>
    <button
      v-if="gate.id && !gate.done"
      type="button"
      class="justify-self-start rounded-xl bg-bg-inset px-4 py-2 text-label font-medium hover:bg-surface-sunk"
      @click="gate.setCount(1)"
    >{{ t('routes.reader.finished') }}</button>
  </div>
</template>
