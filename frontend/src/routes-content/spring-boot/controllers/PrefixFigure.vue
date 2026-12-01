<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'

// A common beginning for all the routes of a class, and the full routes it makes.
const props = defineProps({ step: { type: Number, required: true } })
const repeated = `@RestController
public class Tienda {

    @GetMapping("/tienda/oferta")
    String oferta() { … }

    @GetMapping("/tienda/saludo")
    String saludo() { … }
}`
const shared = `@RestController
@RequestMapping("/tienda")
public class Tienda {

    @GetMapping("/oferta")
    String oferta() { … }

    @GetMapping("/saludo")
    String saludo() { … }
}`
const code = computed(() => (props.step === 0 ? repeated : shared))
const highlight = computed(() => ['4,7', '2', '2,5,8', '2,5'][props.step])
const full = [['/tienda', '/oferta'], ['/tienda', '/saludo']]
</script>

<template>
  <div class="grid items-center gap-5 md:grid-cols-[1.3fr_1fr]">
    <RCode :code="code" title="Tienda.java" :highlight="highlight" />
    <div class="grid gap-3">
      <div v-for="(f, i) in full" :key="i" class="rt-move flex items-center gap-1.5 font-mono text-label" :class="step >= 2 ? '' : 'rt-gone'" :style="{ transitionDelay: `${i * 0.15}s` }">
        <span class="rt-part rt-violet !rounded-lg px-2 py-1.5 font-semibold">{{ f[0] }}</span>
        <span class="text-fg-muted">+</span>
        <span class="rt-part rt-amber !rounded-lg px-2 py-1.5 font-semibold">{{ f[1] }}</span>
        <span class="text-fg-muted">=</span>
        <span class="font-semibold">{{ f[0] }}{{ f[1] }}</span>
      </div>
      <div class="rt-part rt-red rt-move !rounded-xl px-3.5 py-3 text-label" :class="step === 3 ? 'rt-appear' : 'rt-gone'">
        <span class="font-mono font-semibold">GET /oferta</span> → <b>404</b>. Esa ruta ya no existe sola.
      </div>
    </div>
  </div>
</template>
