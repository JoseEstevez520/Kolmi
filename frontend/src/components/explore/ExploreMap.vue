<script setup>
import { computed, onMounted, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, TruncatedText } from 'elastic-ui'
import { exploreIcon } from '../../lib/explore-icons.js'
import { RELATION_LABEL } from '../../lib/explore.js'

// The map of the session: regions of the topic with the views seen so far, ghost nodes for
// near-but-unseen topics, typed edges and the numbered trail. It wraps elastic-ui's SpatialMap
// when the installed library provides it; otherwise it is a quiet jump list of the same views
// and ghosts, built from library parts, grouped by region.
const props = defineProps({
  regions: { type: Array, default: () => [] },
  views: { type: Array, default: () => [] },
  ghosts: { type: Array, default: () => [] },
  currentId: { type: [String, Number], default: null },
  trail: { type: Array, default: () => [] },
})
const emit = defineEmits(['open', 'open-ghost', 'compare'])
const { t } = useI18n()
const spatial = shallowRef(null)

onMounted(async () => {
  try {
    const mod = await import('elastic-ui')
    if (mod.SpatialMap) spatial.value = mod.SpatialMap
  } catch {
    spatial.value = null
  }
})

const ghostId = (ghost) => `ghost:${ghost.title}`

const uniqueGhosts = computed(() => {
  const seen = new Set(props.views.map((view) => String(view.title).toLowerCase()))
  const out = []
  for (const ghost of props.ghosts) {
    const key = String(ghost.title || '').toLowerCase()
    if (!key || seen.has(key) || out.some((one) => String(one.title).toLowerCase() === key)) continue
    out.push(ghost)
  }
  return out
})

const nodes = computed(() => [
  ...props.views.map((view) => ({
    id: view.id,
    title: view.title,
    icon: exploreIcon(view.icon),
    region: view.region,
    x: view.position?.x,
    y: view.position?.y,
    known: Boolean(view.known),
    summary: view.summary,
    ghost: false,
    current: view.id === props.currentId,
  })),
  ...uniqueGhosts.value.map((ghost) => ({
    id: ghostId(ghost),
    title: ghost.title,
    icon: exploreIcon(ghost.icon),
    region: ghost.region,
    ghost: true,
    current: false,
  })),
])

const spatialRegions = computed(() =>
  props.regions.map((region) => ({ ...region, icon: exploreIcon(region.icon) })),
)

const edges = computed(() => {
  const ids = new Set(nodes.value.map((node) => node.id))
  const list = []
  for (const view of props.views) {
    if (view.parent_id && ids.has(view.parent_id) && ids.has(view.id)) {
      list.push({ from: view.parent_id, to: view.id, kind: view.edge || 'related', label: view.edge || '' })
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
  const other = { region: { id: '_', title: t('explore.map.other'), icon: 'lightbulb' }, views: [], ghosts: [] }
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
    <component
      :is="spatial"
      v-if="spatial"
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
        <div class="flex size-full flex-col gap-1 p-3">
          <span class="text-ui text-fg-secondary">{{ node.summary || node.region }}</span>
        </div>
      </template>
    </component>

    <div v-else class="h-full overflow-y-auto px-4 pt-16 pb-44 sm:px-8">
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
  </div>
</template>
