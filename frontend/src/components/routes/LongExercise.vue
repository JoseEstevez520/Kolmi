<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, Copy } from '@lucide/vue'
import { useGate } from './reader.js'

// A long exercise is done outside the page, in the editor, with the person's own agent: the page
// gives the statement and a prompt to paste. It is marked done by the person for now.
const props = defineProps({
  statement: { type: String, required: true },
  prompt: { type: String, required: true },
})
const { t } = useI18n()
const gate = useGate()
const copied = ref(false)
const copy = () => navigator.clipboard.writeText(props.prompt).then(() => (copied.value = true))
</script>

<template>
  <div class="grid gap-3">
    <p class="!mb-0">{{ statement }}</p>
    <div class="flex flex-wrap items-center gap-3">
      <button
        type="button"
        class="inline-flex items-center gap-2 rounded-xl bg-bg-inset px-4 py-2 text-label font-medium hover:bg-surface-sunk focus-visible:outline-2 focus-visible:outline-fg"
        @click="copy"
      >
        <Check v-if="copied" class="size-4 text-success" aria-hidden="true" /><Copy v-else class="size-4" aria-hidden="true" />
        {{ copied ? t('routes.reader.copied') : t('routes.reader.copyPrompt') }}
      </button>
      <span class="text-label text-fg-muted">{{ t('routes.reader.promptHelp') }}</span>
    </div>
    <button
      v-if="!gate.done"
      type="button"
      class="justify-self-start rounded-xl bg-fg px-4 py-2 text-label font-medium text-bg hover:opacity-90"
      @click="gate.setCount(1)"
    >{{ t('routes.reader.finished') }}</button>
  </div>
</template>
