<script setup>
import { onBeforeUnmount as onLeaveCourseLocale } from 'vue'
import { borrowLocale } from '../lib/i18n.js'
import { ChevronLeft } from '@lucide/vue'
import { computed, onMounted, ref } from 'vue'
import { useRoute, RouterLink } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Avatar, Button, Callout } from 'elastic-ui'
import PageLayout from '../components/PageLayout.vue'
import { routeCrumb } from '../lib/crumb.js'
import { getLeaderboard, getRoute } from '../lib/routes.js'

// The course is in Spanish: the interface around it speaks Spanish too, without saving that choice.
onLeaveCourseLocale(borrowLocale('es'))

// How the group is doing in a Route. Only people who chose to appear are here, and it is only
// shown to someone who chose too: the server decides, this only draws what it sends.
const { t } = useI18n()
const route = useRoute()
const board = ref(null)
const topicsTotal = ref(0)
const routeTitle = ref('')
const error = ref('')

async function load() {
  error.value = ''
  try {
    const [b, r] = await Promise.all([getLeaderboard(route.params.id), getRoute(route.params.id)])
    board.value = b
    topicsTotal.value = r.topics.filter((topic) => !topic.extra).length
    routeTitle.value = r.title
    routeCrumb.value = { id: r.id, title: r.title }
  } catch (e) {
    error.value = e.message || t('routes.error')
  }
}
onMounted(load)

// The first three wear the podium's colors: gold (the app's honey), silver and bronze.
const PODIUM = ['#efa220', '#98a2b3', '#c2763f']
const medal = (i) => PODIUM[i] || null

const entries = computed(() => board.value?.entries || [])
const pct = (n) => (topicsTotal.value ? Math.round((n / topicsTotal.value) * 100) : 0)
const firstTry = (e) => (e.exercise_count ? Math.round((e.first_try_count / e.exercise_count) * 100) : null)
</script>

<template>
  <main class="py-16">
    <PageLayout :title="t('routes.leaderboard')" :lead="t('routes.board.lead')">
      <Callout v-if="error" type="caution" :title="t('routes.error')">
        {{ error }}
        <template #actions>
          <Button variant="ghost" size="sm" @click="load">{{ t('routes.retry') }}</Button>
        </template>
      </Callout>
      <Callout v-else-if="board && !board.enabled" type="note" :title="t('routes.board.notYou')">
        {{ t('routes.board.notYouHint') }}
        <template #actions>
          <Button as="a" variant="ghost" size="sm" href="/settings#leaderboard">{{ t('routes.board.settings') }}</Button>
        </template>
      </Callout>
      <p v-else-if="board && entries.length === 0" class="text-fg-secondary">{{ t('routes.board.nobody') }}</p>
      <div v-else-if="board" class="not-prose rounded-2xl bg-bg-muted p-2">
        <div class="grid grid-cols-[2rem_minmax(8rem,1.2fr)_minmax(0,2fr)_5rem] items-center gap-3 px-3 py-2 text-label text-fg-muted">
          <span />
          <span>{{ t('routes.board.person') }}</span>
          <span>{{ t('routes.board.topics') }}</span>
          <span class="text-right">{{ t('routes.board.firstTry') }}</span>
        </div>
        <div
          v-for="(e, i) in entries"
          :key="e.user_id"
          class="grid grid-cols-[2rem_minmax(8rem,1.2fr)_minmax(0,2fr)_5rem] items-center gap-3 rounded-xl px-3 py-2.5"
          :class="e.is_me ? 'bg-bg' : ''"
        >
          <span
            class="mx-auto grid size-7 place-items-center rounded-full font-mono text-label"
            :class="medal(i) ? 'font-bold text-[#1d1d1b]' : 'text-fg-muted'"
            :style="medal(i) ? { background: medal(i) } : null"
          >{{ i + 1 }}</span>
          <span class="flex min-w-0 items-center gap-2.5 font-medium text-fg">
            <span class="flex flex-none rounded-full" :style="medal(i) ? { boxShadow: `0 0 0 2px ${medal(i)}` } : null">
              <Avatar :src="e.avatar_url" :name="e.name" size="sm" />
            </span>
            <span class="truncate">{{ e.is_me ? t('routes.board.you') : e.name }}</span>
          </span>
          <!-- The bar and its figure share one line, so the row stays centred. -->
          <span class="flex items-center gap-3">
            <span class="h-2.5 flex-1 overflow-hidden rounded-full bg-bg-inset">
              <span class="block h-full rounded-full" :class="medal(i) ? '' : 'bg-fg-muted'" :style="{ width: pct(e.topics_done) + '%', background: medal(i) }" />
            </span>
            <span class="w-12 flex-none text-right font-mono text-label tabular-nums text-fg-muted">{{ e.topics_done }}/{{ topicsTotal }}</span>
          </span>
          <span class="text-right font-mono text-label text-fg-secondary">{{ firstTry(e) === null ? '—' : firstTry(e) + ' %' }}</span>
        </div>
      </div>
      <p class="not-prose mt-6">
        <RouterLink :to="`/routes/${route.params.id}`" class="inline-flex items-center gap-1 justify-self-start text-label text-fg-secondary hover:text-fg"><ChevronLeft class="size-4" aria-hidden="true" />{{ routeTitle || t('routes.index.back') }}</RouterLink>
      </p>
    </PageLayout>
  </main>
</template>
