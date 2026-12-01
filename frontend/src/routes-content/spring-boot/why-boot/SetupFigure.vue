<script setup>
import { computed } from 'vue'
import { Check, Library, Server, Settings } from '@lucide/vue'

// What had to be prepared by hand before Spring could start (solved = 0), and the same three
// chores as Spring Boot settles them, one after another.
const props = defineProps({
  solved: { type: Number, default: 0 }, // how many Spring Boot has settled
  focus: { type: Number, default: -1 },
})
const cards = computed(() => [
  {
    icon: Server, title: 'Servidor web',
    hand: ['Elegir uno, como Tomcat', 'Instalarlo aparte'],
    boot: ['Tomcat va dentro', 'de tu aplicación'],
  },
  {
    icon: Library, title: 'Librerías',
    hand: ['Elegir cada una', '¿Qué versión de cada una?'],
    boot: ['Un starter trae el grupo', 'con versiones que encajan'],
  },
  {
    icon: Settings, title: 'Configuración',
    hand: ['Ajustar cada pieza', 'a mano, una a una'],
    boot: ['Valores por defecto', 'que puedes cambiar'],
  },
])
</script>

<template>
  <div class="grid gap-3 sm:grid-cols-3">
    <div
      v-for="(c, i) in cards"
      :key="c.title"
      class="rt-part rt-move flex h-52 flex-col items-center justify-center gap-3 px-3 text-center"
      :class="[i < solved ? 'rt-green' : 'rt-grey', focus === i && 'rt-lit', focus >= 0 && focus !== i && i >= solved && 'rt-faded']"
    >
      <component :is="c.icon" class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">{{ c.title }}</span>
      <span :key="i < solved" class="rt-appear grid gap-0.5 text-label text-fg-secondary">
        <span v-for="l in i < solved ? c.boot : c.hand" :key="l">{{ l }}</span>
      </span>
      <span class="rt-move grid size-8 place-items-center rounded-full bg-success text-bg" :class="i < solved ? '' : 'rt-gone'"><Check class="size-5" aria-hidden="true" /></span>
    </div>
  </div>
</template>
