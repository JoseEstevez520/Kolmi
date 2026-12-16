<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { PageTransition, Tabs, TabsList, TabsTrigger } from 'elastic-ui'
import AdminPassAlert from '../components/AdminPassAlert.vue'
import PageLayout from '../components/PageLayout.vue'
import { api } from '../lib/api.js'

// The admin panel: a title, a selector for its pages (content, people, the class, and the
// maintainer's reports) and the page itself below. Each page is its own route, so it can be
// linked and Back works; the selector is bound to the route, so it follows the address in both
// directions. The Reports page is only shown when this server has GitHub issue filing configured.
const { t } = useI18n()
const route = useRoute()
const router = useRouter()

const reportsEnabled = ref(false)
const ready = ref(false)
const SECTIONS = computed(() =>
  reportsEnabled.value ? ['content', 'people', 'class', 'reports'] : ['content', 'people', 'class'],
)

const section = computed({
  get: () => String(route.name).replace('admin-', ''),
  set: (value) => {
    if (SECTIONS.value.includes(value) && value !== section.value) router.push({ name: `admin-${value}` })
  },
})

onMounted(async () => {
  try {
    reportsEnabled.value = Boolean((await api.settings()).bug_reports_enabled)
  } catch {
    reportsEnabled.value = false
  } finally {
    ready.value = true
  }
})

watch(
  () => [ready.value, section.value, SECTIONS.value],
  () => {
    if (ready.value && !SECTIONS.value.includes(section.value)) router.replace({ name: 'admin-content' })
  },
  { immediate: true },
)
</script>

<template>
  <main class="py-16">
    <PageLayout data-tour="admin" :title="t('admin.title')">
      <AdminPassAlert />
      <!-- A page may put its own actions at the end of the selector's row (`#admin-actions`). -->
      <div class="not-prose mb-8 flex items-center gap-3">
        <div class="min-w-0 flex-1">
          <Tabs v-model="section" variant="underline" class="w-full">
            <TabsList :aria-label="t('admin.title')">
              <TabsTrigger v-for="name in SECTIONS" :key="name" :value="name" class="flex-1">
                {{ t(`admin.sections.${name}.tab`) }}
              </TabsTrigger>
            </TabsList>
          </Tabs>
        </div>
        <div id="admin-actions" class="ml-auto flex flex-none items-center gap-1" />
      </div>

      <RouterView v-slot="{ Component, route: current }">
        <PageTransition :page="current.path">
          <component :is="Component" v-if="SECTIONS.includes(section)" />
        </PageTransition>
      </RouterView>
    </PageLayout>
  </main>
</template>
