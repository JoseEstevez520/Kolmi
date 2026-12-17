<script setup>
import { computed, h, nextTick, onBeforeUnmount, provide, ref, shallowRef, watch } from 'vue'
import { Markdown, SelectionMenu } from 'elastic-ui'
import { EXPLORE_ASK, loadExploreRenderer } from '../../lib/explore-openui.js'
import {
  EXPLORE_BUILDING,
  EXPLORE_BUSY,
  EXPLORE_PARTS,
  EXPLORE_PICK,
  EXPLORE_SELECTION,
  ALLOWED_IMAGES,
} from '../../lib/openui/context.js'
import ExploreAsk from './ExploreAsk.vue'
import {
  conceptFromHref,
  conceptLinkFromTarget,
  conceptParagraph,
  wordAtPoint,
} from '../../lib/explore-concepts.js'
import { allowedSourceImages } from '../../lib/explore-sources.js'
import { blockOf, makePiece, pieceFromElement, pieceFromRange } from '../../lib/explore-pieces.js'
import { useI18n } from 'vue-i18n'

// One view's OpenUI body. The renderer is loaded on demand, as on a page, and each top-level
// block is wrapped by explore-openui so it can be selected as a piece. Inside it, catalogue parts
// (table cells, list items, cards, diagram nodes, chart marks…) carry their own grain so a direct
// click lands exactly on what was clicked. A left click on a word (or, failing that, on a part
// such as a cell or a chart mark) asks the screen for a Curio card about it; so does a text
// selection, whose range SelectionMenu native gives us and which is cleared at once. Everything
// else is the screen's right-click menu.
const props = defineProps({
  source: { type: String, default: '' },
  streaming: { type: Boolean, default: false },
  selectedPiece: { type: Object, default: null },
  busyPiece: { type: Object, default: null },
  known: { type: Boolean, default: false },
  viewId: { type: [String, Number], default: null },
  sources: { type: Array, default: () => [] },
  ask: { type: Object, default: null },
  disabled: { type: Boolean, default: false },
  building: { type: Boolean, default: false },
})
const emit = defineEmits(['select-piece', 'select-span', 'curio', 'answer'])
const { t } = useI18n()

const openui = shallowRef(null)
const failed = ref(false)
const parseFailed = ref(false)
const menu = ref(null)
const rootEl = ref(null)
let markedEls = []

// Markdown list items, paragraphs and terminal rows are plain DOM inside the rendered engine, not
// catalogue components that can receive a reactive attribute, so their selected state is applied
// directly after each render. Everything else carries `data-explore-selected` from its renderer.
let markedBusyEls = []
function clearMarked() {
  for (const el of markedEls) el.removeAttribute('data-explore-selected')
  for (const el of markedBusyEls) {
    el.removeAttribute('data-explore-busy')
    el.removeAttribute('aria-busy')
  }
  markedEls = []
  markedBusyEls = []
}
function attrValue(value) {
  return String(value ?? '').replace(/["\\]/g, '\\$&')
}
function domTargets(piece) {
  if (!piece || !rootEl.value) return []
  const grain = piece.grain || ''
  if (!['list-item', 'paragraph', 'entry', 'event'].includes(grain)) return []
  const block = rootEl.value.querySelector(`[data-explore-piece="${attrValue(piece.ref)}"]`)
  if (!block) return []
  if (grain === 'entry') {
    const index = String(piece.locator || '').replace(/^entry:/, '')
    return Array.from(block.querySelectorAll(`[data-terminal-entry="${attrValue(index)}"]`))
  }
  if (grain === 'event') {
    const key = String(piece.locator || '').replace(/^agent:/, '')
    return Array.from(block.querySelectorAll(`[data-agent-part="${attrValue(key)}"]`))
  }
  const tag = grain === 'list-item' ? 'li' : 'p'
  const index = Number(String(piece.locator || '').split(':').pop() || 0)
  const found = block.querySelectorAll(tag)[index]
  return found ? [found] : []
}
function markDomState(selected, busy) {
  clearMarked()
  markedEls = domTargets(selected)
  for (const el of markedEls) el.setAttribute('data-explore-selected', 'true')
  markedBusyEls = domTargets(busy)
  for (const el of markedBusyEls) {
    el.setAttribute('data-explore-busy', 'true')
    el.setAttribute('aria-busy', 'true')
  }
}

watch(
  [() => props.selectedPiece, () => props.busyPiece, () => props.source],
  async ([piece, busy]) => {
    await nextTick()
    markDomState(piece, busy)
  },
  { immediate: true, flush: 'post' },
)
onBeforeUnmount(clearMarked)

const selected = computed(() => props.selectedPiece)
provide(EXPLORE_PARTS, true)
provide(EXPLORE_BUILDING, computed(() => props.building))
provide(EXPLORE_SELECTION, selected)
provide(EXPLORE_BUSY, computed(() => props.busyPiece))
provide(EXPLORE_PICK, (detail) => {
  const event = detail?.event
  const target = event?.target instanceof Element ? event.target : null
  const block = blockOf(target)
  if (!block) return
  const ref = block.getAttribute('data-explore-piece')
  if (!ref) return
  emit('select-piece', {
    ...makePiece({
      ref,
      kind: 'block',
      grain: detail.kind || 'point',
      locator: detail.locator || '',
      label: detail.label || '',
      text: detail.text || detail.label || '',
      element: target,
    }),
    anchor: target,
  })
})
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

// The writer sometimes closes a concept link in the middle of a word ("[combat](…)ants"): the
// rest of the word belongs inside it.
// A card shows its text as it is, so a link written there is left as its word.
const shown = computed(() =>
  props.source
    .replace(/\[([^\]\n]+)\]\((concept:[a-z0-9-]+)\)(\p{L}+)/gu, '[$1$3]($2)')
    .replace(/^\w+ = Card\(.*$/gm, (line) => line.replace(/\[([^\]\n]+)\]\(concept:[a-z0-9-]+\)/g, '$1')),
)

const canRender = computed(() => (openui.value ? openui.value.canRender(props.source) : true))
const asMarkdown = computed(
  () => !props.streaming && Boolean(props.source.trim()) && (failed.value || parseFailed.value || !canRender.value),
)

function onSpan(text, range) {
  menu.value?.clear?.()
  if (!text?.trim()) return
  emit('select-span', { text: text.trim(), range })
}

// A concept link: the word the person sees opens Curio; the slug only says which concept it is.
function conceptPayload(event) {
  const link = conceptLinkFromTarget(event.target)
  if (!link) return null
  const concept = conceptFromHref(link.getAttribute?.('href') ?? link.href ?? '')
  if (!concept) return null
  const text = (link.textContent || '').replace(/\s+/g, ' ').trim() || concept.replace(/-/g, ' ')
  return { text, concept, context: conceptParagraph(link), anchor: link }
}

const MODIFIED = (event) => event.metaKey || event.ctrlKey || event.shiftKey || event.altKey

function onClick(event) {
  const concept = conceptPayload(event)
  if (concept) {
    event.preventDefault()
    emit('curio', concept)
    return
  }
  // The second click of a double click selects the word; the first already opened its card.
  if (event.detail > 1 || window.getSelection()?.toString().trim()) return
  const target = event.target
  if (!(target instanceof Element)) return
  const block = target.closest('[data-explore-piece]')
  if (!block) {
    emit('select-piece', null)
    return
  }
  // The chart reports its picked mark itself (including a line chart's nearest position).
  if (target.closest('[data-explore-chart]')) return

  const part = target.closest('[data-explore-part]')
  const inPart = part && block.contains(part)
  if (inPart && part.getAttribute('data-explore-part') === 'card') {
    // A card with an outside link is a link: the browser opens it in its own tab. Any other card
    // is a way in, which the screen opens as a new view.
    if (part.tagName === 'A' && /^https?:/.test(part.getAttribute('href') || '')) return
    if (part.tagName === 'A' && !MODIFIED(event)) event.preventDefault()
    const piece = pieceFromElement(part)
    if (piece) emit('select-piece', { ...piece, anchor: part })
    return
  }
  // Real controls and external links keep their own job.
  if (!inPart && target.closest('button, a, input, textarea, select, summary, [role="button"]')) return
  if (MODIFIED(event)) return

  // Any word under the pointer opens Curio on that word.
  const word = wordAtPoint(event.clientX, event.clientY)
  if (word && block.contains(word.range.startContainer)) {
    emit('curio', { text: word.text, context: conceptParagraph(target), anchor: word.range })
    return
  }
  // No word there (a chart label, a diagram node, an icon): the part itself, when it has a name.
  const entry = target.closest('[data-terminal-entry]')
  const piece = pieceFromElement(inPart ? part : target)
  if (piece) emit('select-piece', { ...piece, anchor: inPart ? part : entry || piece.element || block })
}

function onKeydown(event) {
  if (event.key !== 'Enter' && event.key !== ' ') return
  const target = event.target
  if (target instanceof Element) {
    const concept = conceptPayload(event)
    if (concept) {
      event.preventDefault()
      emit('curio', concept)
      return
    }
    const block = target.closest('[data-explore-piece]')
    if (block && target === block) {
      event.preventDefault()
      const piece = pieceFromElement(target)
      if (piece) emit('select-piece', { ...piece, anchor: block })
      return
    }
    const part = target.closest('[data-explore-part]')
    if (part) {
      event.preventDefault()
      const piece = pieceFromElement(part)
      if (piece) emit('select-piece', { ...piece, anchor: part })
    }
  }
}
</script>

<template>
  <div
    ref="rootEl"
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
        :response="shown"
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
/* Blocks settle in as they arrive. */
.explore-body :deep(.explore-block) {
  animation: explore-in 240ms var(--ease-soft, ease-out);
}
@keyframes explore-in {
  from {
    opacity: 0;
    translate: 0 6px;
  }
}
.explore-body :deep([data-explore-part="card"]) {
  cursor: pointer;
}
.explore-body :deep(.explore-block:hover) {
  outline-color: var(--color-border-strong);
}
.explore-body :deep(.explore-block:focus-visible) {
  outline-color: var(--color-accent);
}
.explore-body :deep(.explore-block-selected),
.explore-body :deep([data-explore-selected="true"]) {
  outline-color: var(--color-fg-muted);
}
.explore-body :deep(.explore-block),
.explore-body :deep([data-explore-part]),
.explore-body :deep([data-chart-part]),
.explore-body :deep([data-terminal-entry]) {
  border-radius: var(--radius-md);
}
.explore-body :deep([data-explore-selected="true"]),
.explore-body :deep([data-picked="true"]) {
  outline: 2px solid var(--color-fg-muted);
  outline-offset: 3px;
  border-radius: var(--radius-md);
}
.explore-body :deep([data-explore-busy="true"]) {
  outline: 2px solid var(--color-accent);
  outline-offset: 3px;
  border-radius: var(--radius-md);
  animation: explore-busy-pulse 1s var(--ease-soft, ease-in-out) infinite;
}
.explore-body :deep([data-explore-selected="true"]),
.explore-body :deep([data-chart-part]),
.explore-body :deep([data-terminal-entry]) {
  cursor: pointer;
}
.explore-body :deep(a[href^="concept:"]) {
  color: var(--color-fg);
  text-decoration-line: underline;
  text-decoration-style: solid;
  text-decoration-color: var(--color-border-strong);
  text-decoration-thickness: 1.5px;
  text-underline-offset: 0.2em;
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: text-decoration-color 150ms var(--ease-soft, ease-out);
}
.explore-body :deep(a[href^="concept:"]::after) {
  content: "↗";
  display: inline-block;
  margin-left: 0.12em;
  font-size: 0.72em;
  line-height: 1;
  color: var(--color-fg-muted);
  text-decoration: none;
}
.explore-body :deep(a[href^="concept:"]:hover),
.explore-body :deep(a[href^="concept:"]:focus-visible) {
  text-decoration-color: currentColor;
}
.explore-body :deep(a[href^="concept:"]:focus-visible) {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}
@keyframes explore-busy-pulse {
  50% {
    outline-color: transparent;
  }
}
@media (prefers-reduced-motion: reduce) {
  .explore-body :deep(.explore-block),
  .explore-body :deep(a[href^="concept:"]),
  .explore-body :deep([data-explore-busy="true"]) {
    transition: none;
    animation: none;
  }
}
</style>
