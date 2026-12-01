<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import { SpringLogo } from '../../../components/routes/logos.js'

// Creating and passing objects by hand, as it grows, and then Spring doing it.
const props = defineProps({ step: { type: Number, required: true } })
const few = `Correo correo = new Correo();
Avisador avisador = new Avisador(correo);`
const many = `Correo correo = new Correo();
Almacen almacen = new Almacen();
Avisador avisador = new Avisador(correo);
Tienda tienda = new Tienda(avisador, almacen);
Informe informe = new Informe(tienda);`
const code = computed(() => (props.step === 0 ? few : many))
const highlight = computed(() => ['', '', '1,3', ''][props.step])
// A node is [x, y, name]; an edge goes from the one that needs to the one it needs.
const nodes = { correo: [70, 30, 'Correo'], almacen: [210, 30, 'Almacen'], avisador: [70, 105, 'Avisador'], tienda: [140, 170, 'Tienda'], informe: [140, 235, 'Informe'] }
const edges = [['avisador', 'correo'], ['tienda', 'avisador'], ['tienda', 'almacen'], ['informe', 'tienda']]
const shown = (name) => props.step >= 1 || ['correo', 'avisador'].includes(name)
const edgeShown = ([a, b]) => shown(a) && shown(b)
</script>

<template>
  <div class="grid items-center gap-5 md:grid-cols-[1.3fr_1fr]">
    <div class="relative">
      <div class="rt-move" :class="step === 3 ? 'opacity-25' : ''"><RCode :code="code" :highlight="highlight" lang="java" title="main" /></div>
      <div class="rt-part rt-green rt-move absolute inset-0 grid place-items-center gap-2 px-6 text-center" :class="step === 3 ? '' : 'rt-gone'">
        <span class="grid justify-items-center gap-2"><SpringLogo class="size-12" /><span class="text-lg font-semibold">Spring crea cada objeto y se lo pasa a quien lo pide</span></span>
      </div>
    </div>
    <svg viewBox="0 0 290 270" class="mx-auto w-full max-w-xs" role="img" aria-label="Qué objeto necesita a cuál">
      <g v-for="(e, i) in edges" :key="i" class="rt-move" :opacity="edgeShown(e) ? (step === 3 ? 0.15 : 1) : 0">
        <line :x1="nodes[e[0]][0]" :y1="nodes[e[0]][1] + 18" :x2="nodes[e[1]][0]" :y2="nodes[e[1]][1] - 18" stroke="var(--color-fg-muted)" stroke-width="2" />
      </g>
      <g v-for="(n, id) in nodes" :key="id" :opacity="shown(id) ? (step === 3 ? 0.3 : 1) : 0" class="rt-move">
        <rect :x="n[0] - 48" :y="n[1] - 18" width="96" height="36" rx="12" :fill="step === 2 && id === 'correo' ? 'color-mix(in oklab, var(--color-danger) 22%, var(--color-bg))' : 'color-mix(in oklab, #7c3aed 14%, var(--color-bg))'" />
        <text :x="n[0]" :y="n[1] + 5" text-anchor="middle" font-family="var(--font-mono, monospace)" font-size="14" font-weight="600" fill="var(--color-fg)">{{ n[2] }}</text>
      </g>
    </svg>
  </div>
</template>
