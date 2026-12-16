import { h, inject } from 'vue'
import { Prose } from 'elastic-ui'
import { buildLibrary, ROOT } from './openui/catalog.js'
import { renderers } from './openui/library.js'

// Explore's view is an OpenUI Page drawn with the same catalogue as a page of notes, with one
// difference: every top-level block is wrapped so the screen can treat it as a selectable piece.
// The wrapper carries the OpenUI statement name (`data-explore-piece`), and the selected one is
// marked through a provided ref; the renderer never knows more than that.
export const EXPLORE_SELECTION = Symbol('explore-selection')

const declared = ['props', 'renderNode']

function blockWrapper(node, index, renderNode, selected) {
  const ref = node?.statementId || String(index)
  const isSelected = selected?.value === ref
  return h(
    'div',
    {
      key: ref,
      'data-explore-piece': ref,
      'data-selected': isSelected ? 'true' : undefined,
      class: ['explore-block', isSelected && 'explore-block-selected'],
    },
    renderNode(node),
  )
}

const Page = {
  name: 'ExplorePage',
  props: declared,
  setup(props) {
    const selected = inject(EXPLORE_SELECTION, null)
    return () =>
      h(Prose, null, () => {
        const blocks = Array.isArray(props.props?.blocks) ? props.props.blocks : []
        return blocks.map((node, index) => blockWrapper(node, index, props.renderNode, selected))
      })
  },
}

export const exploreLibrary = buildLibrary({ ...renderers, Page })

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
