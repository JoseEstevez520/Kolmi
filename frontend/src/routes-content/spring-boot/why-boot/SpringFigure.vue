<script setup>
import { ListChecks, MailOpen, PenLine, Split } from '@lucide/vue'
import { SpringLogo } from '../../../components/routes/logos.js'

// The trip of a request with Spring: it does the common stops and calls your code in the middle.
defineProps({ step: { type: Number, required: true } })
const stops = [
  { text: 'Lee la petición y saca la ruta', icon: ListChecks, who: 'spring', at: 1 },
  { text: 'Busca el código de esa ruta y lo llama', icon: Split, who: 'spring', at: 2 },
  { text: 'Tu código dice qué contestar', icon: PenLine, who: 'you', at: 4 },
  { text: 'Monta la respuesta', icon: MailOpen, who: 'spring', at: 3 },
]
const lit = (s, step) => step === 0 || step === s.at || (step === 2 && s.who === 'you')
</script>

<template>
  <div class="grid gap-5">
    <div class="flex items-center justify-between font-mono text-label">
      <span class="rt-part rt-blue rt-move !rounded-full px-3.5 py-1.5 font-semibold" :class="step === 1 ? 'rt-lit' : ''">GET /saludo</span>
      <span class="rt-part rt-pink rt-move !rounded-full px-3.5 py-1.5 font-semibold" :class="step === 3 ? 'rt-lit' : step === 0 || step > 3 ? '' : 'rt-faded'">200 · Hola</span>
    </div>
    <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <div
        v-for="s in stops"
        :key="s.text"
        class="rt-part rt-move flex h-44 flex-col items-center justify-center gap-3 px-3 text-center"
        :class="[s.who === 'you' ? 'rt-amber' : 'rt-green', !lit(s, step) && 'rt-faded', step > 0 && lit(s, step) && 'rt-lit']"
      >
        <component :is="s.icon" class="size-8 rt-ink" aria-hidden="true" />
        <span class="text-label font-semibold leading-snug">{{ s.text }}</span>
        <span class="inline-flex items-center gap-1.5 text-meta font-semibold">
          <template v-if="s.who === 'spring'"><SpringLogo class="size-4" />Spring</template>
          <template v-else>tú</template>
        </span>
      </div>
    </div>
  </div>
</template>
