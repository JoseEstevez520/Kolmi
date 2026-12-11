<script setup>
import { onBeforeUnmount as onLeaveCourseLocale } from 'vue'
import { borrowLocale } from '../lib/i18n.js'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, Callout, Empty } from 'elastic-ui'
import { Plus, Route as RouteIcon } from '@lucide/vue'
import CardGrid from '../components/CardGrid.vue'
import CardGridSkeleton from '../components/CardGridSkeleton.vue'
import PageCard from '../components/PageCard.vue'
import PageLayout from '../components/PageLayout.vue'
import { SpringBootLogo } from '../components/routes/logos.js'
import { listRoutes } from '../lib/routes.js'

// The course is in Spanish: the interface around it speaks Spanish too, without saving that choice.
onLeaveCourseLocale(borrowLocale('es'))

// The start of the module: where you left off, and every Route of the class.
const { t } = useI18n()
const routes = ref(null)
const error = ref('')

async function load() {
  error.value = ''
  try {
    routes.value = (await listRoutes()).routes
  } catch (e) {
    error.value = e.message || t('routes.error')
  }
}
onMounted(load)

const HONEY = '#efa220'
// A Route about one technology wears its logo.
const iconFor = (r) => (r.title === 'Spring Boot' ? SpringBootLogo : RouteIcon)

// The Route to pick up: the one with the latest page done that still has a page to open.
const resume = computed(() => {
  const started = (routes.value || []).filter((r) => r.last_page_id && r.next_page_id)
  return started[0] || null
})
</script>

<template>
  <main class="py-16">
    <PageLayout :title="t('routes.title')" :lead="t('routes.lead')">
      <CardGridSkeleton v-if="routes === null && !error" />
      <Callout v-else-if="error" type="caution" :title="t('routes.error')">
        {{ error }}
        <template #actions>
          <Button variant="ghost" size="sm" @click="load">{{ t('routes.retry') }}</Button>
        </template>
      </Callout>
      <Button v-if="routes !== null" variant="outline" class="mb-10" @click="$router.push('/routes/new')">
        <Plus class="size-4" aria-hidden="true" />{{ t('routes.new.entry') }}
      </Button>
      <Empty v-if="routes !== null && !error && routes.length === 0" :title="t('common.nothingHere')" :description="t('routes.empty')" :icon="RouteIcon" />
      <template v-else-if="routes !== null && !error">
        <section v-if="resume" class="mb-10">
          <h2>{{ t('routes.continue') }}</h2>
          <PageCard
            :title="resume.title"
            :description="t('routes.pagesDone', { done: resume.pages_done, total: resume.pages_total })"
            :icon="iconFor(resume)"
            :color="HONEY"
            :to="`/routes/${resume.id}/pages/${resume.next_page_id}`"
          />
        </section>
        <h2>{{ t('routes.all') }}</h2>
        <CardGrid>
          <PageCard
            v-for="route in routes"
            :key="route.id"
            :title="route.title"
            :description="route.description"
            :icon="iconFor(route)"
            :color="HONEY"
            :meta="`${t('routes.pagesDone', { done: route.pages_done, total: route.pages_total })} · ${t('routes.topicsCount', { n: route.topics })}`"
            :to="`/routes/${route.id}`"
          />
        </CardGrid>
      </template>
    </PageLayout>
  </main>
</template>
