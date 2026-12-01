<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ChevronDown } from '@lucide/vue'
import { useReader } from './reader.js'
import { HEADER_PX, scrollToEl, stepBy } from './scroll.js'
import RText from './RText.vue'
import './routes.css'

// A block told in steps, as a video would: the figure stays on screen and changes with what is
// said. Each scroll rests on the next step, so the page moves the way it does between blocks.
// The figure is the default slot, and gets `step` (from 0).
const props = defineProps({
  id: { type: String, required: true },
  title: { type: String, required: true },
  says: { type: Array, required: true }, // what is said at each step (RText marks)
})

const reader = useReader()
const me = reader.register({ id: props.id, title: props.title, gate: null, steps: props.says.length })
const open = computed(() => reader.isOpen(me.index))
const step = ref(0)
const root = ref(null)
const anchors = ref([])

watch(step, (s) => (me.step = s))
watch(root, (el) => (me.el = el))

function onScroll() {
  const el = root.value
  if (!el) return
  const size = el.offsetHeight / props.says.length
  const at = Math.round((HEADER_PX - el.getBoundingClientRect().top) / size)
  step.value = Math.min(Math.max(at, 0), props.says.length - 1)
}
onMounted(() => {
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('resize', onScroll)
  onScroll()
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('resize', onScroll)
})

const goStep = (i) => scrollToEl(anchors.value[i])
</script>

<template>
  <section v-if="open" ref="root" :data-block="id" class="rt-prose rt-scene relative" :style="{ '--steps': says.length }">
    <div
      v-for="(_, i) in says"
      :key="i"
      :ref="(el) => (anchors[i] = el)"
      data-snap
      class="rt-anchor"
      :style="{ '--i': i }"
      aria-hidden="true"
    />
    <div class="rt-stage">
      <div class="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center">
        <header class="w-full text-center">
          <h2 class="!mb-2 !text-[1.5rem]">{{ title }}</h2>
          <div class="rt-says" aria-live="polite">
            <p v-for="(s, i) in says" :key="i" :class="i === step ? 'rt-say-on' : 'rt-say-off'" :aria-hidden="i !== step"><RText :text="s" /></p>
          </div>
        </header>
        <div class="flex w-full flex-1 items-center justify-center">
          <div class="w-full"><slot :step="step" /></div>
        </div>
      </div>
      <nav class="flex flex-none items-center justify-center gap-3">
        <span class="flex items-center gap-1.5">
          <button
            v-for="(_, i) in says"
            :key="i"
            type="button"
            class="h-2 rounded-full transition-all duration-300 focus-visible:outline-2 focus-visible:outline-fg"
            :class="i === step ? 'w-6 bg-fg' : 'w-2 bg-bg-inset hover:bg-fg-muted'"
            :aria-label="`${title}: ${i + 1} / ${says.length}`"
            :aria-current="i === step ? 'step' : undefined"
            @click="goStep(i)"
          />
        </span>
        <button
          type="button"
          class="grid size-9 place-items-center rounded-full bg-bg-muted hover:bg-bg-inset focus-visible:outline-2 focus-visible:outline-fg"
          aria-label="Siguiente"
          @click="stepBy(1)"
        ><ChevronDown class="size-5" aria-hidden="true" /></button>
      </nav>
    </div>
  </section>
</template>
