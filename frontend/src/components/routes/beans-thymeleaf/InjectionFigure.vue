<script setup>
import { computed } from 'vue'
import { Box } from '@lucide/vue'
import RCode from '../RCode.vue'

// Spring creating a bean: it reads the constructor, looks in the container for what it asks, and
// passes it in. Its data: { code, title, highlights: [per step], container, first: { name, note },
// second: { name, notes: [step 0, before the move, after the move] }, order: [two lines], travelling }
const props = defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
const highlight = computed(() => props.data.highlights[props.step] ?? '')
// The first bean, on its way from the container to the constructor.
const moved = computed(() => props.step >= 3)
const order = computed(() => props.step === 4)
const secondNote = computed(() => (props.step === 0 ? props.data.second.notes[0] : moved.value ? props.data.second.notes[2] : props.data.second.notes[1]))
</script>

<template>
  <div class="relative grid items-center gap-5 md:grid-cols-[1.4fr_1fr]">
    <RCode :code="data.code" :title="data.title" :highlight="highlight" />
    <div class="rt-part rt-green flex min-h-52 flex-col gap-3 px-4 py-4">
      <div class="flex items-center gap-2 font-semibold"><Box class="size-5 rt-ink" aria-hidden="true" />{{ data.container }}</div>
      <div class="rt-part rt-cyan rt-move flex items-center gap-2 !rounded-xl px-3 py-2.5" :class="[step === 2 ? 'rt-lit' : '', moved ? 'opacity-30' : '']">
        <span class="font-mono font-semibold">{{ data.first.name }}</span><span class="ml-auto text-meta text-fg-muted">{{ data.first.note }}</span>
      </div>
      <div class="rt-part rt-violet rt-move flex items-center gap-2 !rounded-xl px-3 py-2.5" :class="[step === 1 ? 'rt-lit' : '', step === 0 && 'rt-faded']">
        <span class="font-mono font-semibold">{{ data.second.name }}</span><span class="ml-auto text-meta text-fg-muted">{{ secondNote }}</span>
      </div>
      <div class="rt-move grid gap-1 font-mono text-label" :class="order ? '' : 'rt-gone'">
        <span class="rt-appear">{{ data.order[0] }}</span><span class="rt-appear" style="animation-delay: .4s">{{ data.order[1] }}</span>
      </div>
    </div>
    <!-- What travels: the bean that goes into the constructor. -->
    <span
      class="rt-part rt-cyan rt-move pointer-events-none absolute !rounded-xl px-3 py-1.5 font-mono text-label font-semibold"
      :class="moved && step < 4 ? 'rt-lit' : ''"
      :style="moved ? { left: '24%', top: '38%', opacity: step === 4 ? 0 : 1 } : { left: '82%', top: '37%', opacity: 0 }"
    >{{ data.first.name }}</span>
  </div>
</template>
