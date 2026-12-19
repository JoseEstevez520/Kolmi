<script setup>
import { computed, h, provide, ref, shallowRef, watch } from 'vue'
import { Markdown, SelectionMenu, ToggleGroup, ToggleGroupItem } from 'elastic-ui'
import { EXPLORE_ASK, EXPLORE_SELECTION, EXPLORE_WHAT_IF, loadExploreRenderer } from '../../lib/explore-openui.js'
import ExploreAsk from './ExploreAsk.vue'
import { conceptFromHref, conceptLinkFromTarget, conceptParagraph } from '../../lib/explore-concepts.js'
import { allowedSourceImages } from '../../lib/explore-sources.js'
import { ALLOWED_IMAGES } from '../../lib/openui/context.js'
import { useI18n } from 'vue-i18n'

// One view's OpenUI body. The renderer is loaded on demand, as on a page, and each top-level
// block is wrapped by explore-openui so it can be selected as a piece. A text selection is a
// piece too; SelectionMenu native gives us the range and is cleared at once so the gesture bar
// (owned by the screen) is the only thing shown.
const props = defineProps({
  source: { type: String, default: '' },
  streaming: { type: Boolean, default: false },
  selectedRef: { type: String, default: null },
  known: { type: Boolean, default: false },
  viewId: { type: [String, Number], default: null },
  sources: { type: Array, default: () => [] },
  ask: { type: Object, default: null },
  whatIfControl: { type: Object, default: null },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['select-block', 'select-span', 'concept', 'answer', 'what-if-value'])
const { t } = useI18n()

const openui = shallowRef(null)
const failed = ref(false)
const parseFailed = ref(false)
const menu = ref(null)

const selected = computed(() => props.selectedRef)
provide(EXPLORE_SELECTION, selected)
provide(
  EXPLORE_ASK,
  computed(() => {
    const ask = props.ask
    if (!ask || ask.answered) return null
    return {
      ask,
      render: () =>
        h(ExploreAsk, {
          ask,
          disabled: props.disabled,
          onAnswer: (option) => emit('answer', option),
        }),
    }
  }),
)
provide(
  EXPLORE_WHAT_IF,
  computed(() => {
    const control = props.whatIfControl
    if (!control) return null
    return {
      ref: control.ref,
      render: () => h('div', { class: 'mt-3 flex flex-wrap items-center gap-2' }, [
        h('span', { class: 'text-label text-fg-muted' }, control.label),
        h(ToggleGroup, {
          type: 'single',
          size: 'sm',
          modelValue: control.value,
          disabled: props.disabled,
          'aria-label': control.label,
          'onUpdate:modelValue': (value) => emit('what-if-value', value),
        }, () => control.values.map((value) =>
          h(ToggleGroupItem, { key: value, value }, () => value),
        )),
      ]),
    }
  }),
)
provide(
  ALLOWED_IMAGES,
  computed(() => allowedSourceImages(props.sources)),
)

loadExploreRenderer()
  .then((loaded) => (openui.value = loaded))
  .catch(() => (failed.value = true))

watch(
  () => props.source,
  (now, before) => {
    if (!now || (before && !now.startsWith(before.slice(0, 24)))) parseFailed.value = false
  },
)

function onError(errors) {
  if (errors.some((error) => error.code === 'parse-failed' || error.code === 'parse-exception')) {
    parseFailed.value = true
  }
}

const canRender = computed(() => (openui.value ? openui.value.canRender(props.source) : true))
const asMarkdown = computed(
  () => !props.streaming && Boolean(props.source.trim()) && (failed.value || parseFailed.value || !canRender.value),
)

function onSpan(text, range) {
  menu.value?.clear?.()
  if (!text?.trim()) return
  emit('select-span', { text: text.trim(), range })
}

function conceptPayload(event) {
  const link = conceptLinkFromTarget(event.target)
  if (!link) return null
  const concept = conceptFromHref(link.getAttribute?.('href') ?? link.href ?? '')
  if (!concept) return null
  return { concept, context: conceptParagraph(link), element: link }
}

function onClick(event) {
  const concept = conceptPayload(event)
  if (concept) {
    event.preventDefault()
    emit('concept', concept)
    return
  }
  if (window.getSelection()?.toString().trim()) return
  const target = event.target
  if (!(target instanceof Element)) return
  if (target.closest('button, a, input, textarea, select, summary, [role="button"]')) return
  const block = target.closest('[data-explore-piece]')
  if (!block) {
    emit('select-block', { ref: null, text: '', element: null })
    return
  }
  const ref = block.getAttribute('data-explore-piece')
  const text = (block.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 1600)
  emit('select-block', { ref, text, element: block })
}

function onKeydown(event) {
  if (event.key !== 'Enter' && event.key !== ' ') return
  const concept = conceptPayload(event)
  if (!concept) return
  event.preventDefault()
  emit('concept', concept)
}
</script>

<template>
  <div
    class="explore-body min-w-0"
    :class="known && 'opacity-50'"
    :aria-busy="streaming && !source ? 'true' : undefined"
    @click="onClick"
    @keydown="onKeydown"
  >
    <SelectionMenu ref="menu" native :label="t('explore.gestures.label')" @select="onSpan">
      <Markdown v-if="asMarkdown" :source="source" :html="false" />
      <component
        :is="openui.Renderer"
        v-else-if="openui && source"
        :response="source"
        :library="openui.library"
        :is-streaming="streaming"
        :on-error="onError"
      />
    </SelectionMenu>
  </div>
</template>

<style scoped>
.explore-body :deep(.explore-block) {
  border-radius: var(--radius-md);
  outline: 2px solid transparent;
  outline-offset: 4px;
  cursor: pointer;
  transition: outline-color 160ms var(--ease-soft, ease-out);
}
.explore-body :deep(.explore-block:hover) {
  outline-color: var(--color-border-strong);
}
.explore-body :deep(.explore-block:focus-visible) {
  outline-color: var(--color-accent);
}
.explore-body :deep(.explore-block-selected) {
  outline-color: var(--color-fg-muted);
}
.explore-body :deep(a[href^="concept:"]) {
  color: var(--color-fg);
  text-decoration-line: underline;
  text-decoration-style: dotted;
  text-decoration-color: var(--color-border-strong);
  text-decoration-thickness: 1px;
  text-underline-offset: 0.2em;
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: text-decoration-color 150ms var(--ease-soft, ease-out);
}
.explore-body :deep(a[href^="concept:"]:hover),
.explore-body :deep(a[href^="concept:"]:focus-visible) {
  text-decoration-color: currentColor;
}
.explore-body :deep(a[href^="concept:"]:focus-visible) {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}
@media (prefers-reduced-motion: reduce) {
  .explore-body :deep(.explore-block),
  .explore-body :deep(a[href^="concept:"]) {
    transition: none;
  }
}
</style>
