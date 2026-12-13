<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useCopy } from '../i18n.js'

// Your AI, in a terminal window of its own, in "Your own AI, connected". The conversation comes in
// line by line once the section is in view, hence an island; the text is in the built page anyway.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

const LINES = 4 // question, tool call, two lines of answer
const shown = ref(0)
const root = ref(null)
let observer = null
const timers = []

onMounted(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    shown.value = LINES
    return
  }
  observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry.isIntersecting) return
      observer.disconnect()
      ;[250, 1100, 1900, 2500].forEach((ms, i) => timers.push(setTimeout(() => (shown.value = i + 1), ms)))
    },
    { rootMargin: '-20% 0px -20% 0px' },
  )
  observer.observe(root.value)
})
onBeforeUnmount(() => {
  observer?.disconnect()
  timers.forEach(clearTimeout)
})
</script>

<template>
  <div ref="root" class="term" role="img" :aria-label="`${copy.ai.terminal.question} ${copy.ai.terminal.answer.join(' ')}`">
    <div class="bar" aria-hidden="true">
      <span class="dot red" /><span class="dot yellow" /><span class="dot green" />
      <span class="where">{{ copy.ai.terminal.title }}</span>
      <span class="status">{{ copy.ai.terminal.status }}</span>
    </div>
    <div class="body" aria-hidden="true">
      <p class="ln q" :class="{ in: shown >= 1 }">{{ copy.ai.terminal.question }}</p>
      <p class="ln tool" :class="{ in: shown >= 2 }">{{ copy.ai.terminal.tool }}</p>
      <p class="ln a" :class="{ in: shown >= 3 }">{{ copy.ai.terminal.answer[0] }}</p>
      <p class="ln strong" :class="{ in: shown >= 4 }">{{ copy.ai.terminal.answer[1] }}</p>
    </div>
  </div>
</template>

<style scoped>
.term {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid var(--color-border);
  border-radius: 1.8rem;
  background: var(--color-surface-raised);
  font-family: var(--font-mono);
  font-size: 0.85rem;
  line-height: 1.7;
  color: var(--color-fg);
}
.bar {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.85rem 1.1rem;
  border-bottom: 1px solid var(--color-border);
  background: var(--color-bg-subtle);
  font-size: 0.75rem;
  color: var(--color-fg-muted);
}
.dot {
  width: 0.72rem;
  height: 0.72rem;
  border-radius: 999px;
}
.red {
  background: #ff5f57;
}
.yellow {
  background: #febc2e;
}
.green {
  background: #28c840;
}
.where {
  margin-left: 0.6rem;
}
.status {
  margin-left: auto;
  color: var(--color-success);
}
.status::before {
  content: '● ';
}
.body {
  flex: 1;
  padding: 1.3rem 1.4rem 1.5rem;
}
.ln {
  margin: 0;
  opacity: 0;
  transform: translateY(4px);
  transition:
    opacity 400ms ease,
    transform 400ms ease;
}
.ln.in {
  opacity: 1;
  transform: none;
}
.q::before {
  content: '❯ ';
  color: #c9820f;
}
.tool {
  color: var(--color-fg-muted);
}
.tool::before {
  content: '● ';
  color: var(--color-success);
}
.a {
  margin-top: 0.9rem;
}
.strong {
  font-weight: 700;
}
</style>
