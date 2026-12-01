<script setup>
import { computed, ref } from 'vue'
import RBrowser from '../RBrowser.vue'
import RCode from '../RCode.vue'

// Choose the mark of the class and what the method returns, and see what the browser gets. The
// code, the two choices and what comes back for each pair come from the lesson.
const props = defineProps({
  marks: { type: Array, required: true },
  returns: { type: Array, required: true },
  template: { type: String, required: true }, // code with {mark} and {value}
  file: { type: String, default: '' },
  url: { type: String, default: '' },
  highlight: { type: String, default: '' },
  outcomes: { type: Array, required: true }, // [{ mark, value, kind: text|page|error, text, note }]
})
const mark = ref(props.marks[0])
const value = ref(props.returns[0])
const code = computed(() => props.template.replace('{mark}', mark.value).replace('{value}', value.value))
const result = computed(() => props.outcomes.find((o) => o.mark === mark.value && o.value === value.value) || { kind: 'text', text: '', note: '' })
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
      <RCode :code="code" :title="file" :highlight="highlight" />
      <div :key="`${mark}${value}`" class="rt-appear rt-blue">
        <RBrowser :url="url" lit>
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
