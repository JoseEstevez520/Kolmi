<script setup>
import { Clock, Layers, ListChecks, MailOpen, PenLine, Split, Users } from '@lucide/vue'

// With Java alone: the whole trip of a request is yours to write. Only one piece is really about
// your application.
defineProps({ step: { type: Number, required: true } })
const chores = [
  { text: 'Esperar en un puerto', icon: Clock, from: 1 },
  { text: 'Leer el texto de la petición', icon: ListChecks, from: 2 },
  { text: 'Sacar el método y la ruta', icon: Split, from: 2 },
  { text: 'Elegir el código de esa ruta', icon: Layers, from: 3 },
  { text: 'Montar la respuesta', icon: MailOpen, from: 3 },
  { text: 'Atender muchas a la vez', icon: Users, from: 3 },
]
</script>

<template>
  <div class="grid gap-3">
    <div class="grid grid-cols-2 gap-3 sm:grid-cols-3">
      <div
        v-for="(c, i) in chores"
        :key="c.text"
        class="rt-part rt-move flex min-h-28 flex-col items-center justify-center gap-2 px-3 text-center"
        :class="[step === 0 ? 'rt-gone' : step < c.from ? 'rt-faded' : step === 4 ? 'rt-grey' : 'rt-blue']"
        :style="{ transitionDelay: `${(i % 3) * 0.08}s` }"
      >
        <component :is="c.icon" class="size-7 rt-ink" aria-hidden="true" />
        <span class="font-semibold leading-snug">{{ c.text }}</span>
        <span class="rt-move text-meta text-fg-muted" :class="step === 4 ? '' : 'opacity-0'">igual en casi todas</span>
      </div>
    </div>
    <div class="rt-part rt-amber rt-move flex items-center justify-center gap-3 px-4 py-4" :class="[step === 4 ? 'rt-lit' : '', step === 0 ? '-translate-y-24' : '']">
      <PenLine class="size-6 flex-none rt-ink" aria-hidden="true" />
      <span class="font-semibold">Qué contestar en cada ruta</span>
      <span class="rt-move text-label font-semibold rt-ink" :class="step === 4 ? '' : 'opacity-0'">lo tuyo</span>
    </div>
  </div>
</template>
