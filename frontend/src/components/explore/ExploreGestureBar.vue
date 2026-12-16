<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, Popover, PopoverAnchor, PopoverContent, Tooltip } from 'elastic-ui'
import { ArrowDown, ArrowLeftRight, ArrowRight, Check, Pencil, SlidersHorizontal } from '@lucide/vue'
import { exploreIcon } from '../../lib/explore-icons.js'

// The gesture bar over a selected piece: deeper, beside, compare with…, what if…, rewrite and
// I know this. Icon buttons with tooltips, anchored to the piece or the text selection. Compare
// turns the same bar into a short list of views already seen.
const props = defineProps({
  open: { type: Boolean, default: false },
  anchor: { type: Object, default: null },
  piece: { type: Object, default: null },
  seenViews: { type: Array, default: () => [] },
  currentId: { type: [String, Number], default: null },
  busy: { type: Boolean, default: false },
})
const emit = defineEmits(['update:open', 'gesture'])
const { t } = useI18n()
const comparing = ref(false)

watch(
  () => props.open,
  (open) => {
    if (!open) comparing.value = false
  },
)
watch(
  () => props.piece,
  () => {
    comparing.value = false
  },
)

const compareChoices = computed(() =>
  props.seenViews.filter((view) => view.id !== props.currentId && !String(view.id).startsWith('cmp:')),
)

const actions = computed(() => [
  { key: 'deeper', icon: ArrowDown, label: t('explore.gestures.deeper') },
  { key: 'beside', icon: ArrowRight, label: t('explore.gestures.beside') },
  { key: 'compare', icon: ArrowLeftRight, label: t('explore.gestures.compare') },
  { key: 'what_if', icon: SlidersHorizontal, label: t('explore.gestures.whatIf') },
  { key: 'rewrite', icon: Pencil, label: t('explore.gestures.rewrite') },
  { key: 'known', icon: Check, label: t('explore.gestures.known') },
])

function pick(gesture) {
  if (props.busy) return
  if (gesture === 'compare') {
    if (!compareChoices.value.length) return
    comparing.value = true
    return
  }
  emit('update:open', false)
  emit('gesture', { gesture })
}

function compareWith(view) {
  if (props.busy) return
  emit('update:open', false)
  emit('gesture', { gesture: 'compare', compare_with: view.id })
}
</script>

<template>
  <Popover :open="open" @update:open="(value) => emit('update:open', value)">
    <PopoverAnchor v-if="anchor" :reference="anchor" />
    <PopoverContent
      side="top"
      align="center"
      :side-offset="10"
      :style="{ '--popover-width': comparing ? '15rem' : 'auto' }"
      class="explore-gesture p-1.5"
      @open-auto-focus.prevent
      @close-auto-focus.prevent
      @pointer-down-outside="emit('update:open', false)"
    >
      <div v-if="!comparing" class="flex flex-wrap items-center gap-0.5" role="toolbar" :aria-label="t('explore.gestures.label')">
        <template v-for="(action, index) in actions" :key="action.key">
          <span v-if="index === 5" class="mx-1 h-5 w-px self-center bg-border" aria-hidden="true" />
          <Tooltip :content="action.label">
            <Button
              variant="ghost"
              size="icon"
              class="size-9"
              :icon="action.icon"
              :disabled="busy || (action.key === 'compare' && compareChoices.length === 0)"
              :aria-label="action.label"
              :title="action.label"
              @click="pick(action.key)"
            />
          </Tooltip>
        </template>
      </div>
      <div v-else class="flex max-h-72 flex-col gap-0.5 overflow-y-auto">
        <Button
          v-for="view in compareChoices"
          :key="view.id"
          variant="ghost"
          size="sm"
          :icon="exploreIcon(view.icon)"
          class="w-full justify-start font-normal"
          @click="compareWith(view)"
        >
          <span class="min-w-0 truncate">{{ view.title }}</span>
        </Button>
      </div>
    </PopoverContent>
  </Popover>
</template>
