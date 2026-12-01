<script setup>
import { computed } from 'vue'
import { FileCode2, Folder } from '@lucide/vue'
import RBrowser from '../../../components/routes/RBrowser.vue'
import RCode from '../../../components/routes/RCode.vue'

// What a method's return value turns into, by the mark of its class.
const props = defineProps({ step: { type: Number, required: true } })
const rest = `@RestController
public class Textos {

    @GetMapping("/hola")
    String hola() {
        return "Hola";
    }
}`
const view = `@Controller
public class Paginas {

    @GetMapping("/inicio")
    String pagina() {
        return "inicio";
    }
}`
const missing = view.replace('"inicio"', '"otra"')
const code = computed(() => [rest, view, view, missing][props.step])
const title = computed(() => ['Textos.java', 'Paginas.java', 'Paginas.java', 'Paginas.java'][props.step])
const highlight = computed(() => ['1,6', '1,6', '6', '6'][props.step])
</script>

<template>
  <div class="grid items-center gap-4 md:grid-cols-[1.25fr_1fr]">
    <div :key="step" class="rt-appear"><RCode :code="code" :title="title" :highlight="highlight" /></div>
    <div class="grid gap-3">
      <div :key="`b-${step}`" class="rt-appear rt-blue">
        <RBrowser :url="step === 0 ? 'localhost:8080/hola' : step === 3 ? 'localhost:8080/inicio' : 'localhost:8080/inicio'" lit>
          <div class="grid h-24 place-items-center text-center">
            <span v-if="step === 0" class="text-xl font-bold">Hola</span>
            <span v-else-if="step === 1" class="text-label text-fg-secondary">Una página de <code class="rt-code">templates/</code></span>
            <span v-else-if="step === 2" class="text-2xl font-bold">Bienvenida</span>
            <span v-else class="grid gap-0.5"><b class="text-2xl text-danger">500</b><span class="text-label text-fg-secondary">No hay página «otra»</span></span>
          </div>
        </RBrowser>
      </div>
      <div class="rt-window rt-move p-3 font-mono text-label" :class="step >= 1 ? '' : 'rt-gone'">
        <div class="flex items-center gap-2 text-fg-muted"><Folder class="size-4" aria-hidden="true" />templates/</div>
        <div class="ml-5 mt-1 flex items-center gap-2 rounded-lg px-2 py-1" :class="step === 2 ? 'rt-part rt-amber !rounded-lg font-semibold' : ''"><FileCode2 class="size-4 text-fg-muted" aria-hidden="true" />inicio.html</div>
      </div>
    </div>
  </div>
</template>
