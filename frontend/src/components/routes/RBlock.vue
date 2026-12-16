<script setup>
import { computed, nextTick, provide, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from 'elastic-ui'
import { Check, ChevronDown, Lightbulb, Lock } from '@lucide/vue'
import { markExerciseAssisted } from '../../lib/routeContext.js'
import { GATE, useReader } from './reader.js'
import RCode from './RCode.vue'
import RText from './RText.vue'
import { scrollToEl } from './scroll.js'
import './routes.css'

// One block of a page: it takes the screen, centred, and says how it is laid out. With `gate`
// it is an exercise that closes what follows: the next blocks do not appear until it is done.
const props = defineProps({
  id: { type: String, required: true },
  title: { type: String, required: true },
  layout: { type: String, default: 'center' }, // center | split | figure | wide | ex
  gate: { type: String, default: '' }, // the exercise id that closes what follows
  optional: { type: Boolean, default: false }, // with a gate: it is kept and counted, but closes nothing
  total: { type: Number, default: 1 }, // how many things to do in the exercise
  heading: { type: String, default: '' },
  kind: { type: String, default: '' },
  icon: { type: [Object, Function], default: null },
  color: { type: String, default: 'blue' },
})

const { t } = useI18n()
const reader = useReader()
const me = reader.register({
  id: props.id,
  title: props.title,
  gate: props.gate ? { id: props.gate, total: props.total } : null,
  optional: props.optional,
})
const open = computed(() => reader.isOpen(me.index))
const next = computed(() => reader.blocks[me.index + 1])
const solution = ref(null)
const showingSolution = ref(false)
watch(solution, () => (showingSolution.value = false))

function setSolution(value) {
  const list = (Array.isArray(value) ? value : value ? [value] : [])
    .map((item) => (typeof item === 'string' ? { lines: [item] } : item))
    .filter((item) => item && (item.code || item.lines?.length || item.ask))
  solution.value = list.length ? list : null
}

function toggleSolution() {
  showingSolution.value = !showingSolution.value
  if (showingSolution.value && props.gate) markExerciseAssisted(props.gate)
}

provide(
  GATE,
  reactive({
    setSolution,
    id: props.gate,
    total: props.total,
    done: computed(() => me.done),
    setCount(n) {
      me.count = Math.max(me.count, n)
      if (me.count >= props.total) this.solve()
    },
    wrong() {
      me.attempted = true
      if (!me.done) reader.report(props.gate, false)
    },
    solve() {
      if (me.done) return
      me.done = true
      reader.report(props.gate, true)
      // The next block appears below; bring it into view after the feedback has been read.
      setTimeout(async () => {
        await nextTick()
        scrollToEl(next.value?.el)
      }, 1100)
    },
  }),
)

const inner = computed(
  () =>
    ({
      center: 'w-full max-w-xl text-left',
      wide: 'w-full max-w-4xl',
      split: 'grid w-full max-w-4xl items-center gap-10 md:grid-cols-2',
      figure: 'w-full max-w-3xl',
      ex: 'w-full max-w-2xl',
    })[props.layout] || 'w-full max-w-xl',
)
const left = computed(() => Math.max(0, props.total - me.count))
</script>

<template>
  <section
    v-if="open"
    :ref="(el) => (me.el = el)"
    :data-block="id"
    data-snap
    class="rt-prose flex min-h-[calc(100dvh-3.5rem)] scroll-mt-14 items-center justify-center px-5 py-12"
  >
    <div :class="inner">
      <!-- An exercise's card. With a heading and no gate it is optional: it closes nothing. -->
      <div v-if="gate || heading" :class="`rt-${color} rt-gate rounded-[22px] bg-bg-muted p-5 sm:p-6`">
        <div class="mb-3 flex items-center gap-3">
          <span v-if="icon" class="rt-ico rt-ink"><component :is="icon" aria-hidden="true" /></span>
          <div class="min-w-0">
            <h2 class="!mb-0 !text-xl">{{ heading || title }}</h2>
            <div v-if="kind" class="text-label text-fg-muted">{{ kind }}</div>
          </div>
          <div class="ml-auto flex flex-none items-center gap-1.5">
            <span v-if="me.done" class="inline-flex items-center gap-1.5 text-label font-medium text-success">
              <Check class="size-4" aria-hidden="true" />{{ t('routes.reader.done') }}
            </span>
            <span v-else-if="gate && total > 1" class="flex-none whitespace-nowrap rounded-full bg-bg px-3 py-0.5 font-mono text-label text-fg-muted">
              {{ me.count }} / {{ total }}
            </span>
            <span v-if="optional && !me.done" class="flex-none whitespace-nowrap rounded-full bg-bg px-3 py-0.5 text-label text-fg-secondary">
              {{ t('routes.reader.optional') }}
            </span>
            <Button
              v-if="solution"
              variant="ghost"
              size="icon"
              class="size-7"
              :icon="Lightbulb"
              :aria-label="showingSolution ? t('routes.reader.hideSolution') : t('routes.reader.showSolution')"
              :title="showingSolution ? t('routes.reader.hideSolution') : t('routes.reader.showSolution')"
              :aria-expanded="showingSolution"
              @click="toggleSolution"
            />
          </div>
        </div>
        <slot />
        <div
          v-if="showingSolution && solution"
          class="rt-appear mt-4 grid gap-2 rounded-[14px] bg-bg px-4 py-3 text-label"
          role="region"
          :aria-label="t('routes.reader.solution')"
        >
          <template v-for="(item, i) in solution" :key="i">
            <div v-if="item.ask" class="text-meta text-fg-muted"><RText :text="item.ask" /></div>
            <div v-for="(line, j) in item.lines || []" :key="j" class="whitespace-pre-wrap text-fg"><RText :text="line" /></div>
            <RCode v-if="item.code" :code="item.code" :lang="item.lang || 'java'" :title="item.title" class="rt-small !bg-bg-muted" />
          </template>
        </div>
        <div
          v-if="gate && next"
          class="mt-4 flex items-center gap-2.5 rounded-[14px] px-4 py-3 text-label"
          :class="me.done ? 'bg-success/15 text-fg' : optional ? 'bg-bg text-fg-secondary' : 'border-2 border-dashed border-bg-inset text-fg-muted'"
          role="status"
        >
          <Check v-if="me.done" class="size-4 text-success" aria-hidden="true" />
          <ChevronDown v-else-if="optional" class="size-4" aria-hidden="true" />
          <Lock v-else class="size-4" aria-hidden="true" />
          <span v-if="me.done">{{ t('routes.reader.next', { title: next.title }) }}</span>
          <span v-else-if="optional">{{ t('routes.reader.optionalNext', { title: next.title }) }}</span>
          <span v-else>{{ t('routes.reader.gateLeft', { n: left }) }}</span>
        </div>
      </div>
      <slot v-else />
    </div>
  </section>
</template>
