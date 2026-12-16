<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Badge, Button, Input, TruncatedText } from 'elastic-ui'
import { ArrowRight, Square } from '@lucide/vue'
import { exploreIcon, fallbackIcon } from '../../lib/explore-icons.js'

// The fixed bottom-centre input. Not a chat: it holds one line and, when a piece is selected,
// that piece as a removable chip so what is typed changes only it.
const props = defineProps({
  modelValue: { type: String, default: '' },
  piece: { type: Object, default: null },
  streaming: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue', 'send', 'stop', 'clear-piece'])
const { t } = useI18n()

const text = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})

const placeholder = computed(() =>
  props.piece ? t('explore.composer.change') : t('explore.composer.ask'),
)

const pieceLabel = computed(() => {
  const piece = props.piece
  if (!piece) return ''
  const label = piece.label || piece.text || piece.ref || ''
  return String(label).replace(/\s+/g, ' ').trim()
})

const pieceIcon = computed(() => (props.piece?.icon ? exploreIcon(props.piece.icon) : fallbackIcon))
const canSend = computed(() => props.streaming || text.value.trim().length > 0)

function submit() {
  if (props.streaming) {
    emit('stop')
    return
  }
  const value = text.value.trim()
  if (!value) return
  emit('send', value)
}
</script>

<template>
  <form class="w-full" @submit.prevent="submit">
    <div
      class="flex min-h-13 w-full items-center gap-2 rounded-full bg-surface-raised py-1.5 pr-1.5 pl-4 outline-2 outline-offset-2 outline-transparent transition-[outline-color] focus-within:outline-accent motion-reduce:transition-none"
    >
      <Badge
        v-if="piece"
        variant="soft"
        size="md"
        removable
        :icon="pieceIcon"
        :remove-label="t('explore.composer.removePiece')"
        class="min-w-0 max-w-[45%] shrink"
        @remove="emit('clear-piece')"
      >
        <TruncatedText class="max-w-40">{{ pieceLabel }}</TruncatedText>
      </Badge>
      <Input
        v-model="text"
        bare
        class="min-w-0 flex-1"
        :placeholder="placeholder"
        :aria-label="placeholder"
        autocomplete="off"
        spellcheck="false"
        @keydown.enter.exact.prevent="submit"
      />
      <Button
        :type="streaming ? 'button' : 'submit'"
        variant="ghost"
        size="icon"
        class="ml-auto size-10 shrink-0 rounded-full bg-bg-muted text-fg-secondary hover:bg-bg-inset hover:text-fg"
        :icon="streaming ? Square : ArrowRight"
        :disabled="!canSend"
        :aria-label="streaming ? t('explore.composer.stop') : t('explore.composer.send')"
        :title="streaming ? t('explore.composer.stop') : t('explore.composer.send')"
        @click="streaming ? emit('stop') : undefined"
      />
    </div>
  </form>
</template>
