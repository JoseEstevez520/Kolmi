<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'

// The contract, and a class that signs it.
const props = defineProps({ step: { type: Number, required: true } })
const need = `public Avisador(Correo correo) { … }

new Avisador(new Sms());   // No compila`
const use = `void avisar(String texto) {
    correo.enviar(texto);
}`
const contract = `public interface Mensajero {
    void enviar(String texto);
}`
const sms = `public class Sms implements Mensajero {
    @Override
    public void enviar(String texto) {
        System.out.println("SMS: " + texto);
    }
}`
const swap = `public class Avisador {
    private final Mensajero mensajero;

    public Avisador(Mensajero mensajero) {
        this.mensajero = mensajero;
    }
}`
const code = computed(() => [need, use, contract, sms, swap][props.step])
const highlight = computed(() => ['3', '2', '2', '1-2', '2,4'][props.step])
</script>

<template>
  <div class="mx-auto flex h-64 max-w-2xl items-center">
    <div :key="step" class="rt-appear w-full"><RCode :code="code" :highlight="highlight" /></div>
  </div>
</template>
