<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

// A set of tasks as tiles, each with its colored icon. With `before` and `after` each tile carries a tag, and when the
// grid comes on screen the tiles turn from one to the other, one after another.
defineProps({
  tasks: { type: Array, required: true }, // [{ icon, color, text }]
  before: { type: String, default: '' },
  after: { type: String, default: '' },
  columns: { type: String, default: 'grid-cols-2 sm:grid-cols-3' },
})
const root = ref(null)
const seen = ref(false)
let observer
onMounted(() => {
  observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry.isIntersecting) return
      seen.value = true
      observer.disconnect()
    },
    { threshold: 0.6 },
  )
  observer.observe(root.value)
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div ref="root" class="grid gap-3" :class="columns">
    <div
      v-for="(task, i) in tasks"
      :key="task.text"
      class="rt-task relative flex min-h-28 flex-col gap-2.5 rounded-[18px] bg-bg-muted p-4"
      :class="[`rt-${task.color}`, after && seen && 'rt-flipped']"
      :style="{ '--i': i }"
    >
      <span class="rt-ico rt-ink"><component :is="task.icon" aria-hidden="true" /></span>
      <b class="font-semibold leading-snug">{{ task.text }}</b>
      <span v-if="before" class="rt-tag">{{ after && seen ? after : before }}</span>
    </div>
  </div>
</template>
