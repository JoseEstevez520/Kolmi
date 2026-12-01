<script setup>
import { Check, FileCode2, Languages, Laptop, Package, X } from '@lucide/vue'

// Why Java exists. Compiling straight to one machine works only there; Java compiles once to
// bytecode, and a virtual machine on each system runs it.
defineProps({ step: { type: Number, required: true } })
const systems = ['Windows', 'Linux', 'macOS']
</script>

<template>
  <div class="grid gap-5">
    <!-- What you write → the compiler → what comes out. -->
    <div class="grid grid-cols-[1fr_auto_1fr_auto_1fr] items-center gap-2">
      <div class="rt-part rt-amber flex h-24 flex-col items-center justify-center gap-1.5 px-2 text-center">
        <FileCode2 class="size-7 rt-ink" aria-hidden="true" />
        <span class="text-label font-semibold">Tu texto</span>
      </div>
      <span class="h-0.5 w-6 rounded bg-bg-inset" aria-hidden="true" />
      <div class="rt-part rt-violet flex h-24 flex-col items-center justify-center gap-1.5 px-2 text-center">
        <Languages class="size-7 rt-ink" aria-hidden="true" />
        <span class="text-label font-semibold">Compilador</span>
      </div>
      <span class="h-0.5 w-6 rounded bg-bg-inset" aria-hidden="true" />
      <div class="relative h-24">
        <div class="rt-part rt-blue rt-move absolute inset-0 flex flex-col items-center justify-center gap-1 px-2 text-center" :class="step < 2 ? '' : 'rt-gone'">
          <span class="font-mono text-label">1011 0010…</span>
          <span class="text-label font-semibold">Programa para Windows</span>
        </div>
        <div class="rt-part rt-pink rt-move absolute inset-0 flex flex-col items-center justify-center gap-1 px-2 text-center" :class="step >= 2 ? 'rt-lit' : 'rt-gone'">
          <Package class="size-7 rt-ink" aria-hidden="true" />
          <span class="text-label font-semibold">Bytecode</span>
        </div>
      </div>
    </div>

    <!-- Three computers. -->
    <div class="grid grid-cols-3 gap-3">
      <div
        v-for="(os, i) in systems"
        :key="os"
        class="rt-part rt-grey rt-move flex h-44 flex-col items-center gap-2 px-3 py-3"
        :class="step === 0 && i > 0 ? 'rt-faded' : ''"
      >
        <span class="flex items-center gap-2 text-label font-semibold"><Laptop class="size-5" aria-hidden="true" />{{ os }}</span>
        <!-- Native translation: fine on the first, useless on the others. -->
        <div v-if="step < 2" class="flex flex-1 items-center">
          <span v-if="i === 0" class="rt-appear grid size-12 place-items-center rounded-full bg-success/15"><Check class="size-6 text-success" aria-hidden="true" /></span>
          <span v-else-if="step === 1" class="rt-appear grid justify-items-center gap-1.5 text-center" :style="{ animationDelay: `${i * 0.2}s` }">
            <span class="grid size-12 place-items-center rounded-full bg-danger/10"><X class="size-6 text-danger" aria-hidden="true" /></span>
            <span class="text-meta text-fg-secondary">No lo entiende</span>
          </span>
        </div>
        <!-- Java: the same bytecode, a JVM of its own. -->
        <template v-else>
          <div class="rt-part rt-pink rt-move px-3 py-0.5 font-mono text-meta" :class="step >= 3 ? '' : 'rt-gone'" :style="{ transitionDelay: `${i * 0.15}s` }">Hola.class</div>
          <div class="rt-part rt-cyan rt-move w-full py-1.5 text-center text-label font-semibold" :class="step >= 3 ? '' : 'rt-gone'" :style="{ transitionDelay: `${0.3 + i * 0.15}s` }">JVM de {{ os }}</div>
          <div class="rt-move w-full rounded-lg bg-bg py-1.5 text-center font-mono text-ui" :class="step >= 4 ? 'rt-lit rt-green' : 'rt-gone'" :style="{ transitionDelay: `${i * 0.2}s` }">Hola</div>
        </template>
      </div>
    </div>
  </div>
</template>
