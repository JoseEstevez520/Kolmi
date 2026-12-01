<script setup>
import { computed } from 'vue'

// An annotation in its three shapes, taken apart: its name, and the data it carries.
const props = defineProps({ step: { type: Number, required: true } })
const lines = [
  { parts: [{ t: '@RestController', role: 'name' }], note: 'Sin datos: solo el nombre.' },
  { parts: [{ t: '@GetMapping', role: 'name' }, { t: '(' }, { t: '"/saludo"', role: 'data' }, { t: ')' }], note: 'Un dato entre paréntesis: la ruta.' },
  { parts: [{ t: '@GetMapping', role: 'name' }, { t: '(' }, { t: 'path', role: 'key' }, { t: ' = ' }, { t: '"/saludo"', role: 'data' }, { t: ')' }], note: 'Con su nombre: `clave = valor`. Es lo mismo que antes.' },
  { parts: [{ t: '@GetMapping', role: 'name' }, { t: '(' }, { t: '{ ', role: 'data' }, { t: '"/"', role: 'data' }, { t: ', ', role: 'data' }, { t: '"/home"', role: 'data' }, { t: ' }', role: 'data' }, { t: ')' }], note: 'Varios valores, entre llaves: atiende las dos rutas.' },
]
const line = computed(() => lines[props.step])
const color = { name: 'violet', key: 'cyan', data: 'amber' }
const label = { name: 'el nombre', key: 'la clave', data: 'el dato' }
</script>

<template>
  <div class="grid justify-items-center gap-8">
    <div :key="step" class="rt-appear flex flex-wrap items-start justify-center font-mono text-[1.3rem] sm:text-[1.7rem]">
      <template v-for="(p, i) in line.parts" :key="i">
        <span v-if="!p.role" class="py-2 text-fg-muted">{{ p.t }}</span>
        <span v-else class="grid justify-items-center gap-1.5">
          <span class="rt-part px-2.5 py-2 font-semibold" :class="`rt-${color[p.role]}`">{{ p.t }}</span>
          <span class="font-sans text-meta font-semibold rt-ink" :class="`rt-${color[p.role]}`">{{ p.role === 'data' && i > 4 ? '' : label[p.role] }}</span>
        </span>
      </template>
    </div>
    <p :key="`n-${step}`" class="rt-appear !mb-0 text-center !text-lg text-fg-secondary">{{ line.note.replaceAll('`', '') }}</p>
  </div>
</template>
