<script setup>
import { ref } from 'vue'
import { NotebookPen } from '@lucide/vue'
import { Aurora, ChatMessage, ChatProposal } from 'elastic-ui'
import RichText from '../components/RichText.vue'
import { useCopy } from '../i18n.js'

// The chat, shown as the app draws it: a question answered from the notes with its sources, and
// a change the chat proposes as a card to confirm (elastic-ui's ChatProposal, the same part the
// app uses), on the page's own background as the app draws it. The conversation is made up, and
// the card works: Confirm and Cancel move it through its states, with nothing behind it. That is
// why it is an island.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

const state = ref('proposed')

function confirm() {
  state.value = 'working'
  setTimeout(() => (state.value = 'done'), 700)
}
</script>

<template>
  <figure class="chat-box relative m-0 overflow-hidden order-2 lg:order-1" :aria-label="copy.ask.label">
    <Aurora class="absolute inset-0" settled />
    <div class="relative flex flex-col gap-5">
      <ChatMessage role="user">{{ copy.ask.question }}</ChatMessage>
      <div class="flex flex-col gap-1.5">
        <ChatMessage role="assistant"><RichText :text="copy.ask.answer" /></ChatMessage>
        <p class="m-0 text-meta text-fg-faint">{{ copy.ask.sources }}</p>
      </div>
      <ChatMessage role="user">{{ copy.ask.request }}</ChatMessage>
      <ChatMessage role="assistant">
        {{ copy.ask.reply }}
        <template #after>
          <ChatProposal
            :label="state === 'done' ? copy.ask.proposal.done : copy.ask.proposal.label"
            :icon="NotebookPen"
            :args="copy.ask.proposal.args"
            :state="state"
            @confirm="confirm"
            @cancel="state = 'cancelled'"
          >
            {{ copy.ask.proposal.result }}
          </ChatProposal>
        </template>
      </ChatMessage>
    </div>
  </figure>
</template>

<style scoped>
/* The chat's sheet, as AgentReplay draws it: rounded, a soft edge, the aurora behind. */
.chat-box {
  padding: 1.75rem;
  border-radius: 1.75rem;
  border: 1px solid var(--color-border);
}
</style>
