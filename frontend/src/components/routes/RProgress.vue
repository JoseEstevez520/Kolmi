<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from 'elastic-ui'
import { Check, ChevronDown, Lock, Maximize2, Minimize2, X } from '@lucide/vue'
import { useIdleChrome } from '../../lib/idleChrome.js'
import { toggleZen, zen } from '../../lib/zen.js'

// The bar of the reader, in the app header's row: how far along the page you are, and a map of its
// blocks. Only the progress stays on screen; in full screen the controls show when the pointer
// reaches for them, as the ones for writing a note do.
const props = defineProps({
  blocks: { type: Array, required: true },
  current: { type: Number, default: 0 },
  open: { type: Function, required: true }, // index -> is that block open?
  backTo: { type: String, required: true },
  title: { type: String, default: '' },
})
const emit = defineEmits(['go'])
const { t } = useI18n()
const map = ref(false)
const total = computed(() => props.blocks.length)
const status = (b, i) => (!props.open(i) ? 'locked' : i < props.current || b.done ? 'done' : i === props.current ? 'here' : 'open')

// A scene fills its segment step by step.
function fill(b, i) {
  const s = status(b, i)
  if (s === 'here' && b.steps > 1 && !b.done) return `${((b.step + 1) / b.steps) * 100}%`
  return s === 'here' || s === 'done' ? '100%' : '0%'
}

const bar = ref(null)
const { hidden } = useIdleChrome(ref(true), bar, zen)
hidden.value = zen.value // a page opens in full screen already, with the controls away
watch(hidden, (away) => away && (map.value = false))
const fade = computed(() => ['transition-opacity motion-reduce:transition-none', hidden.value ? 'opacity-0 duration-100' : 'duration-200'])

// As with a note's controls: in the header only where there is room beside the breadcrumbs.
const roomyQuery = matchMedia('(min-width: 1024px)')
const roomy = ref(roomyQuery.matches)
const onRoomy = () => (roomy.value = roomyQuery.matches)
roomyQuery.addEventListener('change', onRoomy)
onBeforeUnmount(() => roomyQuery.removeEventListener('change', onRoomy))
</script>

<template>
  <!-- In the header's row from the start: over the faded header in full screen. -->
  <div :class="!zen && !roomy ? 'sticky top-14 z-20 bg-bg px-4 py-2' : 'contents'">
    <Teleport defer :to="zen ? '#zen-actions' : '#header-actions'" :disabled="!zen && !roomy">
      <div
        ref="bar"
        class="relative flex min-w-0 items-center gap-3"
        :class="[zen || !roomy ? 'w-full' : 'w-96', zen && 'pointer-events-auto bg-bg']"
      >
        <div :class="fade" :inert="hidden">
          <Button :to="backTo" variant="ghost" size="icon" :icon="X" :aria-label="t('routes.reader.close')" :title="t('routes.reader.close')" />
        </div>
        <div class="flex min-w-0 flex-1 gap-1" aria-hidden="true">
          <span v-for="(b, i) in blocks" :key="b.id" class="h-1.5 flex-1 overflow-hidden rounded-full bg-bg-inset">
            <span class="block h-full rounded-full bg-[#efa220] transition-[width] duration-300 motion-reduce:transition-none" :style="{ width: fill(b, i) }" />
          </span>
        </div>
        <div class="flex flex-none items-center gap-1" :class="fade" :inert="hidden">
          <button
            v-if="total"
            type="button"
            class="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-label tabular-nums text-fg-muted hover:bg-bg-muted hover:text-fg"
            :aria-expanded="map"
            :aria-label="`${t('routes.reader.blocks')}: ${t('routes.reader.position', { n: Math.min(current + 1, total), total })}`"
            @click="map = !map"
          >
            {{ Math.min(current + 1, total) }}/{{ total }}
            <ChevronDown class="size-4 transition-transform" :class="map ? 'rotate-180' : ''" aria-hidden="true" />
          </button>
          <!-- The same full screen as writing a note. -->
          <Button
            variant="ghost"
            size="icon"
            :icon="zen ? Minimize2 : Maximize2"
            :aria-label="zen ? t('notes.write.zenExit') : t('notes.write.zen')"
            :title="zen ? t('notes.write.zenExit') : t('notes.write.zen')"
            :aria-pressed="zen"
            @click="toggleZen"
          />
        </div>
        <div v-if="map" class="absolute right-0 top-full z-40 mt-2 w-80 max-w-full rounded-2xl bg-bg-muted p-2 shadow-lg">
        <div class="px-3 py-1.5 text-label font-medium text-fg-muted">{{ title }} · {{ t('routes.reader.blocks') }}</div>
        <button
          v-for="(b, i) in blocks"
          :key="b.id"
          type="button"
          class="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-label hover:bg-bg disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:bg-transparent"
          :class="status(b, i) === 'here' ? 'bg-bg font-medium' : ''"
          :disabled="status(b, i) === 'locked'"
          @click="emit('go', i); map = false"
        >
          <Check v-if="status(b, i) === 'done'" class="size-4 text-success" aria-hidden="true" />
          <Lock v-else-if="status(b, i) === 'locked'" class="size-4 text-fg-muted" aria-hidden="true" />
          <span v-else class="size-4 text-center text-fg-muted" aria-hidden="true">•</span>
          <span class="min-w-0 flex-1 truncate">{{ b.title }}</span>
          <span class="text-meta text-fg-muted">{{ t(`routes.reader.block${{ done: 'Done', here: 'Here', open: 'Open', locked: 'Locked' }[status(b, i)]}`) }}</span>
        </button>
        </div>
      </div>
    </Teleport>
  </div>
</template>
