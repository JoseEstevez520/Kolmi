<script setup>
import { Check, Lock, Users } from '@lucide/vue'
import LandingSection from '../components/LandingSection.vue'
import RichText from '../components/RichText.vue'
import { useCopy } from '../i18n.js'

// How the pass works, still (Jose, 2026-12-13: the replay felt like one more animation; keep the
// agent chips): last night's pass as a finished log on a rail, and beside it the two ends, the raw
// notes as their authors left them and the page the class reads. No JavaScript: plain HTML in the
// built page.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)
</script>

<template>
  <LandingSection id="how" :title="copy.how.title">
    <p class="text-lg text-fg-muted">{{ copy.how.lead }}</p>

    <div class="grid items-stretch gap-4 md:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
      <ol class="card log" :aria-label="copy.how.logLabel">
        <li v-for="(line, i) in copy.how.log" :key="i" :class="{ done: i === copy.how.log.length - 1 }">
          <time class="time">{{ line.time }}</time>
          <span class="dot" aria-hidden="true"><Check v-if="i === copy.how.log.length - 1" class="size-3" /></span>
          <div class="min-w-0">
            <p class="what"><RichText :text="line.what" /></p>
            <p class="det">{{ line.detail }}</p>
          </div>
        </li>
      </ol>

      <div class="flex flex-col gap-4">
        <div class="card side">
          <p class="label"><Lock class="size-4" aria-hidden="true" />{{ copy.how.raw.title }}</p>
          <div class="flex flex-col gap-2">
            <p v-for="(n, i) in copy.how.raw.notes" :key="i" class="note" :class="n.by === copy.how.raw.notes[0].by ? 'a' : 'b'">
              <span class="who">{{ n.by }}</span>{{ n.text }}<s v-if="n.cut" class="cut">{{ n.cut }}</s>
            </p>
          </div>
          <p class="sees">{{ copy.how.raw.sees }}</p>
        </div>

        <div class="card side shared">
          <p class="label"><Users class="size-4" aria-hidden="true" />{{ copy.how.page.title }}</p>
          <p class="sees">{{ copy.how.page.sees }}</p>
        </div>
      </div>
    </div>

  </LandingSection>
</template>

<style scoped>
.card {
  border-radius: 1.5rem;
  background: var(--color-bg-subtle);
}

/* The log: time, a dot on one rail, then what happened. One line height for all three columns, so
   the time, the dot and the first line of text share a baseline. */
.log {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 1.5rem 1.25rem;
}
@media (min-width: 640px) {
  .log {
    padding: 1.75rem 2rem;
  }
}
.log li {
  position: relative;
  display: grid;
  grid-template-columns: 2.75rem 1rem minmax(0, 1fr);
  column-gap: 1rem;
  padding-bottom: 1.35rem;
  line-height: 1.6rem;
}
.log li:last-child {
  padding-bottom: 0;
}
/* The rail runs from each dot down to the next one. */
.log li:not(:last-child)::after {
  content: '';
  position: absolute;
  top: 1.2rem;
  bottom: -0.4rem;
  left: calc(2.75rem + 1rem + 0.5rem - 0.5px);
  width: 1px;
  background: var(--color-border);
}
.time {
  font-size: 0.8rem;
  font-variant-numeric: tabular-nums;
  text-align: right;
  color: var(--color-fg-muted);
}
.dot {
  display: grid;
  place-items: center;
  width: 0.55rem;
  height: 0.55rem;
  margin: 0.525rem auto 0;
  border-radius: 999px;
  background: var(--color-fg-muted);
  opacity: 0.45;
}
.done .dot {
  width: 1.1rem;
  height: 1.1rem;
  margin-top: 0.25rem;
  background: #f0b43c;
  color: #fff;
  opacity: 1;
}
.what {
  font-weight: 500;
  color: var(--color-fg);
}
.done .what {
  font-weight: 600;
  color: #6b4a0f;
}
.det {
  font-size: 0.875rem;
  line-height: 1.4;
  color: var(--color-fg-muted);
}

/* The two ends: what the authors left, and what the class reads. */
.side {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 0.85rem;
  padding: 1.4rem 1.5rem;
}
.label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--color-fg);
}
.note {
  align-self: flex-start;
  padding: 0.4rem 0.75rem;
  border-radius: 0.8rem;
  font-size: 0.875rem;
  color: var(--color-fg);
}
.note.a {
  background: #fdf0cf;
}
.note.b {
  background: var(--color-bg-muted);
}
.who {
  margin-right: 0.4rem;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--color-fg-muted);
}
.cut {
  margin-left: 0.35rem;
  color: #c2412d;
  text-decoration-thickness: 2px;
}
.side:not(.shared) .sees {
  margin-top: auto;
}
.sees {
  font-size: 0.875rem;
  color: var(--color-fg-muted);
}
.shared {
  flex: none;
  gap: 0.35rem;
  background: #fdf3d8;
}
</style>
