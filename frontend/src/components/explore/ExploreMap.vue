<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, SpatialMap, TruncatedText } from 'elastic-ui'
import { exploreIcon } from '../../lib/explore-icons.js'
import { RELATION_LABEL } from '../../lib/explore.js'

// The map of the session: regions of the topic with the views seen so far, ghost nodes for
// near-but-unseen topics, typed edges and the numbered trail. On wide screens it is elastic-ui's
// SpatialMap; on narrow screens the same views and ghosts are a quiet list grouped by region.
const props = defineProps({
  regions: { type: Array, default: () => [] },
  views: { type: Array, default: () => [] },
  ghosts: { type: Array, default: () => [] },
  currentId: { type: [String, Number], default: null },
  trail: { type: Array, default: () => [] },
})
const emit = defineEmits(['open', 'open-ghost', 'compare'])
const { t } = useI18n()

const MAX_GHOSTS = 4
const NARROW_QUERY = '(max-width: 719px)'
const narrow = ref(false)
let media = null

function syncMedia(event) {
  narrow.value = event.matches
}

onMounted(() => {
  media = window.matchMedia(NARROW_QUERY)
  narrow.value = media.matches
  media.addEventListener?.('change', syncMedia)
})

onBeforeUnmount(() => {
  media?.removeEventListener?.('change', syncMedia)
})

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

// Positions are kept for the life of the map: a view or ghost that already has coordinates uses
// them, and anything without settles into a deterministic free slot inside its region once. New
// nodes slot in around the old ones, so revisiting the map never reflows what was already seen.
const SLOTS = [
  { x: 0, y: 0 },
  { x: -220, y: -115 },
  { x: 220, y: -115 },
  { x: -220, y: 115 },
  { x: 220, y: 115 },
]
// The region box SpatialMap lays a region out in: 950 x 650 cells, ellipse radii 378 x 207.
const REGION_RX = 378
const REGION_RY = 207
const positions = new Map()
const occupied = new Map()

function hashText(text) {
  let hash = 2166136261
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i)
    hash = Math.imul(hash, 16777619)
  }
  return (hash >>> 0) / 4294967296
}

const regionCenters = computed(() => {
  const list = props.regions
  const cols = Math.max(1, Math.ceil(Math.sqrt(Math.max(1, list.length))))
  const centers = new Map()
  list.forEach((region, index) => {
    const col = index % cols
    const row = Math.floor(index / cols)
    centers.set(region.id, { x: col * 950 + 430, y: row * 650 + 280 })
  })
  return centers
})

function placeNode(id, regionId) {
  const center = regionCenters.value.get(regionId) ?? { x: 0, y: 0 }
  let taken = occupied.get(regionId)
  if (!taken) {
    taken = new Set()
    occupied.set(regionId, taken)
  }
  const start = Math.floor(hashText(String(id)) * SLOTS.length)
  for (let step = 0; step < SLOTS.length; step += 1) {
    const index = (start + step) % SLOTS.length
    if (taken.has(index)) continue
    taken.add(index)
    const slot = SLOTS[index]
    return { x: center.x + slot.x, y: center.y + slot.y }
  }
  const extra = taken.size - SLOTS.length
  taken.add(SLOTS.length + extra)
  const angle = (extra * 137.5 * Math.PI) / 180
  return {
    x: center.x + Math.cos(angle) * 378 * 0.66,
    y: center.y + Math.sin(angle) * 207 * 0.56,
  }
}

function positionFor(node) {
  const cached = positions.get(node.id)
  if (cached) return cached
  let position
  if (Number.isFinite(node.x) && Number.isFinite(node.y)) {
    // Saved positions are offsets in [-1, 1] from the region centre, mapped into the same
    // region box SpatialMap uses so the node stays inside its region.
    const center = regionCenters.value.get(node.region) ?? { x: 0, y: 0 }
    position = { x: center.x + node.x * REGION_RX, y: center.y + node.y * REGION_RY }
  } else {
    position = placeNode(node.id, node.region)
  }
  positions.set(node.id, position)
  return position
}

const nodes = computed(() => [
  ...props.views.map((view) => {
    const base = {
      id: view.id,
      title: view.title,
      icon: exploreIcon(view.icon),
      region: view.region,
      known: Boolean(view.known),
      ghost: false,
      current: view.id === props.currentId,
      summary: view.summary || '',
    }
    return { ...base, ...positionFor({ ...base, x: view.position?.x, y: view.position?.y }) }
  }),
  ...uniqueGhosts.value.map((ghost) => {
    const id = ghostId(ghost)
    const base = {
      id,
      title: ghost.title,
      icon: exploreIcon(ghost.icon),
      region: ghost.region,
      ghost: true,
      current: false,
      summary: RELATION_LABEL[ghost.relation] || ghost.relation || '',
    }
    return { ...base, ...positionFor(base) }
  }),
])

const spatialRegions = computed(() =>
  props.regions.map((region) => ({ ...region, icon: exploreIcon(region.icon) })),
)

const edges = computed(() => {
  const ids = new Set(nodes.value.map((node) => node.id))
  const list = []
  for (const view of props.views) {
    if (view.parent_id && ids.has(view.parent_id) && ids.has(view.id)) {
      const kind = view.edge || 'deeper'
      list.push({ from: view.parent_id, to: view.id, kind, label: kind })
    }
  }
  for (const ghost of uniqueGhosts.value) {
    if (ghost.from && ids.has(ghost.from)) {
      list.push({
        from: ghost.from,
        to: ghostId(ghost),
        kind: 'ghost',
        label: RELATION_LABEL[ghost.relation] || ghost.relation || '',
      })
    }
  }
  return list
})

const ghostByNodeId = computed(() => new Map(uniqueGhosts.value.map((ghost) => [ghostId(ghost), ghost])))

function onOpen(id) {
  if (ghostByNodeId.value.has(id)) emit('open-ghost', ghostByNodeId.value.get(id))
  else emit('open', id)
}

function onOpenGhost(id) {
  const ghost = ghostByNodeId.value.get(id) || uniqueGhosts.value.find((one) => one.title === id)
  if (ghost) emit('open-ghost', ghost)
  else if (id) emit('open', id)
}

function onCompare(ids) {
  if (Array.isArray(ids) && ids.length >= 2) emit('compare', ids[0], ids[1])
}

const regionGroups = computed(() => {
  const groups = props.regions.map((region) => ({ region, views: [], ghosts: [] }))
  const byId = new Map(groups.map((group) => [group.region.id, group]))
  const other = {
    region: { id: '_', title: t('explore.map.other'), icon: 'lightbulb' },
    views: [],
    ghosts: [],
  }
  for (const view of props.views) {
    const group = byId.get(view.region) || other
    group.views.push(view)
  }
  for (const ghost of uniqueGhosts.value) {
    const group = byId.get(ghost.region) || other
    group.ghosts.push(ghost)
  }
  if (other.views.length || other.ghosts.length) groups.push(other)
  return groups.filter((group) => group.views.length || group.ghosts.length)
})
</script>

<template>
  <div class="relative h-full min-h-0 w-full">
    <div v-if="narrow" class="h-full overflow-y-auto px-4 pt-4 pb-44 sm:px-8">
      <div class="mx-auto grid max-w-5xl gap-8 sm:grid-cols-2 xl:grid-cols-3">
        <section v-for="group in regionGroups" :key="group.region.id" class="flex min-w-0 flex-col gap-3">
          <h2 class="m-0 flex items-center gap-2 text-title text-fg">
            <component :is="exploreIcon(group.region.icon)" class="size-5 text-fg-muted" aria-hidden="true" />
            {{ group.region.title }}
          </h2>
          <div class="flex flex-col gap-2">
            <Button
              v-for="view in group.views"
              :key="view.id"
              variant="ghost"
              size="md"
              :icon="exploreIcon(view.icon)"
              :class="[
                'h-auto w-full justify-start gap-2.5 bg-bg-muted px-3 py-2.5 font-normal hover:bg-bg-inset',
                view.id === currentId && 'bg-bg-inset text-fg',
                view.known && 'opacity-50',
              ]"
              :title="view.summary || view.title"
              @click="emit('open', view.id)"
            >
              <TruncatedText class="min-w-0 flex-1 text-left text-label text-fg">{{ view.title }}</TruncatedText>
              <span v-if="trail.includes(view.id)" class="shrink-0 text-meta tabular-nums text-fg-muted">
                {{ trail.indexOf(view.id) + 1 }}
              </span>
            </Button>
            <Button
              v-for="ghost in group.ghosts"
              :key="ghostId(ghost)"
              variant="ghost"
              size="md"
              :icon="exploreIcon(ghost.icon)"
              class="h-auto w-full justify-start gap-2.5 border border-dashed border-border-strong bg-transparent px-3 py-2.5 font-normal text-fg-muted hover:bg-bg-muted hover:text-fg"
              :title="RELATION_LABEL[ghost.relation] || ghost.relation || t('explore.map.ghost')"
              @click="emit('open-ghost', ghost)"
            >
              <TruncatedText class="min-w-0 flex-1 text-left text-label">{{ ghost.title }}</TruncatedText>
            </Button>
          </div>
        </section>
      </div>
    </div>

    <SpatialMap
      v-else
      class="h-full w-full"
      :regions="spatialRegions"
      :nodes="nodes"
      :edges="edges"
      :trail="trail"
      :focus="currentId"
      :label="t('explore.map.open')"
      @open="onOpen"
      @open-ghost="onOpenGhost"
      @compare="onCompare"
    >
      <template #node="{ node }">
        <div class="flex size-full flex-col gap-1 overflow-hidden p-3 pt-8">
          <span class="line-clamp-3 text-ui text-fg-secondary">{{ node.summary }}</span>
        </div>
      </template>
    </SpatialMap>
  </div>
</template>
