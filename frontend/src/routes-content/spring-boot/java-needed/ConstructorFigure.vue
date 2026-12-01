<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'
import ObjectCard from './ObjectCard.vue'

// An object born empty, and one that its constructor leaves ready.
const props = defineProps({ step: { type: Number, required: true } })
const empty = `Producto cable = new Producto();
cable.presentar();`
const klass = `public class Producto {
    String nombre;
    int precio;

    public Producto(String nombre, int precio) {
        this.nombre = nombre;
        this.precio = precio;
    }
}`
const made = `Producto cable = new Producto("Cable", 5);`
const fail = [
  { text: 'new Producto()', kind: 'cmd' },
  { text: 'No compila: el constructor pide un String y un int', kind: 'err' },
]
const fields = computed(() =>
  props.step === 0
    ? [{ name: 'nombre', value: 'null' }, { name: 'precio', value: '0' }]
    : [{ name: 'nombre', value: '"Cable"', changed: true }, { name: 'precio', value: '5', changed: true }],
)
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-4">
    <RCode v-if="step === 0" :code="empty" class="rt-appear" />
    <RCode v-else-if="step <= 2" :code="klass" title="Producto.java" :highlight="step === 1 ? '5-8' : '6-7'" />
    <RCode v-else :code="made" class="rt-appear" />
    <!-- The room under the code is only kept when something goes in it. -->
    <div class="grid grid-cols-2 gap-4" :class="step === 1 || step === 2 ? '' : 'min-h-28'">
      <ObjectCard v-if="step === 0 || step >= 3" :key="step === 0 ? 'e' : 'f'" name="cable" type="Producto" :fields="fields" class="rt-appear" />
      <RTerminal v-if="step === 0" title="Pantalla" :lines="[{ text: 'Soy null', kind: 'err' }]" :rows="1" />
      <RTerminal v-if="step === 4" :lines="fail" :rows="2" />
    </div>
  </div>
</template>
