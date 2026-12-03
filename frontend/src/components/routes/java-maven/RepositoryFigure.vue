<script setup>
import { computed } from 'vue'
import { Cloud, FolderKanban, HardDrive, Package } from '@lucide/vue'
import { figureData } from './data.js'

// Where a library comes from: your own copy first, the central store only when it is missing. The
// names come from the lesson's data.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.repository'))
</script>

<template>
  <!-- On a phone the boxes share the width: shorter links and smaller words. -->
  <div class="grid grid-cols-[minmax(0,1fr)_0.75rem_minmax(0,1fr)_0.75rem_minmax(0,1fr)] items-center text-[0.8125rem] sm:grid-cols-[minmax(0,1fr)_3rem_minmax(0,1fr)_3rem_minmax(0,1fr)] sm:text-base">
    <div class="rt-part rt-amber flex h-44 min-w-0 flex-col items-center justify-center gap-2 px-1 text-center">
      <FolderKanban class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">{{ step === 3 ? d.other : d.project }}</span>
    </div>
    <span class="h-0.5 bg-fg" />
    <div class="rt-part rt-cyan rt-move flex h-44 min-w-0 flex-col items-center justify-center gap-2 px-1 text-center sm:px-2" :class="step === 0 || step === 3 ? 'rt-lit' : ''">
      <HardDrive class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">{{ d.local }}</span>
      <!-- The path breaks after a slash when its box is narrower than it. -->
      <span class="max-w-full font-mono text-label text-fg-muted [overflow-wrap:anywhere]"><template v-for="(part, i) in String(d.path || '').split('/')" :key="i"><template v-if="i">/<wbr /></template>{{ part }}</template></span>
      <span class="rt-part rt-pink rt-move inline-flex items-center gap-1 !rounded-full px-2.5 py-0.5 text-meta font-semibold" :class="step >= 2 ? '' : 'rt-gone'"><Package class="size-3.5" aria-hidden="true" />{{ d.copy }}</span>
    </div>
    <span class="rt-move h-0.5" :class="step === 1 || step === 2 ? 'bg-fg' : 'bg-bg-inset'" />
    <div class="rt-part rt-blue rt-move flex h-44 min-w-0 flex-col items-center justify-center gap-2 px-1 text-center sm:px-2" :class="[step === 0 && 'rt-faded', step === 3 && 'rt-faded', step === 1 && 'rt-lit']">
      <Cloud class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">{{ d.central }}</span>
      <span class="text-label text-fg-muted">{{ d.internet }}</span>
    </div>
  </div>
</template>
