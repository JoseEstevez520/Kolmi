<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import ObjectCard from './ObjectCard.vue'

// Each «new» makes an object of its own; the dot reaches into one of them.
const props = defineProps({ step: { type: Number, required: true } })
const programs = [
  ['// Todavía no se ha creado nada'],
  ['Producto teclado = new Producto();'],
  ['Producto teclado = new Producto();', 'teclado.nombre = "Teclado";', 'teclado.precio = 25;'],
  ['Producto teclado = new Producto();', 'teclado.nombre = "Teclado";', 'teclado.precio = 25;', 'Producto raton = new Producto();', 'raton.nombre = "Ratón";'],
  ['Producto teclado = new Producto();', 'teclado.nombre = "Teclado";', 'teclado.precio = 25;', 'Producto raton = new Producto();', 'raton.nombre = "Ratón";', 'raton.precio = 12;'],
]
const marked = ['', '1', '2-3', '4-5', '6']
const keyboard = computed(() => [
  { name: 'nombre', value: props.step >= 2 ? '"Teclado"' : 'null', changed: props.step === 2 },
  { name: 'precio', value: props.step >= 2 ? '25' : '0', changed: props.step === 2 },
])
const mouse = computed(() => [
  { name: 'nombre', value: '"Ratón"', changed: props.step === 3 },
  { name: 'precio', value: props.step >= 4 ? '12' : '0', changed: props.step === 4 },
])
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-4">
    <div class="h-44">
      <RCode :code="programs[step].join('\n')" :highlight="marked[step]" />
    </div>
    <div class="grid h-28 grid-cols-2 gap-4">
      <ObjectCard name="teclado" type="Producto" :fields="keyboard" class="rt-move" :class="step >= 1 ? '' : 'rt-gone'" />
      <ObjectCard name="raton" type="Producto" color="pink" :fields="mouse" class="rt-move" :class="step >= 3 ? '' : 'rt-gone'" />
    </div>
  </div>
</template>
