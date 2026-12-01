<script setup>
import { computed, ref } from 'vue'
import { Check, PenLine } from '@lucide/vue'
import { JavaLogo, SpringBootLogo, SpringLogo } from '../../../components/routes/logos.js'

// «Build your application»: the seven chores of a web application, and who does each one when you
// have only Java, with Spring, and with Spring Boot. Switch between the three and watch how many
// stay yours.
const modes = [
  { id: 'java', label: 'Solo Java', logo: JavaLogo },
  { id: 'spring', label: 'Spring', logo: SpringLogo },
  { id: 'boot', label: 'Spring Boot', logo: SpringBootLogo },
]
// mine: true = it is left to you
const jobs = [
  { text: 'Esperar peticiones en un puerto', mine: { java: true, spring: true, boot: false } },
  { text: 'Leer la petición y sacar la ruta', mine: { java: true, spring: false, boot: false } },
  { text: 'Buscar el código de esa ruta y llamarlo', mine: { java: true, spring: false, boot: false } },
  { text: 'Montar la respuesta', mine: { java: true, spring: false, boot: false } },
  { text: 'Elegir librerías y versiones que encajen', mine: { java: true, spring: true, boot: false } },
  { text: 'Configurar cada pieza', mine: { java: true, spring: true, boot: false } },
  { text: 'Decidir qué contesta cada ruta', mine: { java: true, spring: true, boot: true } },
]
const mode = ref('java')
const left = computed(() => jobs.filter((j) => j.mine[mode.value]).length)
</script>

<template>
  <div class="mx-auto grid max-w-xl gap-4">
    <div class="mx-auto flex gap-1.5 rounded-full bg-bg-muted p-1" role="group" aria-label="Con qué lo haces">
      <button
        v-for="m in modes"
        :key="m.id"
        type="button"
        :data-mode="m.id"
        class="inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="mode === m.id ? 'bg-fg text-bg' : 'hover:bg-bg-inset'"
        @click="mode = m.id"
      >
        <component :is="m.logo" class="size-4" aria-hidden="true" />{{ m.label }}
      </button>
    </div>

    <ul class="grid gap-1.5">
      <li
        v-for="j in jobs"
        :key="j.text"
        class="rt-part rt-move flex items-center gap-3 px-4 py-2.5"
        :class="j.mine[mode] ? 'rt-amber' : 'rt-green'"
      >
        <PenLine v-if="j.mine[mode]" class="size-4 flex-none rt-ink" aria-hidden="true" />
        <Check v-else class="size-4 flex-none rt-ink" aria-hidden="true" />
        <span class="flex-1">{{ j.text }}</span>
        <span class="text-label text-fg-secondary">{{ j.mine[mode] ? 'Te toca' : 'Ya hecho' }}</span>
      </li>
    </ul>

    <p class="text-center text-lg" role="status">
      Te tocan <b :key="left" class="rt-appear inline-block font-mono text-2xl">{{ left }}</b> de {{ jobs.length }}
    </p>
  </div>
</template>
