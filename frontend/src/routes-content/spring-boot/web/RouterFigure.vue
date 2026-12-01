<script setup>
import { computed } from 'vue'
import { Server, Unplug } from '@lucide/vue'
import RText from '../../../components/routes/RText.vue'

// Inside the application: a request comes in, its route picks the code, and the code makes the
// response. Then the two ways of not getting a page.
const props = defineProps({ step: { type: Number, required: true } })
const table = [
  { path: '/', does: 'escribe la portada' },
  { path: '/saludo', does: 'escribe «Hola»' },
  { path: '/hora', does: 'mira el reloj y la escribe' },
]
const incoming = computed(() => [null, '/saludo', '/saludo', '/adios', '/saludo'][props.step])
const hit = computed(() => (props.step === 1 || props.step === 2 ? '/saludo' : ''))
const port = computed(() => (props.step === 4 ? '9000' : '8080'))
const outcome = computed(() => {
  if (props.step === 2) return { code: '200', text: 'Hola', color: 'green' }
  if (props.step === 3) return { code: '404', text: 'No encontrado', color: 'red' }
  return null
})
</script>

<template>
  <div class="grid grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)] items-center gap-5">
    <div class="grid gap-3">
      <div class="rt-part rt-blue rt-move px-4 py-3" :class="incoming ? '' : 'rt-gone'">
        <div class="text-meta text-fg-muted">Petición</div>
        <div class="font-mono font-semibold">localhost:{{ port }}{{ incoming || '/saludo' }}</div>
      </div>
      <div class="rt-part rt-move px-4 py-3" :class="[outcome ? `rt-${outcome.color}` : 'rt-gone']">
        <div class="text-meta text-fg-muted">Respuesta</div>
        <div class="font-mono"><b>{{ outcome?.code || '200' }}</b> {{ outcome?.text }}</div>
      </div>
      <div v-if="step === 4" class="rt-appear rt-part rt-grey flex items-center gap-3 px-4 py-3">
        <Unplug class="size-6 flex-none" aria-hidden="true" />
        <span class="text-label">No se puede conectar. No hay respuesta ni código de estado.</span>
      </div>
    </div>

    <!-- Alone at first, so it sits in the middle. -->
    <div class="rt-window rt-move p-4" :class="[step === 4 && 'opacity-40', step === 0 && '-translate-x-[calc(33%+0.4rem)]']">
      <div class="mb-3 flex items-center gap-2 font-semibold">
        <Server class="size-5" aria-hidden="true" />Tu aplicación
        <span class="rt-part rt-cyan ml-auto !rounded-full px-2.5 font-mono text-label">8080</span>
      </div>
      <div class="grid gap-2">
        <div
          v-for="r in table"
          :key="r.path"
          class="rt-part rt-violet rt-move grid grid-cols-[6rem_1fr] items-center gap-3 px-3 py-2.5"
          :class="[hit === r.path && 'rt-lit', hit && hit !== r.path && 'rt-faded']"
        >
          <span class="font-mono font-semibold">{{ r.path }}</span>
          <span class="text-label text-fg-secondary"><RText :text="r.does" /></span>
        </div>
        <div class="rt-part rt-red rt-move px-3 py-2 text-label" :class="step === 3 ? 'rt-appear' : 'rt-gone'">
          <span class="font-mono">/adios</span> no está en la lista
        </div>
      </div>
    </div>
  </div>
</template>
