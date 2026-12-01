<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'

// The first program, line by line, with what each line writes.
const props = defineProps({ step: { type: Number, required: true } })
const code = `public class Hola {
    public static void main(String[] args) {
        System.out.println("Hola");
        System.out.println("Esto es Java");
    }
}`
const highlight = computed(() => ['', '1,6', '2', '3', '4', '1,2,5,6'][props.step])
const out = computed(() => {
  const lines = []
  if (props.step >= 3) lines.push({ text: 'Hola' })
  if (props.step >= 4) lines.push({ text: 'Esto es Java' })
  return lines
})
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-3">
    <RCode :code="code" title="Hola.java" :highlight="highlight" />
    <RTerminal :lines="out" title="Pantalla" :rows="2" />
  </div>
</template>
