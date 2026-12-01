<script setup>
import { computed } from 'vue'
import { FileCode2, Search } from '@lucide/vue'
import { SpringLogo } from '../../../components/routes/logos.js'

// Spring at start-up: it walks the classes of the package, reads their marks and notes down what
// each asks for.
const props = defineProps({ step: { type: Number, required: true } })
const files = [
  { name: 'MiApp', marks: ['@SpringBootApplication'], inside: true },
  { name: 'Tienda', marks: ['@RestController', '@GetMapping("/oferta")'], inside: true },
  { name: 'Notas', marks: ['String lista() { … }'], inside: true, note: 'clase sin marca' },
  { name: 'Fuera', marks: ['@RestController', '@GetMapping("/fuera")'], inside: false },
]
// Which file Spring is looking at in each step.
const looking = computed(() => [-1, 1, 1, 2][props.step])
const reading = computed(() => props.step >= 1)
</script>

<template>
  <div class="grid items-start gap-5 md:grid-cols-[1.25fr_1fr]">
    <div class="grid gap-2">
      <div class="flex items-center gap-2 text-label text-fg-muted"><FileCode2 class="size-4" aria-hidden="true" />Paquete com.ejemplo.tienda</div>
      <div
        v-for="(f, i) in files"
        :key="f.name"
        class="rt-part rt-move px-4 py-2.5"
        :class="[f.inside ? 'rt-grey' : 'rt-grey !border-2 !border-dashed !border-bg-inset !bg-transparent', looking === i && step >= 1 ? 'rt-lit rt-amber' : '', step >= 1 && !f.inside && 'rt-faded']"
      >
        <div class="flex items-center gap-2"><span class="font-mono font-semibold">{{ f.name }}.java</span><span v-if="!f.inside" class="ml-auto text-meta text-fg-muted">otro paquete</span></div>
        <div class="mt-1 grid gap-0.5 font-mono text-label text-fg-secondary">
          <span v-for="m in f.marks" :key="m">{{ m }}</span>
          <span v-if="f.note" class="font-sans text-meta text-fg-muted">{{ f.note }}</span>
        </div>
      </div>
    </div>
    <div class="rt-part rt-green rt-move grid gap-3 px-4 py-4" :class="reading ? '' : 'rt-faded'">
      <div class="flex items-center gap-2 font-semibold"><SpringLogo class="size-6" />Lo que Spring apunta<Search v-if="step === 1" class="ml-auto size-4 animate-pulse rt-ink motion-reduce:animate-none" aria-hidden="true" /></div>
      <div class="grid gap-2">
        <div class="rt-part rt-violet rt-move !rounded-xl px-3 py-2 font-mono text-label" :class="step >= 2 ? '' : 'rt-gone'">GET /oferta → Tienda.oferta()</div>
        <div class="rt-part rt-red rt-move !rounded-xl px-3 py-2 text-label" :class="step === 3 ? 'rt-appear' : 'rt-gone'">Sin marca no se apunta nada, ni un método ni una clase. Y no hay ningún aviso.</div>
      </div>
    </div>
  </div>
</template>
