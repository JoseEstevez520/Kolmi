<script setup>
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Button } from 'elastic-ui'
import { Check, ChevronDown, Lock, Maximize2, Minimize2, X } from '@lucide/vue'
import { toggleZen, zen } from '../../lib/zen.js'

// The bar of the reader: where you are in the page, what comes next and a map of the blocks.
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
const after = computed(() => props.blocks[props.current + 1]?.title)
const status = (b, i) => (!props.open(i) ? 'locked' : i < props.current || b.done ? 'done' : i === props.current ? 'here' : 'open')
</script>

<template>
  <!-- Out of full screen the app header is back, and the bar sits under it. -->
  <div class="sticky z-20 bg-bg/95 backdrop-blur" :class="zen ? 'top-0' : 'top-14'">
    <div class="mx-auto flex max-w-4xl items-center gap-3 px-4 py-3">
      <RouterLink :to="backTo" class="inline-flex flex-none items-center gap-1.5 rounded-lg px-2 py-1 text-label text-fg-secondary hover:bg-bg-muted hover:text-fg">
        <X class="size-4" aria-hidden="true" />{{ t('routes.reader.close') }}
      </RouterLink>
      <div class="flex min-w-0 flex-1 gap-1" aria-hidden="true">
        <span
          v-for="(b, i) in blocks"
          :key="b.id"
          class="h-1.5 flex-1 rounded-full"
          :class="{
            'bg-[#efa220]': status(b, i) === 'here' || status(b, i) === 'done',
            'bg-bg-inset': status(b, i) === 'open',
            'ring-1 ring-inset ring-fg-muted/40': status(b, i) === 'locked',
          }"
        />
      </div>
      <button
        type="button"
        class="inline-flex flex-none items-center gap-1.5 rounded-lg px-2 py-1 text-label text-fg-secondary hover:bg-bg-muted hover:text-fg"
        :aria-expanded="map"
        @click="map = !map"
      >
        <span>{{ t('routes.reader.position', { n: Math.min(current + 1, total), total }) }}</span>
        <span v-if="after" class="hidden text-fg-muted sm:inline">· {{ t('routes.reader.next', { title: after }) }}</span>
        <span v-else class="hidden text-fg-muted sm:inline">· {{ t('routes.reader.last') }}</span>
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
    <div v-if="map" class="mx-auto max-w-4xl px-4 pb-3">
      <div class="rounded-2xl bg-bg-muted p-2">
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
  </div>
</template>
