<script setup>
import { Box, Globe } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'

// A controller: a class marked so that Spring makes a bean of it, whose marked methods are the
// routes it answers.
const props = defineProps({ step: { type: Number, required: true } })
const code = `@RestController
public class Tienda {

    @GetMapping("/oferta")
    String oferta() {
        return "Oferta";
    }

    @GetMapping("/saludo")
    String saludo() {
        return "Hola";
    }
}`
const routes = [
  { path: '/oferta', method: 'oferta()', gives: 'Oferta' },
  { path: '/saludo', method: 'saludo()', gives: 'Hola' },
]
const hit = (r) => props.step === 3 && r.path === '/oferta'
</script>

<template>
  <div class="relative min-h-72">
    <div class="rt-move absolute inset-0 grid items-center" :class="step === 0 ? '' : 'rt-gone'">
      <RCode :code="code" title="Tienda.java" highlight="1,2" class="mx-auto max-w-lg" />
    </div>
    <div class="rt-move absolute inset-0 grid grid-cols-[1fr_1.6fr_1fr] items-center gap-3" :class="step >= 1 ? '' : 'rt-gone'">
      <div class="grid justify-items-center gap-2">
        <span class="rt-part rt-blue rt-move inline-flex items-center gap-2 !rounded-full px-3 py-1.5 font-mono text-label font-semibold" :class="step === 3 ? 'rt-lit' : 'opacity-0'"><Globe class="size-4" aria-hidden="true" />GET /oferta</span>
      </div>
      <div class="rt-part rt-green px-4 py-4">
        <div class="mb-3 flex items-center gap-2 font-semibold"><Box class="size-5 rt-ink" aria-hidden="true" />Contenedor</div>
        <div class="rt-part rt-violet px-3 py-3">
          <div class="mb-2 flex items-center gap-2"><span class="font-mono font-semibold">tienda</span><span class="ml-auto text-meta text-fg-muted">bean · uno solo</span></div>
          <div class="grid gap-1.5">
            <div v-for="r in routes" :key="r.path" class="rt-part rt-amber rt-move flex items-center gap-2 !rounded-lg px-2.5 py-1.5 font-mono text-label" :class="[step >= 2 ? '' : 'rt-gone', hit(r) && 'rt-lit']">
              <span class="font-semibold">{{ r.path }}</span><span class="ml-auto text-fg-secondary">{{ r.method }}</span>
            </div>
          </div>
        </div>
      </div>
      <div class="grid justify-items-center gap-2">
        <span class="rt-part rt-pink rt-move inline-flex items-center gap-2 !rounded-full px-3 py-1.5 font-mono text-label font-semibold" :class="step === 3 ? '' : 'opacity-0'">200 · Oferta</span>
      </div>
    </div>
  </div>
</template>
