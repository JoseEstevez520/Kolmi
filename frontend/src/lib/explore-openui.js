import { h, inject } from 'vue'
import { Prose } from 'elastic-ui'
import { buildLibrary, ROOT } from './openui/catalog.js'
import { createRenderers } from './openui/library.js'

// Explore's view is an OpenUI Page drawn with the same catalogue as a page of notes, with one
// difference: every top-level block is wrapped so the screen can treat it as a selectable piece.
// The wrapper carries the OpenUI statement name (`data-explore-piece`), and the selected one is
// marked through a provided ref; the renderer never knows more than that.
export const EXPLORE_SELECTION = Symbol('explore-selection')
export const EXPLORE_ASK = Symbol('explore-ask')
export const EXPLORE_WHAT_IF = Symbol('explore-what-if')

const declared = ['props', 'renderNode']

function blockWrapper(node, index, renderNode, selected, ask, whatIf) {
  const ref = node?.statementId || String(index)
  const isSelected = selected?.value === ref
  const attached = ask?.ask && !ask.ask.answered && ask.ask.piece === ref ? ask.render(ref) : null
  const variation = whatIf?.ref === ref ? whatIf.render() : null
  const content = renderNode(node)
  return h(
    'div',
    {
      key: ref,
      'data-explore-piece': ref,
      'data-selected': isSelected ? 'true' : undefined,
      tabindex: 0,
      class: ['explore-block', isSelected && 'explore-block-selected'],
    },
    [content, variation, attached],
  )
}

const Page = {
  name: 'ExplorePage',
  props: declared,
  setup(props) {
    const selected = inject(EXPLORE_SELECTION, null)
    const ask = inject(EXPLORE_ASK, null)
    const whatIf = inject(EXPLORE_WHAT_IF, null)
    return () =>
      h(Prose, null, () => {
        const blocks = Array.isArray(props.props?.blocks) ? props.props.blocks : []
        return blocks.map((node, index) =>
          blockWrapper(node, index, props.renderNode, selected, ask?.value, whatIf?.value),
        )
      })
  },
}

// Untrusted model-written text: raw HTML in its Markdown shows as text, never as elements.
export const exploreLibrary = buildLibrary({ ...createRenderers({ html: false }), Page })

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
