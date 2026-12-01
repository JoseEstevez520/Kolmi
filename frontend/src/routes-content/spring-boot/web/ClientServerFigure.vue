<script setup>
import { computed } from 'vue'
import { Server } from '@lucide/vue'
import RBrowser from '../../../components/routes/RBrowser.vue'
import { ChromeLogo, FirefoxLogo } from '../../../components/routes/logos.js'

// The browser on one side, the program that waits on the other, and the two messages between.
const props = defineProps({ step: { type: Number, required: true } })
const waiting = computed(() => props.step === 1 || props.step === 4)
</script>

<template>
  <div class="grid grid-cols-[1.15fr_1fr_1fr] items-center gap-2">
    <div class="rt-blue">
      <RBrowser url="localhost:8080/saludo" :lit="step === 0">
        <div class="grid h-28 place-items-center">
          <span v-if="step >= 3" class="rt-appear text-3xl font-bold" style="animation-delay: .9s">Hola</span>
          <span v-else class="flex gap-3" :class="step === 0 ? '' : 'opacity-40'"><ChromeLogo class="size-9" /><FirefoxLogo class="size-9" /></span>
        </div>
      </RBrowser>
    </div>

    <!-- The wire, and what travels on it. -->
    <div class="relative h-40">
      <span class="absolute inset-x-0 top-[28%] h-0.5 bg-bg-inset" />
      <span class="absolute inset-x-0 top-[72%] h-0.5 bg-bg-inset" />
      <span :key="`req-${step === 2}`" class="rt-packet rt-blue top-[28%]" :class="step === 2 ? 'rt-go' : step >= 3 ? 'rt-arrived' : 'opacity-0'">petición</span>
      <span :key="`res-${step === 3}`" class="rt-packet rt-pink top-[72%]" :class="step === 3 ? 'rt-back' : 'opacity-0'">respuesta</span>
    </div>

    <div class="rt-part rt-violet rt-move flex h-44 flex-col items-center justify-center gap-2 px-3 text-center" :class="[step === 0 && 'rt-faded', waiting && 'rt-lit']">
      <Server class="size-10 rt-ink" aria-hidden="true" />
      <span class="font-semibold">Servidor</span>
      <span class="flex items-center gap-2 text-label text-fg-secondary">
        <span v-if="step !== 2" class="relative flex size-2.5">
          <span class="absolute inline-flex size-full animate-ping rounded-full bg-success opacity-60 motion-reduce:animate-none" />
          <span class="relative inline-flex size-2.5 rounded-full bg-success" />
        </span>
        {{ step === 2 ? 'Ha llegado algo' : 'Esperando' }}
      </span>
    </div>
  </div>
</template>
