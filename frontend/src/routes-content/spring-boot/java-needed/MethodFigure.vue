<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'
import ObjectCard from './ObjectCard.vue'

// A method runs with the data of the object it is called on; parameters go in, return comes out.
const props = defineProps({ step: { type: Number, required: true } })
const say = `void presentar() {
    System.out.println("Soy " + nombre);
}`
const price = `int precioDe(int unidades) {
    return precio * unidades;
}`
const spring = `@GetMapping("/saludo")
String saludo() {
    return "Hola";
}`
const code = computed(() => (props.step <= 2 ? say : props.step === 5 ? spring : price))
const highlight = computed(() => ['', '', '', '1', '2', '2-4'][props.step])
const call = computed(() => ['', 'teclado.presentar();', 'raton.presentar();', 'teclado.precioDe(3)', 'teclado.precioDe(3)', ''][props.step])
const result = computed(() => ['', 'Soy Teclado', 'Soy Ratón', '', '75', ''][props.step])
const mouse = computed(() => props.step === 2)
const keyboardFields = [{ name: 'nombre', value: '"Teclado"' }, { name: 'precio', value: '25' }]
const mouseFields = [{ name: 'nombre', value: '"Ratón"' }, { name: 'precio', value: '12' }]
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-4">
    <RCode :code="code" :title="step === 5 ? 'Tu aplicación Spring' : 'Dentro de Producto'" :highlight="highlight" />
    <div class="grid min-h-28 grid-cols-2 items-stretch gap-4">
      <ObjectCard
        v-if="step >= 1 && step <= 4"
        :key="mouse ? 'm' : 'k'"
        class="rt-appear"
        :name="mouse ? 'raton' : 'teclado'"
        :color="mouse ? 'pink' : 'cyan'"
        :fields="mouse ? mouseFields : keyboardFields"
      />
      <RTerminal
        v-if="step >= 1 && step <= 4"
        :title="step >= 3 ? 'Resultado' : 'Pantalla'"
        :lines="[{ text: call, kind: 'cmd' }, ...(result ? [{ text: result, kind: step >= 3 ? 'ok' : 'out' }] : [])]"
        :rows="2"
      />
    </div>
  </div>
</template>
