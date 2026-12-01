<script setup>
import { computed } from 'vue'
import { Box } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'

// Spring creating a bean: it reads the constructor, looks in the container for what it asks, and
// passes it in.
const props = defineProps({ step: { type: Number, required: true } })
const code = `@Service
public class Avisador {
    private final Mensajero mensajero;

    public Avisador(Mensajero mensajero) {
        this.mensajero = mensajero;
    }
}`
const highlight = computed(() => ['5', '5', '5', '5-7', '5'][props.step])
// The Correo bean, on its way from the container to the constructor.
const moved = computed(() => props.step >= 3)
const order = computed(() => props.step === 4)
</script>

<template>
  <div class="relative grid items-center gap-5 md:grid-cols-[1.4fr_1fr]">
    <RCode :code="code" title="Avisador.java" :highlight="highlight" />
    <div class="rt-part rt-green flex min-h-52 flex-col gap-3 px-4 py-4">
      <div class="flex items-center gap-2 font-semibold"><Box class="size-5 rt-ink" aria-hidden="true" />Contenedor</div>
      <div class="rt-part rt-cyan rt-move flex items-center gap-2 !rounded-xl px-3 py-2.5" :class="[step === 2 ? 'rt-lit' : '', moved ? 'opacity-30' : '']">
        <span class="font-mono font-semibold">correo</span><span class="ml-auto text-meta text-fg-muted">es un Mensajero</span>
      </div>
      <div class="rt-part rt-violet rt-move flex items-center gap-2 !rounded-xl px-3 py-2.5" :class="[step === 1 ? 'rt-lit' : '', step === 0 && 'rt-faded']">
        <span class="font-mono font-semibold">avisador</span><span class="ml-auto text-meta text-fg-muted">{{ step === 0 ? 'todavía no' : moved ? 'creado' : 'se va a crear' }}</span>
      </div>
      <div class="rt-move grid gap-1 font-mono text-label" :class="order ? '' : 'rt-gone'">
        <span class="rt-appear">1 · se crea correo</span><span class="rt-appear" style="animation-delay: .4s">2 · se crea avisador</span>
      </div>
    </div>
    <!-- What travels: the bean that goes into the constructor. -->
    <span
      class="rt-part rt-cyan rt-move pointer-events-none absolute !rounded-xl px-3 py-1.5 font-mono text-label font-semibold"
      :class="moved && step < 4 ? 'rt-lit' : ''"
      :style="moved ? { left: '24%', top: '38%', opacity: step === 4 ? 0 : 1 } : { left: '82%', top: '37%', opacity: 0 }"
    >correo</span>
  </div>
</template>
