import { computed, defineComponent, h, inject, provide } from 'vue'
import { Prose } from 'elastic-ui'
import { buildLibrary, ROOT } from './openui/catalog.js'
import { EXPLORE_BUSY, EXPLORE_PIECE_REF, EXPLORE_SELECTION } from './openui/context.js'
import { createRenderers } from './openui/library.js'
import ExploreNarration from '../components/explore/ExploreNarration.vue'
import ExploreVoices from '../components/explore/ExploreVoices.vue'

// Explore's view is an OpenUI Page drawn with the same catalogue as a page of notes, with one
// difference: every top-level block is wrapped so the screen can treat it as a selectable piece.
// The wrapper carries the OpenUI statement name (`data-explore-piece`), provides it to the
// catalogue renderers so their finer parts can report the same statement, and marks the selected
// one through the provided selection; the renderer never knows more than that.
export const EXPLORE_ASK = Symbol('explore-ask')

const declared = ['props', 'renderNode']

const BlockPiece = defineComponent({
  name: 'ExploreBlock',
  props: { piece: { type: String, required: true } },
  setup(props, { slots }) {
    const selected = inject(EXPLORE_SELECTION, null)
    const busy = inject(EXPLORE_BUSY, null)
    provide(EXPLORE_PIECE_REF, computed(() => props.piece))
    return () => {
      const current = selected?.value
      const isSelected =
        Boolean(current) &&
        current.ref === props.piece &&
        (current.grain || 'block') === 'block' &&
        !current.locator
      const work = busy?.value
      const isBusy =
        Boolean(work) &&
        work.ref === props.piece &&
        (work.grain || 'block') === 'block' &&
        !work.locator
      return h(
        'div',
        {
          'data-explore-piece': props.piece,
          'data-selected': isSelected ? 'true' : undefined,
          'data-explore-busy': isBusy ? 'true' : undefined,
          'aria-busy': isBusy ? 'true' : undefined,
          tabindex: 0,
          class: ['explore-block', isSelected && 'explore-block-selected'],
        },
        slots.default?.(),
      )
    }
  },
})

function blockWrapper(node, index, renderNode, ask) {
  const ref = node?.statementId || String(index)
  const attached = ask?.ask && !ask.ask.answered && ask.ask.piece === ref ? ask.render(ref) : null
  const content = renderNode(node)
  return h(
    BlockPiece,
    { key: ref, piece: ref },
    { default: () => (attached ? [content, attached] : content) },
  )
}

const Page = {
  name: 'ExplorePage',
  props: declared,
  setup(props) {
    const ask = inject(EXPLORE_ASK, null)
    return () =>
      h(Prose, null, () => {
        const blocks = Array.isArray(props.props?.blocks) ? props.props.blocks : []
        return blocks.map((node, index) =>
          blockWrapper(node, index, props.renderNode, ask?.value || null),
        )
      })
  },
}

// The pieces the app builds after a view is written (backend/app/explore/generated.py): they are
// in Explore's library only, so no other page or chat answer can draw them.
const piece = (view) => ({
  props: declared,
  setup: (p) => () => h(view, { item: p.props ?? {} }),
})
const Voices = piece(ExploreVoices)
const Narration = piece(ExploreNarration)
// A quote is read as data by Voices, never drawn on its own.
const Said = { props: declared, setup: () => () => null }

// Untrusted model-written text: raw HTML in its Markdown shows as text, never as elements.
export const exploreLibrary = buildLibrary(
  { ...createRenderers({ html: false }), Page, Voices, Narration, Said },
  { explore: true },
)

let loading = null
export function loadExploreRenderer() {
  loading ??= import('@openuidev/vue-lang')
    .then((lang) => {
      const parser = lang.createParser(exploreLibrary.toJSONSchema(), ROOT)
      const canRender = (source) => {
        if (!source?.trim()) return false
        try {
          return parser.parse(source)?.root?.typeName === ROOT
        } catch {
          return false
        }
      }
      return { Renderer: lang.Renderer, library: exploreLibrary, canRender }
    })
    .catch((error) => {
      loading = null
      throw error
    })
  return loading
}
