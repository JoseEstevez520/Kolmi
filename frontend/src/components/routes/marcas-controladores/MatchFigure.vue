<script setup>
import { computed } from 'vue'
import { Server } from '@lucide/vue'

// The route of a request has to be exactly one of the map's, for the method it was made with.
const props = defineProps({ step: { type: Number, required: true } })
const requests = [
  { line: 'GET /oferta', code: '200', text: 'Oferta', hit: true },
  { line: 'GET /Oferta', code: '404', text: 'Las mayúsculas cuentan', hit: false },
  { line: 'GET /oferta/', code: '404', text: 'La barra del final también', hit: false },
  { line: 'POST /oferta', code: '405', text: 'La ruta existe, pero solo para GET', hit: false },
  { line: 'Arrancar la aplicación', code: '✗', text: 'No arranca: la ruta está repetida', hit: false, dup: true },
]
const r = computed(() => requests[props.step])
</script>

<template>
  <div class="grid items-center gap-5 md:grid-cols-[1fr_1.1fr]">
    <div class="grid gap-3">
      <div :key="step" class="rt-appear rt-part rt-blue px-4 py-3">
        <div class="text-meta text-fg-muted">Petición</div>
        <div class="font-mono text-lg font-semibold">{{ r.line }}</div>
      </div>
      <div :key="`r-${step}`" class="rt-appear rt-part px-4 py-3" :class="r.code === '200' ? 'rt-green' : 'rt-red'" style="animation-delay: .35s">
        <div class="text-meta text-fg-muted">Respuesta</div>
        <div class="font-mono"><b class="text-lg">{{ r.code }}</b> · {{ r.text }}</div>
      </div>
    </div>
    <div class="rt-window p-4">
      <div class="mb-3 flex items-center gap-2 font-semibold"><Server class="size-5" aria-hidden="true" />Mapa de rutas de Spring</div>
      <div class="rt-part rt-violet rt-move grid grid-cols-[3.2rem_1fr_auto] items-center gap-3 px-3 py-3 font-mono text-label" :class="r.hit ? 'rt-lit' : ''">
        <span class="font-semibold">GET</span><span class="font-semibold">/oferta</span><span class="text-fg-secondary">oferta()</span>
      </div>
      <div v-if="r.dup" class="rt-appear rt-part rt-red rt-move mt-2 grid grid-cols-[3.2rem_1fr_auto] items-center gap-3 px-3 py-3 font-mono text-label">
        <span class="font-semibold">GET</span><span class="font-semibold">/oferta</span><span class="text-fg-secondary">otra()</span>
      </div>
      <p class="!mb-0 mt-3 text-label text-fg-muted">{{ r.dup ? 'Dos métodos para la misma ruta y el mismo método.' : 'Es la única que hay.' }}</p>
    </div>
  </div>
</template>
