<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'

// Where a mark goes: right before the thing it marks.
const props = defineProps({ step: { type: Number, required: true } })
const tienda = `@RestController
public class Tienda {

    @GetMapping("/oferta")
    String oferta() {
        return "Oferta";
    }
}`
const stacked = `@RestController
@SpringBootApplication
public class MiApp {
    …
}`
const code = computed(() => (props.step === 3 ? stacked : tienda))
const highlight = computed(() => ['1', '4', '1,4', '1,2'][props.step])
const says = [
  { text: 'marca la clase', at: '1/8' },
  { text: 'marca el método', at: '4/8' },
  { text: 'cada una, lo que tiene debajo', at: '' },
  { text: 'una cosa puede llevar varias', at: '' },
]
</script>

<template>
  <div class="mx-auto grid max-w-2xl items-center gap-4 sm:grid-cols-[1.5fr_1fr]">
    <RCode :code="code" :highlight="highlight" :title="step === 3 ? 'MiApp.java' : 'Tienda.java'" />
    <div :key="step" class="rt-appear rt-part rt-amber px-4 py-4 text-center font-semibold">{{ says[step].text }}</div>
  </div>
</template>
