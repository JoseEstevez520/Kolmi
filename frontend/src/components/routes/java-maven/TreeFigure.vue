<script setup>
import { computed } from 'vue'
import { File, Folder } from '@lucide/vue'
import RCode from '../RCode.vue'
import { figureData } from './data.js'

// The tree of a project, filling in as each part is told. The tree, the step each row appears at,
// the rows each step talks about and the code beside it come from the lesson's data.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.tree'))
// tree: [{ id, name, depth, kind, born }]; steps: [{ focus: [ids], side?: { title, code, lang? } }]
const s = computed(() => d.value.steps[props.step])
</script>

<template>
  <div class="grid items-center gap-4" :class="s.side ? 'md:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)]' : ''">
    <div class="rt-window mx-auto w-full max-w-sm p-3 font-mono text-label">
      <div
        v-for="n in d.tree"
        :key="n.id"
        class="rt-move flex items-center gap-2 rounded-lg py-[3px] pr-2"
        :class="[props.step < n.born && 'opacity-0', s.focus.includes(n.id) ? 'rt-part rt-amber !rounded-lg font-semibold' : '']"
        :style="{ paddingLeft: `${n.depth * 0.8 + 0.5}rem` }"
      >
        <component :is="n.kind === 'folder' ? Folder : File" class="size-4 flex-none text-fg-muted" aria-hidden="true" />
        <span class="truncate">{{ n.name }}</span>
      </div>
    </div>
    <div v-if="s.side" :key="step" class="rt-appear min-w-0">
      <RCode :code="s.side.code" :lang="s.side.lang || 'java'" :title="s.side.title" class="rt-small" />
    </div>
  </div>
</template>
