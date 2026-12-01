<script setup>
import { Cloud, FolderKanban, HardDrive, Package } from '@lucide/vue'

// Where a library comes from: your own copy first, the central store only when it is missing.
defineProps({ step: { type: Number, required: true } })
</script>

<template>
  <div class="grid grid-cols-[1fr_3rem_1fr_3rem_1fr] items-center">
    <div class="rt-part rt-amber flex h-44 flex-col items-center justify-center gap-2 text-center">
      <FolderKanban class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">{{ step === 3 ? 'Otro proyecto tuyo' : 'Tu proyecto' }}</span>
    </div>
    <span class="h-0.5 bg-fg" />
    <div class="rt-part rt-cyan rt-move flex h-44 flex-col items-center justify-center gap-2 px-2 text-center" :class="step === 0 || step === 3 ? 'rt-lit' : ''">
      <HardDrive class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">Repositorio local</span>
      <span class="font-mono text-label text-fg-muted">~/.m2</span>
      <span class="rt-part rt-pink rt-move inline-flex items-center gap-1 !rounded-full px-2.5 py-0.5 text-meta font-semibold" :class="step >= 2 ? '' : 'rt-gone'"><Package class="size-3.5" aria-hidden="true" />copia</span>
    </div>
    <span class="rt-move h-0.5" :class="step === 1 || step === 2 ? 'bg-fg' : 'bg-bg-inset'" />
    <div class="rt-part rt-blue rt-move flex h-44 flex-col items-center justify-center gap-2 px-2 text-center" :class="[step === 0 && 'rt-faded', step === 3 && 'rt-faded', step === 1 && 'rt-lit']">
      <Cloud class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">Repositorio central</span>
      <span class="text-label text-fg-muted">en internet</span>
    </div>
  </div>
</template>
