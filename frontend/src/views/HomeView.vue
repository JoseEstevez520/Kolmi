<script setup>
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { Callout, Empty } from 'elastic-ui'
import { Home } from '@lucide/vue'
import AdminFirstSteps from '../components/AdminFirstSteps.vue'
import CardGridSkeleton from '../components/CardGridSkeleton.vue'
import CardGrid from '../components/CardGrid.vue'
import PageCard from '../components/PageCard.vue'
import PageLayout from '../components/PageLayout.vue'
import { homeNodes, loadNodes, nodesError, nodesLoading, prefetchNode } from '../lib/content.js'
import { needsFirstRun } from '../lib/firstRun.js'
import { firstStepsVisible } from '../lib/firstSteps.js'
import { offerTour } from '../lib/tour.js'
import { iconByName } from '../lib/icons.js'

const { t } = useI18n()
const router = useRouter()

// Only a first visit has nothing to draw while the tree comes; the next ones paint the saved one.
const waiting = computed(() => nodesLoading.value && homeNodes.value.length === 0)

onMounted(() => {
  loadNodes().catch(() => {})
  // A new student starts with their first note; the guided tour is for everyone else.
  needsFirstRun().then((first) => (first ? router.replace({ name: 'welcome' }) : offerTour()))
})
</script>

<template>
  <main class="py-16">
    <PageLayout data-tour="home" title="Kolmi" :lead="t('home.lead')">
      <AdminFirstSteps />
      <CardGridSkeleton v-if="waiting" />
      <Callout v-else-if="nodesError" type="caution" :title="t('common.contentError')">
        {{ nodesError }}
      </Callout>
      <Empty
        v-else-if="homeNodes.length === 0 && !firstStepsVisible"
        :title="t('common.nothingHere')"
        :description="t('home.empty')"
        :icon="Home"
      />
      <CardGrid v-else>
        <PageCard
          v-for="node in homeNodes"
          :key="node.id"
          :title="node.title"
          :description="node.description"
          :icon="iconByName(node.icon)"
          :color="node.color || 'var(--color-fg)'"
          :to="`/node/${node.id}`"
          @pointerenter="prefetchNode(node.id)"
          @focusin="prefetchNode(node.id)"
        />
      </CardGrid>
    </PageLayout>
  </main>
</template>
