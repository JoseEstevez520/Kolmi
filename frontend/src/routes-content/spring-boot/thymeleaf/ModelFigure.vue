<script setup>
import { computed } from 'vue'
import { FileCode2, Folder } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'
import MiniPage from './MiniPage.vue'
import ModelTable from './ModelTable.vue'
import { OFERTA_MODEL } from './templates.js'

// The controller fills the Model; Thymeleaf takes it with the template. `step` runs through both
// scenes (0-3 the Model, 4-6 up to the page), so the drawing keeps its places.
const props = defineProps({ step: { type: Number, required: true } })
const code = `@Controller
public class Tienda {

    @GetMapping("/oferta")
    String oferta(Model model) {
        model.addAttribute("producto", "Teclado");
        model.addAttribute("precio", 49);
        return "oferta";
    }
}`
const template = `<h1 th:text="\${producto}">Producto</h1>
<p th:text="\${precio}">0</p>`
const highlight = computed(() => ['', '5', '6', '7', '8', '', '5'][props.step])
const rows = computed(() => {
  const full = { producto: OFERTA_MODEL.producto, precio: OFERTA_MODEL.precio }
  if (props.step < 2) return {}
  if (props.step === 2) return { producto: full.producto }
  return full
})
const lit = computed(() => (props.step === 2 ? ['producto'] : props.step === 3 ? ['precio'] : props.step === 5 ? ['producto', 'precio'] : []))
const page = [{ tag: 'h1', text: 'Teclado' }, { tag: 'p', text: '49' }]
</script>

<template>
  <div class="grid items-start gap-3 md:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
    <RCode :code="code" title="Tienda.java" :highlight="highlight" class="rt-small" />
    <!-- the Model of this request; a second request starts again from nothing -->
    <div v-if="step === 6" class="grid min-w-0 gap-2">
      <div class="opacity-40"><div class="mb-1 text-meta text-fg-muted">Primera petición</div><ModelTable :model="{ producto: 'Teclado', precio: 49 }" /></div>
      <div class="rt-appear"><div class="mb-1 text-meta text-fg-secondary">Segunda petición</div><ModelTable :model="{}" empty="vacío otra vez" class="rt-lit !rounded-[16px]" /></div>
    </div>
    <ModelTable v-else class="min-w-0" :model="rows" :lit="lit" empty="vacío" />
    <!-- below: the template waiting, and then the page it makes -->
    <div v-if="step !== 6" class="min-h-[6.5rem] md:col-span-2">
      <div v-if="step === 5" class="rt-appear mx-auto max-w-sm"><MiniPage :els="page" lit min-h="5rem" /></div>
      <div v-else class="rt-window rt-move mx-auto grid max-w-lg gap-2 p-3 font-mono text-label" :class="step === 4 ? 'ring-2 ring-[var(--c)] rt-amber' : ''">
        <div class="flex items-center gap-2 text-fg-muted"><Folder class="size-4" aria-hidden="true" />templates/<FileCode2 class="ml-2 size-4" aria-hidden="true" /><span :class="step === 4 && 'font-semibold text-fg'">oferta.html</span></div>
        <RCode :code="template" lang="thymeleaf" class="rt-small" />
      </div>
    </div>
  </div>
</template>
