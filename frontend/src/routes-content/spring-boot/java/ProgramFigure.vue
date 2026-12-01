<script setup>
import { computed } from 'vue'
import { Check, ChevronRight, Cpu, Monitor } from '@lucide/vue'
import { useTicker } from '../../../components/routes/ticker.js'
import { JavaLogo } from '../../../components/routes/logos.js'

// A program: instructions run one by one; who runs them only knows numbers; so we write in a
// language, which then has to be translated.
const props = defineProps({ step: { type: Number, required: true } })
const instructions = ['Escribe «Hola»', 'Escribe «¿Qué tal?»', 'Escribe «Adiós»']
const output = ['Hola', '¿Qué tal?', 'Adiós']
const tick = useTicker(computed(() => props.step === 0), 4, { ms: 950 })
const numbers = ['10111000 00000001', '10111111 00000001', '00001111 00000101', '11000011 10010000']
</script>

<template>
  <div class="relative h-72">
    <!-- 1. The list and the screen it writes to. -->
    <div class="rt-move absolute inset-0 grid grid-cols-[1.2fr_1fr] items-center gap-5" :class="step === 0 ? '' : 'rt-gone'">
      <ol class="grid gap-2.5">
        <li v-for="(line, i) in instructions" :key="line" class="rt-part rt-amber flex items-center gap-3 px-4 py-3" :class="tick === i ? 'rt-lit' : ''">
          <ChevronRight class="rt-move size-5 flex-none rt-ink" :class="tick === i ? '' : 'opacity-0'" aria-hidden="true" />
          <span class="font-medium">{{ line }}</span>
          <Check v-if="tick > i" class="ml-auto size-4 text-success" aria-hidden="true" />
        </li>
      </ol>
      <div class="rt-window self-stretch my-8">
        <div class="flex items-center gap-2 px-4 py-2.5 text-label text-fg-muted"><Monitor class="size-4" aria-hidden="true" />Pantalla</div>
        <div class="px-4 font-mono">
          <div v-for="(l, i) in output" :key="l" class="rt-move py-0.5" :class="tick > i ? '' : 'rt-gone'">{{ l }}</div>
        </div>
      </div>
    </div>

    <!-- 2, 3 and 4. The processor, the language and the gap between them. -->
    <div class="rt-move absolute inset-0 grid grid-cols-[1fr_auto_1fr] items-center gap-4" :class="step >= 1 ? '' : 'rt-gone'">
      <div class="rt-part rt-amber rt-move flex h-44 flex-col justify-center gap-2 px-5" :class="step >= 2 ? '' : 'rt-gone'">
        <div class="flex items-center gap-2 font-semibold"><JavaLogo class="size-8" />Java</div>
        <code class="font-mono text-ui">System.out.println("Hola");</code>
        <span class="text-label text-fg-muted">Lo lees tú</span>
      </div>
      <div class="grid w-20 place-items-center">
        <span class="rt-move grid size-14 place-items-center rounded-full border-2 border-dashed border-fg-muted text-2xl font-bold text-fg-muted" :class="step === 3 ? '' : 'rt-gone'">?</span>
      </div>
      <!-- Alone at first, so it sits in the middle; then it makes room for the text. -->
      <div class="rt-part rt-blue rt-move flex h-44 flex-col justify-center gap-2 px-5" :class="[step === 2 && 'rt-faded', step === 1 && 'translate-x-[calc(-50%-3.5rem)]']">
        <div class="flex items-center gap-2 font-semibold"><Cpu class="size-8 rt-ink" aria-hidden="true" />Procesador</div>
        <div class="font-mono text-ui leading-relaxed">
          <div v-for="(n, i) in numbers" :key="n" class="rt-appear" :style="{ animationDelay: `${i * 0.15}s` }">{{ n }}</div>
        </div>
        <span class="text-label text-fg-muted">Solo entiende esto</span>
      </div>
    </div>
  </div>
</template>
