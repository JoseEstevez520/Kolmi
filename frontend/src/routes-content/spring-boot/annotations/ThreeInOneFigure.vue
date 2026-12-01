<script setup>
import { Layers, ScanSearch, SlidersHorizontal, Wrench } from '@lucide/vue'

// @SpringBootApplication is three marks in one, and the lessons already used two of the three.
defineProps({ step: { type: Number, required: true } })
const parts = [
  { name: '@EnableAutoConfiguration', icon: SlidersHorizontal, color: 'green', does: 'Configura con valores por defecto lo que has añadido.', from: 1 },
  { name: '@ComponentScan', icon: ScanSearch, color: 'cyan', does: 'Recorre el paquete buscando marcas.', from: 2 },
  { name: '@SpringBootConfiguration', icon: Wrench, color: 'violet', does: 'Deja a la clase añadir piezas a Spring.', from: 3 },
]
</script>

<template>
  <div class="grid justify-items-center gap-5">
    <div class="rt-part rt-amber inline-flex items-center gap-2.5 px-5 py-3 font-mono font-semibold" :class="step === 0 ? 'rt-lit' : ''">
      <Layers class="size-6 rt-ink" aria-hidden="true" />@SpringBootApplication
    </div>
    <div class="grid w-full gap-3 sm:grid-cols-3">
      <div
        v-for="p in parts"
        :key="p.name"
        class="rt-part rt-move flex min-h-40 flex-col items-center gap-2 px-3 py-4 text-center"
        :class="[`rt-${p.color}`, step < p.from ? 'rt-gone' : step === p.from ? 'rt-lit' : step > p.from ? '' : '']"
      >
        <component :is="p.icon" class="size-8 rt-ink" aria-hidden="true" />
        <span class="break-all font-mono text-meta font-semibold">{{ p.name }}</span>
        <span class="text-label text-fg-secondary">{{ p.does }}</span>
      </div>
    </div>
  </div>
</template>
