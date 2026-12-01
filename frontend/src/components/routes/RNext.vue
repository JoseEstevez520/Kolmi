<script setup>
import { RouterLink } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ChevronLeft, ChevronRight, Lock } from '@lucide/vue'
import { useReaderNav } from './nav.js'

// The end of a page: the next one, open once this one is done, and the way back to the index.
const { t } = useI18n()
const nav = useReaderNav()
</script>

<template>
  <div class="mt-8 grid gap-2.5 text-left">
    <RouterLink
      v-if="nav.next.value && nav.nextOpen.value"
      :to="`/routes/${nav.routeId}/pages/${nav.next.value.id}`"
      class="flex items-center justify-between gap-3 rounded-[14px] bg-bg-muted px-4 py-3 transition-colors hover:bg-bg-inset"
    >
      <span>
        <span class="block text-label text-fg-muted">{{ t('routes.reader.nextPage') }}</span>
        <span class="font-medium">{{ nav.next.value.title }}</span>
      </span>
      <ChevronRight class="size-5 flex-none" aria-hidden="true" />
    </RouterLink>
    <div v-else-if="nav.next.value" class="flex items-center justify-between gap-3 rounded-[14px] border-2 border-dashed border-bg-inset px-4 py-3 text-fg-muted">
      <span>
        <span class="block text-label">{{ t('routes.reader.nextPage') }}</span>
        <span class="font-medium">{{ nav.next.value.title }}</span>
        <span class="block text-label">{{ t('routes.reader.nextLocked') }}</span>
      </span>
      <Lock class="size-5 flex-none" aria-hidden="true" />
    </div>
    <RouterLink :to="`/routes/${nav.routeId}`" class="inline-flex items-center gap-1 justify-self-start text-label text-fg-secondary hover:text-fg"><ChevronLeft class="size-4" aria-hidden="true" />{{ t('routes.index.back') }}</RouterLink>
  </div>
</template>
