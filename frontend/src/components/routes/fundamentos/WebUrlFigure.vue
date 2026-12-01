<script setup>
import { computed } from 'vue'
import { AppWindow, Laptop } from '@lucide/vue'

// An address, taken apart. The part being talked about stands out; the port opens the computer
// to show which of its programs the number leads to.
const props = defineProps({ step: { type: Number, required: true } })
const parts = [
  { text: 'http', name: 'las reglas', color: 'grey', step: 1 },
  { sep: '://' },
  { text: 'localhost', name: 'ordenador', color: 'amber', step: 2 },
  { sep: ':' },
  { text: '8080', name: 'puerto', color: 'cyan', step: 3 },
  { text: '/saludo', name: 'ruta', color: 'violet', step: 4 },
]
const on = (p) => props.step === 0 || props.step === p.step
const programs = [
  { port: '5000', name: 'Otro programa' },
  { port: '8080', name: 'Tu aplicación' },
  { port: '9000', name: 'Otro más' },
]
</script>

<template>
  <div class="grid gap-8">
    <div v-if="step < 5" class="flex flex-wrap items-start justify-center font-mono text-[1.4rem] sm:text-[1.75rem]">
      <template v-for="(p, i) in parts" :key="i">
        <span v-if="p.sep" class="py-2 text-fg-muted">{{ p.sep }}</span>
        <span v-else class="grid justify-items-center gap-2">
          <span class="rt-part rt-move px-2.5 py-2 font-semibold" :class="[`rt-${p.color}`, !on(p) && 'rt-faded', step === p.step && 'rt-lit']">{{ p.text }}</span>
          <span class="rt-move font-sans text-label font-semibold rt-ink" :class="[`rt-${p.color}`, step === p.step ? '' : 'rt-gone']">{{ p.name }}</span>
        </span>
      </template>
    </div>

    <!-- 5. A public address: the usual port goes unwritten. -->
    <div v-else class="rt-appear grid justify-items-center gap-4 font-mono text-[1.4rem] sm:text-[1.75rem]">
      <div class="flex items-center">
        <span class="rt-part rt-grey px-2.5 py-2 font-semibold">https</span><span class="text-fg-muted">://</span>
        <span class="rt-part rt-amber px-2.5 py-2 font-semibold">example.com</span>
        <span class="mx-1 rounded-xl border-2 border-dashed border-fg-muted px-2.5 py-1.5 text-fg-muted">:443</span>
        <span class="rt-part rt-violet px-2.5 py-2 font-semibold">/</span>
      </div>
      <span class="font-sans text-label text-fg-muted">El puerto sigue ahí, aunque no se escriba</span>
    </div>

    <div class="rt-window rt-move mx-auto w-full max-w-xl p-4" :class="step === 2 || step === 3 ? '' : 'rt-gone'">
      <div class="mb-3 flex items-center gap-2 text-label font-semibold"><Laptop class="size-5" aria-hidden="true" />Tu ordenador (localhost)</div>
      <div class="grid grid-cols-3 gap-3">
        <div
          v-for="g in programs"
          :key="g.port"
          class="rt-part rt-move flex flex-col items-center gap-1.5 px-2 py-3 text-center"
          :class="[g.port === '8080' ? 'rt-violet' : 'rt-grey', step === 3 && g.port === '8080' && 'rt-lit', step === 3 && g.port !== '8080' && 'rt-faded']"
        >
          <AppWindow class="size-6 rt-ink" aria-hidden="true" />
          <span class="text-label font-semibold">{{ g.name }}</span>
          <span class="rt-part rt-cyan !rounded-full px-2.5 font-mono text-label">{{ g.port }}</span>
        </div>
      </div>
    </div>
  </div>
</template>
