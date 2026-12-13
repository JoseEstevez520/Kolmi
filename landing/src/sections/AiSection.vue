<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { siClaude, siCursor, siGithubcopilot, siGooglegemini, siModelcontextprotocol } from 'simple-icons'
import LandingSection from '../components/LandingSection.vue'
import RichParas from '../components/RichParas.vue'
import { copy } from '../i18n.js'

// The MCP, told as the trailer tells it: one line that says Kolmi has an MCP server, then half and
// half: MCP with the AIs that plug into it on one side, and your own AI on the other, answering. How to
// connect lives in the app and in docs/mcp.md (Jose, 2026-11-23: the command here was too much;
// 2026-12-13: less text, more to see, page and console side by side, and the console a real
// terminal window with the three Mac buttons, light like the page, both halves the same height).

// Clients that take a bearer token (docs/mcp.md), in the text's colour: colour only carries meaning.
const AIS = [siClaude, siGooglegemini, siCursor, siGithubcopilot]

// The conversation comes in line by line once the section is in view.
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
  <LandingSection id="ai" :title="copy.ai.title">
    <RichParas :text="copy.ai.body" />
    <div class="grid items-stretch gap-6 md:grid-cols-2">
      <!-- MCP, and under it the AIs that can plug into it, and many more. -->
      <figure class="mcp" role="img" :aria-label="copy.ai.visual">
        <!-- Two equal halves, so the divider sits at the centre, right above the middle wire. -->
        <div class="hub" aria-hidden="true">
          <span class="half start"><img src="/logo.svg" alt="" class="kolmi" /><span class="hub-name">Kolmi</span></span>
          <span class="sep" />
          <span class="half end"><svg viewBox="0 0 24 24" class="mcp-logo"><path :d="siModelcontextprotocol.path" /></svg><span class="hub-name">MCP</span></span>
        </div>
        <svg class="wires" viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true">
          <!-- Each wire leaves the pill from its own point, so they don't pile up under it. -->
          <path v-for="(x, i) in [10, 30, 50, 70, 90]" :key="x" :d="`M${42 + i * 4} 0 C${42 + i * 4} 22, ${x} 18, ${x} 40`" />
        </svg>
        <div class="ais" aria-hidden="true">
          <span v-for="ai in AIS" :key="ai.title" class="ai">
            <span class="tile"><svg viewBox="0 0 24 24"><path :d="ai.path" /></svg></span>
            {{ ai.title === 'Google Gemini' ? 'Gemini' : ai.title === 'GitHub Copilot' ? 'Copilot' : ai.title }}
          </span>
          <span class="ai more">
            <span class="tile">+</span>
            {{ copy.ai.more }}
          </span>
        </div>
      </figure>
      <!-- Your AI, in a terminal window of its own. -->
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
    </div>
  </LandingSection>
</template>

<style scoped>
.mcp {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  margin: 0;
  padding: 2rem 1.25rem 1.6rem;
  border-radius: 1.8rem;
  background: var(--color-bg-subtle);
}
.hub {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 0.9rem;
  padding: 0.6rem 1.1rem;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  background: var(--color-surface-raised);
}
.half {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}
.half.start {
  justify-content: flex-end;
}
.kolmi {
  width: 1.7rem;
  height: 1.7rem;
}
.hub-name {
  font-size: 1.05rem;
  font-weight: 650;
  letter-spacing: -0.01em;
  color: var(--color-fg);
}
.sep {
  width: 1px;
  height: 1.3rem;
  background: var(--color-border-strong);
}
.mcp-logo {
  width: 1.45rem;
  height: 1.45rem;
  fill: var(--color-fg);
}
/* Curves from the hub down to each AI; a slow flow runs along them. */
.wires {
  display: block;
  width: 100%;
  height: 4.2rem;
  margin-top: -1px;
  overflow: visible;
}
.wires path {
  fill: none;
  stroke: var(--color-border-strong);
  stroke-width: 1.25;
  stroke-dasharray: 3 5;
  vector-effect: non-scaling-stroke;
  animation: flow 1.6s linear infinite;
}
@keyframes flow {
  to {
    stroke-dashoffset: -16;
  }
}
@media (prefers-reduced-motion: reduce) {
  .wires path {
    animation: none;
  }
}
.ais {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  width: 100%;
}
.ai {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.78rem;
  font-weight: 550;
  color: var(--color-fg-secondary);
  text-align: center;
}
.tile {
  display: grid;
  place-items: center;
  width: 3.1rem;
  height: 3.1rem;
  border: 1px solid var(--color-border);
  border-radius: 1rem;
  background: var(--color-surface-raised);
}
.tile svg {
  width: 1.6rem;
  height: 1.6rem;
  fill: var(--color-fg);
}
.more .tile {
  border-style: dashed;
  background: transparent;
  font-size: 1.4rem;
  font-weight: 400;
  color: var(--color-fg-muted);
}
.more {
  color: var(--color-fg-muted);
}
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
