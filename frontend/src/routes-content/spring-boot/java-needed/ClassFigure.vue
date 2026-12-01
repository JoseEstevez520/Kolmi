<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'

// Loose data, and the class that puts together what belongs together.
const props = defineProps({ step: { type: Number, required: true } })
const one = `String nombre = "Teclado";
int precio = 25;
boolean disponible = true;`
const kinds = [
  { type: 'String', means: 'un texto', color: 'green' },
  { type: 'int', means: 'un número entero', color: 'blue' },
  { type: 'boolean', means: 'sí o no: true o false', color: 'violet' },
]
const loose = ['nombre1', 'precio1', 'nombre2', 'precio2', 'nombre3', 'precio3']
const klass = `public class Producto {
    String nombre;
    int precio;
}`
const mark = computed(() => (props.step === 2 ? '2-3' : ''))
</script>

<template>
  <div class="relative h-80">
    <div class="rt-move absolute inset-0 flex flex-col justify-center gap-4" :class="step === 0 ? '' : 'rt-gone'">
      <RCode :code="one" class="mx-auto max-w-md" />
      <div class="grid grid-cols-3 gap-3">
        <div v-for="k in kinds" :key="k.type" class="rt-part px-3 py-3 text-center" :class="`rt-${k.color}`">
          <div class="font-mono font-semibold rt-ink">{{ k.type }}</div>
          <div class="text-label text-fg-secondary">{{ k.means }}</div>
        </div>
      </div>
    </div>
    <div class="rt-move absolute inset-0 flex items-center justify-center" :class="step === 1 ? '' : 'rt-gone'">
      <div class="flex max-w-lg flex-wrap justify-center gap-3">
        <span v-for="(v, i) in loose" :key="v" class="rt-part rt-grey px-4 py-2.5 font-mono font-semibold" :style="{ transform: `rotate(${[-5, 4, 2, -3, 6, -2][i]}deg) translateY(${[0, 14, -10, 8, -6, 10][i]}px)` }">{{ v }}</span>
      </div>
    </div>
    <div class="rt-move absolute inset-0 flex items-center justify-center" :class="step === 2 ? '' : 'rt-gone'">
      <RCode :code="klass" title="Producto.java" :highlight="mark" class="max-w-md" />
    </div>
  </div>
</template>
