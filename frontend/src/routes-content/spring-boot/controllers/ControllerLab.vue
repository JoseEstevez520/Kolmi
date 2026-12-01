<script setup>
import { computed, ref } from 'vue'
import RBrowser from '../../../components/routes/RBrowser.vue'
import RCode from '../../../components/routes/RCode.vue'

// Choose the mark of the class and what the method returns, and see what the browser gets. There
// is a page called inicio in templates.
const marks = ['@RestController', '@Controller']
const returns = ['"Hola"', '"inicio"']
const mark = ref(marks[0])
const value = ref(returns[0])
const code = computed(() => `${mark.value}
public class Paginas {

    @GetMapping("/p")
    String p() {
        return ${value.value};
    }
}`)
// What comes back for each choice.
const result = computed(() => {
  if (mark.value === '@RestController') return { kind: 'text', text: value.value.replaceAll('"', ''), note: 'El texto, tal cual, con 200' }
  if (value.value === '"inicio"') return { kind: 'page', text: 'Bienvenida', note: 'La página templates/inicio.html, con 200' }
  return { kind: 'error', text: '500', note: 'No hay ninguna página llamada «Hola»' }
})
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-4">
    <div class="grid gap-2 sm:grid-cols-2">
      <div class="flex justify-center gap-1.5" role="group" aria-label="Marca de la clase">
        <button v-for="m in marks" :key="m" type="button" class="rt-btn font-mono !px-3" :class="mark === m && 'rt-btn-solid'" :aria-pressed="mark === m" @click="mark = m">{{ m }}</button>
      </div>
      <div class="flex justify-center gap-1.5" role="group" aria-label="Lo que devuelve">
        <button v-for="v in returns" :key="v" type="button" class="rt-btn font-mono !px-3" :class="value === v && 'rt-btn-solid'" :aria-pressed="value === v" @click="value = v">return {{ v }}</button>
      </div>
    </div>
    <div class="grid items-center gap-4 sm:grid-cols-[1.2fr_1fr]">
      <RCode :code="code" title="Paginas.java" highlight="1,6" />
      <div :key="`${mark}${value}`" class="rt-appear rt-blue">
        <RBrowser url="localhost:8080/p" lit>
          <div class="grid h-20 place-items-center text-center">
            <span v-if="result.kind === 'error'" class="text-2xl font-bold text-danger">{{ result.text }}</span>
            <span v-else class="text-2xl font-bold">{{ result.text }}</span>
          </div>
        </RBrowser>
        <p class="!mb-0 mt-2 text-center text-label text-fg-secondary">{{ result.note }}</p>
      </div>
    </div>
  </div>
</template>
