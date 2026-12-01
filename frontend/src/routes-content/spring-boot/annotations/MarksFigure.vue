<script setup>
import { computed } from 'vue'
import { Eye, EyeOff, Languages } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'
import { SpringLogo } from '../../../components/routes/logos.js'

// What an annotation is: a mark beside the code, that changes nothing by itself and that someone
// reads.
const props = defineProps({ step: { type: Number, required: true } })
const app = `@RestController
@SpringBootApplication
public class MiApp {

    @GetMapping("/saludo")
    String saludo() {
        return "Hola";
    }

    public static void main(String[] args) {
        SpringApplication.run(MiApp.class, args);
    }
}`
const withMark = `@GetMapping("/saludo")
String saludo() {
    return "Hola";
}`
const withoutMark = `
String saludo() {
    return "Hola";
}`
const nobody = `@GetMapping("/saludo")
String saludo() { … }`
const highlight = computed(() => ['1,2,5', '5', '', ''][props.step])
</script>

<template>
  <div class="relative h-80">
    <div class="rt-move absolute inset-0 flex items-center justify-center" :class="step === 0 ? '' : 'rt-gone'">
      <RCode :code="app" title="MiApp.java" :highlight="highlight" class="max-w-xl" />
    </div>

    <!-- With the mark and without it: the code is the same. -->
    <div class="rt-move absolute inset-0 grid grid-cols-2 items-center gap-4" :class="step === 1 ? '' : 'rt-gone'">
      <div class="grid gap-2">
        <span class="text-center text-label font-semibold">Con la marca</span>
        <RCode :code="withMark" highlight="1" />
      </div>
      <div class="grid gap-2">
        <span class="text-center text-label font-semibold">Sin la marca</span>
        <RCode :code="withoutMark" />
      </div>
    </div>

    <!-- Nobody reads it: nothing happens. -->
    <div class="rt-move absolute inset-0 flex flex-col items-center justify-center gap-5" :class="step === 2 ? '' : 'rt-gone'">
      <RCode :code="nobody" highlight="1" class="max-w-sm" />
      <div class="flex items-center gap-3 text-fg-muted"><EyeOff class="size-8" aria-hidden="true" /><span class="font-semibold">Nadie la lee: no pasa nada</span></div>
    </div>

    <!-- Two readers. -->
    <div class="rt-move absolute inset-0 grid grid-cols-2 items-center gap-4" :class="step === 3 ? '' : 'rt-gone'">
      <div class="rt-part rt-violet flex h-56 flex-col items-center justify-center gap-3 px-3 text-center">
        <Languages class="size-10 rt-ink" aria-hidden="true" />
        <span class="inline-flex items-center gap-2 font-semibold"><Eye class="size-5" aria-hidden="true" />El compilador</span>
        <code class="rt-part rt-amber !rounded-lg px-2.5 py-1 font-mono text-label">@Override</code>
      </div>
      <div class="rt-part rt-green flex h-56 flex-col items-center justify-center gap-3 px-3 text-center">
        <SpringLogo class="size-10" />
        <span class="inline-flex items-center gap-2 font-semibold"><Eye class="size-5" aria-hidden="true" />Spring</span>
        <code class="rt-part rt-amber !rounded-lg px-2.5 py-1 font-mono text-label">@GetMapping</code>
        <code class="rt-part rt-amber !rounded-lg px-2.5 py-1 font-mono text-label">@RestController</code>
      </div>
    </div>
  </div>
</template>
