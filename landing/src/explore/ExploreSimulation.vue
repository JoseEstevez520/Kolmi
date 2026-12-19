<script setup>
import { computed, nextTick, ref } from 'vue'
import { BookOpen, Check, ChevronLeft, ChevronRight, Ellipsis, FileText, Map, Search, Sparkles } from '@lucide/vue'
import { Button, ToggleGroup, ToggleGroupItem } from 'elastic-ui'
import copy from './copy.en.js'

const { pages, whatIf, caption } = copy.simulation
const pageId = ref('hypertext')
const page = computed(() => pages[pageId.value])
const visited = ref([])
const known = ref({})
const menuOpen = ref(false)
const definitionOpen = ref(false)
const definitionHovered = ref(false)
const whatIfOpen = ref(false)
const direction = ref('One way')
const title = ref(null)
const actions = ref(null)
const menu = ref(null)

async function openPage(id) {
  if (id !== 'hypertext' && !visited.value.includes(id)) visited.value.push(id)
  pageId.value = id
  menuOpen.value = false
  definitionOpen.value = false
  definitionHovered.value = false
  await nextTick()
  title.value?.focus({ preventScroll: true })
}

async function setMenu(open) {
  menuOpen.value = open
  await nextTick()
  if (open) menu.value?.querySelector('button')?.focus({ preventScroll: true })
  else actions.value?.$el.focus({ preventScroll: true })
}

function showWhatIf() {
  whatIfOpen.value = true
  setMenu(false)
}

function toggleKnown() {
  known.value[pageId.value] = !known.value[pageId.value]
  setMenu(false)
}
</script>

<template>
  <figure>
    <div class="overflow-hidden rounded-xl border border-border">
      <div class="border-b border-border bg-bg-muted px-4 py-2.5 sm:px-6">
        <p class="flex items-center gap-2 text-sm font-medium">
          <Search class="size-4 text-[#a65b12]" aria-hidden="true" />
          Hypertext
        </p>
      </div>

      <div class="grid sm:grid-cols-[minmax(0,1fr)_11.5rem]">
        <div class="min-w-0 space-y-3 p-4 sm:p-6">
          <Button v-if="pageId !== 'hypertext'" size="sm" variant="ghost" class="-ml-2" @click="openPage('hypertext')">
            <ChevronLeft class="text-[#a65b12]" aria-hidden="true" />
            Hypertext
          </Button>
          <h3 ref="title" tabindex="-1" class="text-lg font-semibold">{{ page.title }}</h3>

          <div
            class="rounded-lg border border-border bg-bg-muted p-3"
            @contextmenu.prevent="setMenu(true)"
            @keydown.esc.stop="menuOpen && setMenu(false)"
          >
            <div class="flex items-center justify-between gap-2">
              <h4 class="text-sm font-medium">{{ page.heading }}</h4>
              <Button
                ref="actions"
                variant="ghost"
                size="sm"
                class="min-h-11 shrink-0"
                aria-label="Actions for this piece"
                aria-controls="simulation-actions"
                :aria-expanded="menuOpen"
                @click="setMenu(!menuOpen)"
              >
                <Ellipsis class="text-[#a65b12]" aria-hidden="true" />
              </Button>
            </div>

            <div
              v-if="menuOpen"
              id="simulation-actions"
              ref="menu"
              role="group"
              aria-label="Actions for this piece"
              class="mb-2 flex flex-wrap gap-1 border-b border-border pb-2"
            >
              <template v-if="pageId === 'hypertext'">
                <Button variant="ghost" size="sm" @click="openPage('trails')">
                  <Search class="text-[#a65b12]" aria-hidden="true" /> Deeper
                </Button>
                <Button variant="ghost" size="sm" @click="showWhatIf">
                  <Sparkles class="text-[#a65b12]" aria-hidden="true" /> What if…
                </Button>
              </template>
              <Button variant="ghost" size="sm" @click="toggleKnown">
                <Check class="text-[#426d68]" aria-hidden="true" />
                {{ known[pageId] ? 'Mark as unfamiliar' : 'I know this' }}
              </Button>
            </div>

            <div :class="{ 'text-fg-muted': known[pageId] }">
              <template v-if="pageId === 'hypertext' && whatIfOpen">
                <p class="text-sm" aria-live="polite">{{ whatIf.options[direction] }}</p>
                <p class="mt-3 text-xs font-medium">{{ whatIf.label }}</p>
                <ToggleGroup
                  :model-value="direction"
                  type="single"
                  size="sm"
                  :aria-label="whatIf.label"
                  class="mt-1"
                  @update:model-value="value => { if (value) direction = value }"
                >
                  <ToggleGroupItem v-for="(_, option) in whatIf.options" :key="option" :value="option">
                    {{ option }}
                  </ToggleGroupItem>
                </ToggleGroup>
              </template>

              <template v-else>
                <p class="text-sm">
                  {{ page.before }}<button
                    type="button"
                    class="cursor-help rounded-sm text-[#854609] underline decoration-dotted underline-offset-4"
                    :aria-expanded="definitionOpen || definitionHovered"
                    aria-controls="simulation-definition"
                    @pointerenter="definitionHovered = $event.pointerType === 'mouse'"
                    @pointerleave="definitionHovered = false"
                    @click="definitionOpen = !definitionOpen"
                  >{{ page.term }}</button>{{ page.after }}
                </p>
                <p
                  v-show="definitionOpen || definitionHovered"
                  id="simulation-definition"
                  class="mt-2 text-xs text-fg-secondary"
                >
                  <strong class="font-medium text-[#854609]">Curio.</strong> {{ page.definition }}
                </p>
              </template>
            </div>
            <p v-if="known[pageId]" class="mt-2 flex items-center gap-1 text-xs text-fg-muted" role="status">
              <Check class="size-3 text-[#426d68]" aria-hidden="true" /> Marked as known
            </p>
          </div>

          <Button v-if="page.related" variant="ghost" size="sm" class="-ml-2" @click="openPage(page.related)">
            <BookOpen class="text-[#426d68]" aria-hidden="true" />
            {{ pages[page.related].title }}
            <ChevronRight class="text-[#a65b12]" aria-hidden="true" />
          </Button>

          <p v-if="!whatIfOpen || pageId !== 'hypertext'" class="text-xs text-fg-muted">
            <a :href="page.source.href" class="underline underline-offset-4">{{ page.source.title }}</a>
          </p>
        </div>

        <nav aria-label="Simulation map" class="border-t border-border p-3 sm:border-t-0 sm:border-l">
          <h4 class="flex items-center gap-2 px-2 text-sm font-medium">
            <Map class="size-4 text-[#426d68]" aria-hidden="true" /> Your trail
          </h4>
          <ul class="mt-1">
            <li>
              <Button
                variant="ghost"
                size="sm"
                :aria-current="pageId === 'hypertext' ? 'page' : undefined"
                @click="openPage('hypertext')"
              >
                <FileText class="text-[#a65b12]" aria-hidden="true" /> Hypertext
              </Button>
              <ul v-if="visited.length" class="ml-1 border-l border-border pl-1">
                <li v-for="id in visited" :key="id">
                  <Button variant="ghost" size="sm" :aria-current="pageId === id ? 'page' : undefined" @click="openPage(id)">
                    <ChevronRight class="text-[#426d68]" aria-hidden="true" /> {{ pages[id].title }}
                  </Button>
                </li>
              </ul>
            </li>
          </ul>
        </nav>
      </div>
    </div>
    <figcaption class="mt-2 text-xs text-fg-muted">{{ caption }}</figcaption>
  </figure>
</template>

<style scoped>
[aria-current="page"] {
  background: color-mix(in oklab, #a65b12 10%, transparent);
  color: #854609;
}
</style>
