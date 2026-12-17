<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, StatusText, Tooltip, TruncatedText } from 'elastic-ui'
import {
  ArrowDown,
  ArrowLeft,
  ArrowLeftRight,
  ArrowRight,
  ArrowUpRight,
  Check,
  Pencil,
  SlidersHorizontal,
  Square,
} from '@lucide/vue'
import { exploreIcon } from '../../lib/explore-icons.js'

// The visible gesture bar that opens next to a selected piece (left click or text selection):
// the same actions as the right-click menu, anchored where the person is looking. While an
// action runs it shows the library's working line and keeps its place; compare switches the bar
// to the other views available in the session.
const props = defineProps({
  piece: { type: Object, default: null },
  gestures: { type: Array, default: () => [] },
  compareChoices: { type: Array, default: () => [] },
  busy: { type: Boolean, default: false },
  busyText: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['gesture', 'stop'])
const { t } = useI18n()

const ICONS = {
  deeper: ArrowDown,
  beside: ArrowRight,
  compare: ArrowLeftRight,
  what_if: SlidersHorizontal,
  rewrite: Pencil,
  known: Check,
}
const LABEL_KEYS = {
  deeper: 'deeper',
  beside: 'beside',
  compare: 'compare',
  what_if: 'whatIf',
  rewrite: 'rewrite',
  known: 'known',
}

const compareOpen = ref(false)
const visible = computed(() =>
  props.gestures.filter((gesture) => gesture !== 'compare' || props.compareChoices.length > 0),
)
const compareLabel = computed(() => t('explore.gestures.compare'))
function label(gesture) {
  return t(`explore.gestures.${LABEL_KEYS[gesture]}`)
}
function choose(gesture) {
  if (props.disabled || props.busy) return
  if (gesture === 'compare') {
    if (!props.compareChoices.length) return
    compareOpen.value = !compareOpen.value
    return
  }
  compareOpen.value = false
  emit('gesture', gesture)
}
function chooseCompare(view) {
  if (props.disabled || props.busy) return
  compareOpen.value = false
  emit('gesture', 'compare', view)
}

watch(
  () => props.piece,
  () => (compareOpen.value = false),
)
</script>

<template>
  <div
    role="toolbar"
    :aria-label="t('explore.gestures.label')"
    class="flex min-w-0 items-center gap-0.5 p-1"
  >
    <template v-if="busy">
      <StatusText :text="busyText || t('explore.gestures.working')" working class="px-2 text-label" />
      <Tooltip :content="t('explore.composer.stop')">
        <Button
          variant="ghost"
          size="icon"
          class="size-8 shrink-0"
          :icon="Square"
          :aria-label="t('explore.composer.stop')"
          :title="t('explore.composer.stop')"
          @click="emit('stop')"
        />
      </Tooltip>
    </template>
    <template v-else-if="compareOpen">
      <Tooltip :content="t('explore.back')">
        <Button
          variant="ghost"
          size="icon"
          class="size-8 shrink-0"
          :icon="ArrowLeft"
          :aria-label="t('explore.back')"
          :title="t('explore.back')"
          @click="compareOpen = false"
        />
      </Tooltip>
      <Button
        v-for="other in compareChoices"
        :key="other.id"
        variant="ghost"
        size="sm"
        class="h-8 max-w-44 justify-start px-2 text-label font-normal"
        :icon="exploreIcon(other.icon)"
        :title="other.title"
        @click="chooseCompare(other)"
      >
        <TruncatedText class="min-w-0">{{ other.title }}</TruncatedText>
      </Button>
    </template>
    <template v-else>
      <Tooltip v-for="gesture in visible" :key="gesture" :content="label(gesture)">
        <Button
          variant="ghost"
          size="icon"
          class="size-8 shrink-0"
          :icon="ICONS[gesture]"
          :disabled="disabled"
          :aria-label="label(gesture)"
          :title="label(gesture)"
          :aria-pressed="gesture === 'compare' && compareOpen ? 'true' : undefined"
          @click="choose(gesture)"
        />
      </Tooltip>
      <Tooltip v-if="piece?.href" :content="t('explore.sources.open', { title: piece.label || '' })">
        <Button
          variant="ghost"
          size="icon"
          class="size-8 shrink-0"
          :icon="ArrowUpRight"
          :href="piece.href"
          target="_blank"
          rel="noopener noreferrer"
          :aria-label="t('explore.sources.open', { title: piece.label || '' })"
          :title="t('explore.sources.open', { title: piece.label || '' })"
        />
      </Tooltip>
    </template>
  </div>
</template>
