<script setup>
import { computed } from 'vue'
import { Bell, Mail } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'

// One object that needs another: making it inside ties them; receiving it does not.
const props = defineProps({ step: { type: Number, required: true } })
const inside = `public class Avisador {
    private Correo correo = new Correo();

    void avisar(String texto) {
        correo.enviar(texto);
    }
}`
const outside = `public class Avisador {
    private final Correo correo;

    public Avisador(Correo correo) {
        this.correo = correo;
    }

    void avisar(String texto) {
        correo.enviar(texto);
    }
}`
const wire = `Correo correo = new Correo();
Avisador avisador = new Avisador(correo);`
const code = computed(() => (props.step <= 1 ? inside : props.step === 2 ? outside : wire))
const highlight = computed(() => ['5', '2', '2-6', ''][props.step])
</script>

<template>
  <div class="grid items-center gap-5 md:grid-cols-[1.35fr_1fr]">
    <div class="rt-appear" :key="code"><RCode :code="code" :highlight="highlight" /></div>
    <div class="relative h-52">
      <div class="rt-part rt-violet rt-move absolute left-0 top-0 flex w-full flex-col items-center gap-2 pt-3" :style="{ height: step <= 1 ? '13rem' : '5.5rem' }">
        <span class="flex items-center gap-2 font-semibold"><Bell class="size-6 rt-ink" aria-hidden="true" />Avisador</span>
      </div>
      <!-- The mail object: welded inside, or outside and handed over. -->
      <div class="rt-part rt-blue rt-move absolute flex h-20 items-center justify-center gap-2" :class="step === 1 ? 'rt-lit rt-red' : ''" :style="step <= 1 ? { left: '12%', top: '5rem', width: '76%' } : { left: '12%', top: '8rem', width: '76%' }">
        <Mail class="size-6 rt-ink" aria-hidden="true" /><span class="font-semibold">Correo</span>
      </div>
      <span class="rt-move absolute left-1/2 top-[5.6rem] h-[2.3rem] w-0.5 bg-fg" :class="step >= 2 ? '' : 'rt-gone'" />
    </div>
  </div>
</template>
