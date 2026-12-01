<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Check, User, X } from '@lucide/vue'
import RText from '../RText.vue'

// Who asks and what answers, drawn as boxes in columns with a line from each one to the one it uses.
// A box is a person's request (with what it got back) or an object (with what it keeps). The lines are
// measured from the boxes once they are on screen, so the boxes can be any height.
const props = defineProps({
  // [{ id, col, kind: 'request'|'object'|'bean'|'note', title, sub?, color, tag?, fields?: [{ k, v, lit? }],
  //    reply?, tone?: 'good'|'bad', state?: 'dim'|'gone'|'lit', mark?: 'good'|'bad' }]
  nodes: { type: Array, required: true },
  links: { type: Array, default: () => [] }, // [{ from, to, color?, dim?, label? }]
  heads: { type: Array, default: () => [] }, // a caption over each column
})
const root = ref(null)
const els = {}
const size = ref({ w: 0, h: 0 })
const paths = ref([])
let observer

const columns = () => Array.from({ length: Math.max(0, ...props.nodes.map((n) => n.col)) + 1 }, (_, c) => props.nodes.filter((n) => n.col === c))

function measure() {
  const box = root.value?.getBoundingClientRect()
  if (!box) return
  size.value = { w: box.width, h: box.height }
  paths.value = props.links
    .map((l) => {
      const a = els[l.from]?.getBoundingClientRect()
      const b = els[l.to]?.getBoundingClientRect()
      if (!a || !b) return null
      const x1 = a.right - box.left
      const y1 = a.top + a.height / 2 - box.top
      const x2 = b.left - box.left
      const y2 = b.top + b.height / 2 - box.top
      const mid = (x1 + x2) / 2
      return { ...l, d: `M${x1},${y1} C${mid},${y1} ${mid},${y2} ${x2 - 1},${y2}`, head: `M${x2},${y2} L${x2 - 9},${y2 - 5} L${x2 - 9},${y2 + 5} Z`, mx: mid, my: (y1 + y2) / 2 }
    })
    .filter(Boolean)
}
const later = () => nextTick(measure)
onMounted(() => {
  later()
  observer = new ResizeObserver(measure)
  observer.observe(root.value)
})
onBeforeUnmount(() => observer?.disconnect())
watch(() => [props.nodes, props.links], later, { deep: true })
const tint = (n) => `rt-${n.color || 'grey'}`
</script>

<template>
  <div ref="root" class="relative flex w-full items-stretch justify-center gap-x-10 sm:gap-x-14" data-graph>
    <svg class="pointer-events-none absolute inset-0" :width="size.w" :height="size.h" aria-hidden="true">
      <g v-for="(p, i) in paths" :key="i" :class="`rt-${p.color || 'grey'} rt-ink`" :opacity="p.dim ? 0.35 : 1">
        <path :d="p.d" fill="none" stroke="currentColor" stroke-width="2" :stroke-dasharray="p.dim ? '5 5' : ''" stroke-linecap="round" />
        <path :d="p.head" fill="currentColor" />
        <text v-if="p.label" :x="p.mx" :y="p.my - 7" text-anchor="middle" class="fill-fg-secondary text-[11px]" style="font-family: inherit">{{ p.label }}</text>
      </g>
    </svg>
    <div v-for="(col, c) in columns()" :key="c" class="relative z-10 flex min-w-0 flex-1 flex-col justify-center gap-2.5" :class="col.some((n) => n.kind === 'note') ? 'max-w-[24rem]' : 'max-w-[15rem]'" :data-col="c">
      <div v-if="heads[c]" class="text-center text-meta text-fg-muted">{{ heads[c] }}</div>
      <div
        v-for="n in col"
        :key="n.id"
        :ref="(el) => (els[n.id] = el)"
        class="sc-in rt-part px-3 py-2 text-left"
        :class="[tint(n), n.state === 'lit' && 'rt-lit', n.state === 'dim' && 'opacity-55', n.state === 'gone' && 'opacity-45']"
        :data-node="n.id"
      >
        <div class="flex flex-wrap items-center gap-x-1.5 gap-y-0.5">
          <User v-if="n.kind === 'request'" class="size-4 flex-none rt-ink" aria-hidden="true" />
          <Check v-else-if="n.mark === 'good'" class="size-4 flex-none text-success" aria-hidden="true" />
          <X v-else-if="n.mark === 'bad'" class="size-4 flex-none text-danger" aria-hidden="true" />
          <span class="min-w-0 text-label font-semibold" :class="n.kind !== 'request' && n.kind !== 'note' && 'font-mono'"><RText :text="n.title" /></span>
          <span v-if="n.tag" class="ml-auto flex-none rounded-full bg-bg px-2 py-px text-meta font-medium rt-ink">{{ n.tag }}</span>
        </div>
        <div v-if="n.sub" class="mt-0.5 text-meta text-fg-secondary" :class="n.kind === 'request' && 'font-mono'"><RText :text="n.sub" /></div>
        <div v-if="n.fields?.length" class="mt-1.5 grid gap-1">
          <div v-for="f in n.fields" :key="f.k" class="flex items-baseline justify-between gap-2 rounded-lg bg-bg px-2 py-1 font-mono text-meta" :class="f.lit && 'rt-lit'">
            <span class="text-fg-secondary">{{ f.k }}</span><span :key="f.v" class="font-bold">{{ f.v }}</span>
          </div>
        </div>
        <div v-if="n.reply" class="mt-1.5 rounded-lg px-2 py-1 font-mono text-meta font-semibold" :class="n.tone === 'bad' ? 'bg-danger/15 text-danger' : n.tone === 'good' ? 'bg-success/15 text-success' : 'bg-bg'">{{ n.reply }}</div>
        <div v-if="n.state === 'gone'" class="mt-1 text-meta text-fg-muted">{{ n.goneText }}</div>
      </div>
    </div>
  </div>
</template>

<style>
@keyframes sc-in { from { opacity: 0; } to { opacity: 1; } }
.sc-in { animation: sc-in .3s both; }
@media (prefers-reduced-motion: reduce) { .sc-in { animation: none; } }
</style>
