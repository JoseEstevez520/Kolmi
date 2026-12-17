<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { MindMap } from 'elastic-ui'
import { exploreIcon } from '../../lib/explore-icons.js'
import { RELATION_LABEL, mapEdges } from '../../lib/explore.js'

// The map of the session as an ordered mind map: the topic in the centre, its areas around it,
// the views seen and ghosts as leaves under each area. Relations stay hidden until a leaf is
// selected; clicking an area folds it. The map itself is elastic-ui's MindMap so its tokens,
// wrapping, scrolling and narrow-screen layout are shared with the rest of the library.
const props = defineProps({
  topic: { type: String, default: '' },
  regions: { type: Array, default: () => [] },
  views: { type: Array, default: () => [] },
  ghosts: { type: Array, default: () => [] },
  currentId: { type: [String, Number], default: null },
  trail: { type: Array, default: () => [] },
  links: { type: Array, default: () => [] },
})
const emit = defineEmits(['open', 'open-ghost', 'compare', 'prefetch-ghost', 'prefetch-cancel'])
const { t } = useI18n()

const MAX_GHOSTS = 4

const ghostId = (ghost) => `ghost:${ghost.from ?? ''}:${ghost.title}`

const uniqueGhosts = computed(() => {
  const seen = new Set(props.views.map((view) => String(view.title).toLowerCase()))
  const out = []
  for (const ghost of props.ghosts) {
    const key = String(ghost.title || '').toLowerCase()
    if (!key || seen.has(key) || out.some((one) => String(one.title).toLowerCase() === key)) continue
    out.push(ghost)
    if (out.length >= MAX_GHOSTS) break
  }
  return out
})

const ghostByNodeId = computed(() => new Map(uniqueGhosts.value.map((ghost) => [ghostId(ghost), ghost])))

const areas = computed(() => {
  const groups = props.regions.map((region) => ({ region, nodes: [] }))
  const byId = new Map(groups.map((group) => [group.region.id, group]))
  const other = {
    region: { id: '_', title: t('explore.map.other'), icon: 'lightbulb' },
    nodes: [],
  }
  const trailOf = (id) => {
    const index = props.trail.indexOf(id)
    return index >= 0 ? index + 1 : undefined
  }
  for (const view of props.views) {
    const group = byId.get(view.region) || other
    group.nodes.push({
      id: view.id,
      title: view.title || '',
      icon: exploreIcon(view.icon),
      ghost: false,
      known: Boolean(view.known),
      current: view.id === props.currentId,
      summary: view.summary || '',
      trail: trailOf(view.id),
    })
  }
  for (const ghost of uniqueGhosts.value) {
    const group = byId.get(ghost.region) || other
    group.nodes.push({
      id: ghostId(ghost),
      title: ghost.title || '',
      icon: exploreIcon(ghost.icon),
      ghost: true,
      known: false,
      current: false,
      summary: RELATION_LABEL[ghost.relation] || ghost.relation || t('explore.map.ghost'),
    })
  }
  if (other.nodes.length) groups.push(other)
  return groups.map((group) => ({
    id: group.region.id,
    title: group.region.title || '',
    icon: exploreIcon(group.region.icon),
    nodes: group.nodes,
  }))
})

const relations = computed(() => {
  const ids = new Set(areas.value.flatMap((area) => area.nodes.map((node) => node.id)))
  const list = mapEdges(props.views, props.links).map((edge) => ({
    from: edge.from,
    to: edge.to,
    label: RELATION_LABEL[edge.kind] || edge.label || '',
  }))
  for (const ghost of uniqueGhosts.value) {
    const id = ghostId(ghost)
    if (ghost.from && ids.has(ghost.from) && ids.has(id)) {
      list.push({
        from: ghost.from,
        to: id,
        label: RELATION_LABEL[ghost.relation] || ghost.relation || t('explore.map.ghost'),
      })
    }
  }
  return list.filter((relation) => relation.from !== relation.to && ids.has(relation.from) && ids.has(relation.to))
})

function onOpen(id) {
  if (ghostByNodeId.value.has(id)) emit('open-ghost', ghostByNodeId.value.get(id))
  else emit('open', id)
}

function onCompare(pair) {
  if (Array.isArray(pair) && pair.length >= 2) emit('compare', pair[0], pair[1])
}

// Only ghosts warm a plan; leaving any node cancels it. Touch is ignored by MindMap.
function onHover(id) {
  const ghost = id ? ghostByNodeId.value.get(id) : null
  if (ghost) emit('prefetch-ghost', { ghost })
  else emit('prefetch-cancel')
}
</script>

<template>
  <div class="h-full min-h-0 w-full">
    <MindMap
      :topic="topic"
      :areas="areas"
      :relations="relations"
      :label="t('explore.map.open')"
      :open-label="t('explore.map.openView')"
      @open="onOpen"
      @compare="onCompare"
      @hover="onHover"
    />
  </div>
</template>
