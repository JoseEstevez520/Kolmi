<script setup>
import { computed } from 'vue'
import { FileCode2, Monitor } from '@lucide/vue'
import RTerminal from '../../../components/routes/RTerminal.vue'
import { JavaLogo } from '../../../components/routes/logos.js'

// From the file to the screen, with the two commands that do it.
const props = defineProps({ step: { type: Number, required: true } })
const nodes = [
  { name: 'Hola.java', note: 'código fuente', icon: FileCode2, color: 'amber', from: 0 },
  { name: 'Hola.class', note: 'bytecode', icon: FileCode2, color: 'pink', from: 2 },
  { name: 'JVM', note: 'lo ejecuta', icon: JavaLogo, color: 'cyan', from: 3 },
  { name: 'Pantalla', note: 'el resultado', icon: Monitor, color: 'green', from: 4 },
]
const links = [
  { label: 'javac', from: 1 },
  { label: 'java', from: 3 },
  { label: '', from: 4 },
]
const lines = computed(() => {
  const out = []
  if (props.step >= 1) out.push({ text: 'javac Hola.java', kind: 'cmd' })
  if (props.step >= 3) out.push({ text: 'java Hola', kind: 'cmd' })
  if (props.step >= 4) out.push({ text: 'Hola' })
  return out
})
</script>

<template>
  <div class="grid gap-8">
    <div class="flex items-center">
      <template v-for="(n, i) in nodes" :key="n.name">
        <div class="rt-part rt-move flex h-28 flex-1 basis-0 flex-col items-center justify-center gap-1 text-center" :class="[`rt-${n.color}`, step >= n.from ? '' : 'rt-faded']">
          <component :is="n.icon" class="size-8 rt-ink" aria-hidden="true" />
          <span class="font-mono text-label font-semibold">{{ n.name }}</span>
          <span class="text-meta text-fg-muted">{{ n.note }}</span>
        </div>
        <div v-if="links[i]" class="relative w-12 flex-none sm:w-16">
          <span class="rt-move absolute inset-x-0 -top-6 text-center font-mono text-meta font-semibold" :class="step >= links[i].from ? '' : 'rt-gone'">{{ links[i].label }}</span>
          <span class="block h-0.5 bg-bg-inset"><span class="block h-full bg-fg transition-[width] duration-700 motion-reduce:transition-none" :style="{ width: step >= links[i].from ? '100%' : '0%' }" /></span>
        </div>
      </template>
    </div>
    <RTerminal :lines="lines" :rows="3" class="mx-auto max-w-md" />
  </div>
</template>
