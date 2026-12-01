<script setup>
import { computed } from 'vue'
import { FileCode2, Folder } from '@lucide/vue'
import RCode from '../RCode.vue'
import MiniPage from './MiniPage.vue'
import ModelTable from './ModelTable.vue'
import { toModel } from './models.js'

// The controller fills the Model; Thymeleaf takes it with the template. `step` runs through both
// scenes (0-3 the Model, 4-6 up to the page), so the drawing keeps its places. A scene that starts
// later passes `from`. Its data:
// { code, title, highlights: [per step], model: { name: value } (what it ends up with), at:
//   { a step: the names that are in the table }, lit: { a step: [names] }, template: { code, folder,
//   file }, page: [els], url, first, second, empty: [the table when empty, again] }
const props = defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true }, from: { type: Number, default: 0 } })
const model = toModel(props.data.model)
const at = computed(() => props.step + props.from)
const highlight = computed(() => props.data.highlights[at.value] ?? '')
const rows = computed(() => {
  const names = props.data.rows[Math.min(at.value, 3)] ?? []
  return Object.fromEntries(names.map((k) => [k, model[k]]))
})
const lit = computed(() => props.data.lit[at.value] ?? [])
</script>

<template>
  <div class="grid items-start gap-3 md:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
    <RCode :code="data.code" :title="data.title" :highlight="highlight" class="rt-small" />
    <!-- the Model of this request; a second request starts again from nothing -->
    <div v-if="at === 6" class="grid min-w-0 gap-2">
      <div class="opacity-40"><div class="mb-1 text-meta text-fg-muted">{{ data.first }}</div><ModelTable :model="Object.fromEntries(data.rows[3].map((k) => [k, model[k]]))" :empty="data.emptyWord" /></div>
      <div class="rt-appear"><div class="mb-1 text-meta text-fg-secondary">{{ data.second }}</div><ModelTable :model="{}" :empty="data.emptyAgain" class="rt-lit !rounded-[16px]" /></div>
    </div>
    <ModelTable v-else class="min-w-0" :model="rows" :lit="lit" :empty="data.emptyWord" />
    <!-- below: the template waiting, and then the page it makes -->
    <div v-if="at !== 6" class="min-h-[6.5rem] md:col-span-2">
      <div v-if="at === 5" class="rt-appear mx-auto max-w-sm"><MiniPage :els="data.page" :url="data.url" lit min-h="5rem" /></div>
      <div v-else class="rt-window rt-move mx-auto grid max-w-lg gap-2 p-3 font-mono text-label" :class="at === 4 ? 'ring-2 ring-[var(--c)] rt-amber' : ''">
        <div class="flex items-center gap-2 text-fg-muted"><Folder class="size-4" aria-hidden="true" />{{ data.template.folder }}<FileCode2 class="ml-2 size-4" aria-hidden="true" /><span :class="at === 4 && 'font-semibold text-fg'">{{ data.template.file }}</span></div>
        <RCode :code="data.template.code" lang="thymeleaf" class="rt-small" />
      </div>
    </div>
  </div>
</template>
