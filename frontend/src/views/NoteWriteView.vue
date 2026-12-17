<script setup>
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { Button, Callout, ConfirmButton, FileDropZone, Input, Markdown, PopoverMorph, StatusText, TextMorph } from 'elastic-ui'
import { TriangleAlert, Maximize2, Minimize2, Paperclip, Radio, Sparkles } from '@lucide/vue'
import FilePicker from '../components/FilePicker.vue'
import LiveFollowers from '../components/LiveFollowers.vue'
import NodePicker from '../components/NodePicker.vue'
import NoteAiFence from '../components/NoteAiFence.vue'
import TextSkeleton from '../components/TextSkeleton.vue'
import { useDuplicateLiveTab } from '../lib/duplicateLiveTab.js'
import { api } from '../lib/api.js'
import { invalidate } from '../lib/cached.js'
import { loadNodes } from '../lib/content.js'
import { crumbTitle } from '../lib/crumb.js'
import { joinNote, splitNote } from '../lib/notes.js'
import { usePolling } from '../lib/polling.js'
import { useIdleChrome } from '../lib/idleChrome.js'
import { exitZen, toggleZen, zen } from '../lib/zen.js'
import ReaderSelection from '../components/ReaderSelection.vue'
import { chatEnabled, loadChatEnabled, setChatPage } from '../lib/chat.js'
import { streamNoteAi } from '../lib/noteAi.js'

// Writing a note, as a page of its own: a title and the text under it, nothing else in the
// way. At /notes/new it starts one; at /notes/:id it reopens one of yours, until the daily
// pass takes it. What is written is saved to the server as it goes: there is no send.
const route = useRoute()
const router = useRouter()
const { t } = useI18n()

// The editor brings Tiptap with it, so it loads with this screen, not with the app.
const NoteEditor = defineAsyncComponent(() => import('../components/NoteEditor.vue'))

// The note being written: none until a new one is first saved.
const noteId = ref(route.params.id === 'new' ? null : Number(route.params.id))

const title = ref('')
const body = ref('')
const loading = ref(false)
const error = ref('')
// A note the pass already took: shown, no longer editable.
const closed = ref(null)
const editor = ref(null)
// The files on the note, kept by the picker inside the panel; the button says how many.
const picker = ref(null)
const fileCount = ref(0)

// The live session mirroring this note, if it is on: its id, or null. Switched on from the
// header; while it is on, every save of the note also sends its text to the class.
const liveId = ref(null)
const duplicateLiveTab = useDuplicateLiveTab(liveId)
const liveBusy = ref(false)
// Who is reading the session, learnt by reading it; only asked while the switch is on.
const followers = ref([])
const FOLLOWERS_POLL = 6000
usePolling(async () => {
  if (liveId.value == null) {
    followers.value = []
    return
  }
  try {
    followers.value = (await api.liveNote({ id: liveId.value })).followers ?? []
  } catch {
    // A missed beat is skipped; the next one asks again.
  }
}, FOLLOWERS_POLL)

// Where the student thinks the note goes, as a hint for the daily pass; null leaves it empty.
// Lives in the top bar as a quiet NodePicker, a ghost button with the picked place's short
// path, opening the tree. Picking a place closes it.
// The AI in the note: off until the person turns it on, and remembered in this browser. It
// answers from the chat, so it is there only when the class has the chat on, and it counts
// against the same daily limit.
const AI_KEY = 'kolmi:note-ai'
const aiOn = ref(localStorage.getItem(AI_KEY) === '1')
loadChatEnabled()
function toggleAi() {
  aiOn.value = !aiOn.value
  localStorage.setItem(AI_KEY, aiOn.value ? '1' : '0')
}

// Streams what the AI writes into the note; resolves when it ends, rejects when it fails.
function assist(text, note, onToken, onFix, onStatus, signal) {
  return streamNoteAi(text, joinNote(title.value, note), {
    onToken,
    onFix,
    onStatus,
    signal,
    nodeId: hintId.value,
    liveId: liveId.value,
    failed: t('notes.ai.failed'),
  })
}
const noteAssist = computed(() => (aiOn.value && chatEnabled.value ? assist : null))

// Why the AI didn't write, for a few seconds in the bar.
const aiError = ref('')
let aiErrorTimer = null
function onAiError(message) {
  aiError.value = message || t('notes.ai.failed')
  clearTimeout(aiErrorTimer)
  aiErrorTimer = setTimeout(() => (aiError.value = ''), 6000)
}

const hintId = ref(null)
watch(hintId, (id) => setChatPage(id), { immediate: true })

const content = computed(() => joinNote(title.value, body.value))

// The breadcrumbs name the note by its title as saved, not at every key, so the crumb doesn't
// morph while it is typed. Leaving the screen clears it.
function nameCrumb() {
  crumbTitle.value = splitNote(saved.content).title.trim()
}
onBeforeUnmount(() => (crumbTitle.value = ''))

// What the server has, to save only a change from it.
let saved = { content: '', hintId: null }

async function load() {
  if (noteId.value == null) return
  loading.value = true
  try {
    const note = (await api.myNotes()).find((n) => n.id === noteId.value)
    if (!note) {
      error.value = t('notes.write.notFound')
    } else if (note.status !== 'pending') {
      closed.value = note
    } else {
      const parts = splitNote(note.content)
      title.value = parts.title
      body.value = parts.body
      hintId.value = note.node_id
      saved = { content: content.value, hintId: hintId.value }
      nameCrumb()
      findLive()
    }
  } catch (e) {
    error.value = e.message || t('notes.errorLong')
  } finally {
    loading.value = false
  }
}

// The switch shows what the server has: the author's own session on this note that is not over.
// It can end on its own (three hours), so a failed push also turns it off.
async function findLive() {
  try {
    const { notes } = await api.liveNotes()
    liveId.value = notes.find((n) => n.mine && !n.ended && n.note_id === noteId.value)?.id ?? null
  } catch {
    /* the switch stays off */
  }
}

// What the class sees is the note's own text, as it is saved. A session that ended meanwhile
// (409) just turns the switch off; any other failure is skipped, the next save sends it again.
async function pushLive(keepalive = false) {
  if (liveId.value == null) return
  try {
    await api.saveLiveNote({ id: liveId.value, content: body.value, title: title.value.trim() || undefined, keepalive })
  } catch (e) {
    if (e.status === 409 || e.status === 404) liveId.value = null
  }
}

async function toggleLive() {
  if (liveBusy.value) return
  liveBusy.value = true
  try {
    if (liveId.value != null) {
      const id = liveId.value
      liveId.value = null
      await api.endLiveNote({ id })
    } else {
      // A new note is made first: the session links to it.
      const id = await ensureNote()
      const session = await api.startLiveNote({
        title: title.value.trim() || null,
        noteId: id,
        content: body.value,
        shared: true,
      })
      liveId.value = session.id
    }
    invalidate('live')
  } catch {
    status.value = 'error'
  } finally {
    liveBusy.value = false
  }
}

// A quiet stretch must not drop the note out of the class's row (it counts as live for five
// minutes after its last save), so the text is sent again now and then.
const HEARTBEAT = 2 * 60 * 1000
let heartbeat = null

// '' (nothing to say yet), 'saving', 'saved' or 'error'. Saves come every few seconds while
// writing, so "Saving…" only shows when one takes long enough to notice; a quick one leaves
// "Saved" still, instead of flickering through "Saving…" each time.
const status = ref('')
const SHOW_SAVING_AFTER = 600
let savingTimer = null
function startSaving() {
  clearTimeout(savingTimer)
  if (status.value === 'error') status.value = 'saving'
  else savingTimer = setTimeout(() => (status.value = 'saving'), SHOW_SAVING_AFTER)
}
function endSaving(result) {
  clearTimeout(savingTimer)
  status.value = result
}
const statusText = computed(
  () =>
    ({
      saving: t('notes.write.saving'),
      saved: t('notes.write.saved'),
      error: t('notes.write.saveError'),
    })[status.value] ?? '',
)

// One save at a time. A change made while one is in flight is saved right after it, so the
// latest text wins and a new note is created only once. A note with neither text nor files is
// never sent: a new one isn't created, and a cleared one keeps its last text. A file may make a
// note before any text is written, so a note may hold only files.
let timer = null
let inFlight = null
let again = false
let leaving = false
// Set while the note is being deleted and after: nothing may save it again.
let deleted = false

// The note, made at the first thing that needs it: the text's first save, or a file's first
// upload (even with nothing written). Asked twice at once, it is made once.
let creation = null
function ensureNote(keepalive = false) {
  if (noteId.value != null) return Promise.resolve(noteId.value)
  creation ??= (async () => {
    const sent = { content: content.value, hintId: hintId.value }
    const note = await api.createNote({
      content: sent.content,
      nodeId: sent.hintId,
      format: 'markdown',
      forFiles: !sent.content.trim(),
      keepalive,
    })
    noteId.value = note.id
    saved = sent
    nameCrumb()
    // The URL becomes the note's own, so going back and reopening finds it.
    if (!leaving) router.replace({ name: 'note', params: { id: note.id } })
    return note.id
  })().finally(() => (creation = null))
  return creation
}

function save(keepalive = false) {
  clearTimeout(timer)
  if (inFlight) {
    again = true
    return inFlight
  }
  if (deleted || loading.value || closed.value || error.value || (!content.value && !fileCount.value)) return
  if (noteId.value != null && content.value === saved.content && hintId.value === saved.hintId) return

  const sent = { content: content.value, hintId: hintId.value }
  startSaving()
  inFlight = (async () => {
    try {
      const fields = { content: sent.content, nodeId: sent.hintId, keepalive }
      // Made with what was written at that moment; what changed since is sent as an update.
      await ensureNote(keepalive)
      if (sent.content !== saved.content || sent.hintId !== saved.hintId) {
        await api.updateNote({ ...fields, noteId: noteId.value })
      }
      saved = sent
      nameCrumb()
      endSaving('saved')
      pushLive(keepalive)
    } catch {
      // The text stays on screen; the next change tries again.
      endSaving('error')
    } finally {
      inFlight = null
    }
    if (again) {
      again = false
      if (status.value !== 'error') await save(keepalive)
    }
  })()
  return inFlight
}

// Deletes the note for good, with its files; only offered while it waits for the daily pass. A
// save under way ends first, and so does its live session.
async function remove() {
  deleted = true
  clearTimeout(timer)
  again = false
  try {
    await inFlight
    if (liveId.value != null) {
      await api.endLiveNote({ id: liveId.value })
      liveId.value = null
      invalidate('live')
    }
    await api.deleteNote({ noteId: noteId.value })
  } catch (e) {
    deleted = false
    status.value = 'error'
    throw e
  }
  status.value = ''
  router.push({ name: 'notes' })
}

// Saved a moment after the last key, not on every one.
watch([title, body, hintId], () => {
  if (loading.value || closed.value) return
  clearTimeout(timer)
  timer = setTimeout(save, 1200)
})

// Leaving the screen, or the tab, saves what is pending. A closing tab can't wait, so that save
// is sent with keepalive to outlive the page.
onBeforeRouteLeave(async () => {
  leaving = true
  await save()
  invalidate('notes')
})
function onHide() {
  if (document.visibilityState === 'hidden') save(true)
}
onMounted(() => {
  heartbeat = setInterval(pushLive, HEARTBEAT)
  document.addEventListener('visibilitychange', onHide)
  window.addEventListener('pagehide', onHide)
})
onBeforeUnmount(() => clearTimeout(savingTimer))

onBeforeUnmount(() => {
  clearTimeout(timer)
  clearInterval(heartbeat)
  document.removeEventListener('visibilitychange', onHide)
  window.removeEventListener('pagehide', onHide)
})

// Escape leaves zen mode, unless something took it (a menu closing). In the text the editor says
// so itself (`@escape`). Leaving the screen leaves it too.
function onKey(event) {
  if (zen.value && event.key === 'Escape' && !event.defaultPrevented) exitZen()
}

onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  exitZen()
})

// Enter in the title goes on to the text, as in a document.
function toText() {
  editor.value?.focus()
}

// The controls go up into the header only where it has room for them next to the breadcrumbs; on
// a narrower screen they stay atop the page. In zen mode the header fades but keeps its room, and
// they move to the same place over it (App's #zen-actions), so nothing on the page moves.
const roomy = ref(true)
let roomyQuery = null
const onRoomy = () => (roomy.value = roomyQuery.matches)
onMounted(() => {
  roomyQuery = matchMedia('(min-width: 1024px)')
  onRoomy()
  roomyQuery.addEventListener('change', onRoomy)
})
onBeforeUnmount(() => roomyQuery?.removeEventListener('change', onRoomy))
const inPage = computed(() => !roomy.value)

// The bar above the note fades while you write (and in zen mode, whenever the pointer is away from
// it) and comes back when the pointer reaches for it.
const bar = ref(null)
const { hidden: barHidden } = useIdleChrome(ref(true), bar, zen)

onMounted(load)
// The tree is usually loaded already, for the sidebar; if it fails, the hint just has no options.
onMounted(() => loadNodes().catch(() => {}))
</script>

<template>
  <!-- Files dropped anywhere over the page, or pasted, go to the note. -->
  <FileDropZone
    class="article min-h-[calc(100dvh-6rem)]"
    paste
    :disabled="loading || !!closed || !!error"
    @add="picker?.add($event)"
  >
    <!-- The note's controls sit in the app's header, in the row of the breadcrumbs (`inPage`). -->
    <div :class="inPage ? 'mb-10 flex justify-end' : 'mb-6'">
      <Teleport defer :to="zen ? '#zen-actions' : '#header-actions'" :disabled="inPage">
        <div
          v-if="!closed && !error"
          ref="bar"
          class="flex min-w-0 items-center gap-2 transition-opacity motion-reduce:transition-none"
          :class="[
            barHidden ? 'pointer-events-none opacity-0 duration-100' : 'pointer-events-auto duration-200',
            zen && 'bg-bg',
          ]"
          :inert="barHidden"
        >
          <NodePicker
            v-if="!loading"
            v-model="hintId"
            :placeholder="t('notes.write.hintEmpty')"
            :none-label="t('notes.write.hintNotSure')"
            :label="t('notes.write.hintLabel')"
          />
          <!-- Attaching works before anything is written: the first file makes the note. -->
          <PopoverMorph
            v-if="!loading"
            variant="ghost"
            size="sm"
            align="end"
            fluid
            class="text-fg-muted"
            :label="t('files.label')"
          >
            <template #trigger>
              <Paperclip class="size-4 shrink-0" aria-hidden="true" />
              <!-- On a phone the bar has no room for the words: the paperclip stands for them. -->
              <TextMorph
                class="max-sm:sr-only"
                :text="fileCount ? t('files.count', fileCount) : t('files.attachButton')"
              />
            </template>
            <div class="flex flex-col gap-3">
              <p class="text-meta text-fg-muted">{{ t('files.hint') }}</p>
              <FilePicker ref="picker" compact :note-id="noteId" :ensure-note="ensureNote" @count="fileCount = $event" />
            </div>
          </PopoverMorph>
          <StatusText v-if="aiError" class="text-meta" :text="aiError" error />
          <StatusText
            v-if="status"
            :class="['text-meta', status !== 'error' && 'text-fg-muted']"
            :text="statusText"
            :working="status === 'saving'"
            :error="status === 'error'"
          />
          <TriangleAlert v-if="duplicateLiveTab" class="size-4 text-warning" role="img" :aria-label="t('live.duplicateTab')"><title>{{ t('live.duplicateTab') }}</title></TriangleAlert>
          <LiveFollowers v-if="liveId != null" :followers="followers" />
          <Button
            variant="ghost"
            size="icon"
            :icon="Radio"
            :class="liveId != null && 'bg-bg-muted text-fg'"
            :disabled="liveBusy"
            :aria-pressed="liveId != null"
            :aria-label="t('live.share')"
            :title="t('live.share')"
            @click="toggleLive"
          />
          <Button
            v-if="chatEnabled"
            variant="ghost"
            size="icon"
            :icon="Sparkles"
            :class="aiOn && 'bg-bg-muted text-fg'"
            :aria-pressed="aiOn"
            :aria-label="t('notes.ai.toggle')"
            :title="t('notes.ai.toggle')"
            @click="toggleAi"
          />
          <Button
            variant="ghost"
            size="icon"
            :icon="zen ? Minimize2 : Maximize2"
            :aria-label="zen ? t('notes.write.zenExit') : t('notes.write.zen')"
            :aria-pressed="zen"
            @click="toggleZen"
          />
          <ConfirmButton
            v-if="!loading && noteId != null"
            variant="ghost"
            :label="t('notes.write.delete')"
            :confirm-label="t('notes.write.deleteConfirm')"
            :cancel-label="t('notes.write.deleteCancel')"
            :action="remove"
          />
        </div>
      </Teleport>
    </div>

    <TextSkeleton v-if="loading" heading />

    <Callout v-else-if="error" type="caution" :title="t('notes.error')">{{ error }}</Callout>

    <template v-else-if="closed">
      <Callout type="note" :title="t('notes.write.closedTitle')">{{ t('notes.write.closed') }}</Callout>
      <ReaderSelection :title="title">
      <Markdown v-if="closed.format === 'markdown'" :source="closed.content" :components="{ 'kolmi-ai': NoteAiFence }" class="mt-8" />
      <p v-else class="mt-8 whitespace-pre-line text-fg-secondary">{{ closed.content }}</p>
      </ReaderSelection>
    </template>

    <template v-else>
      <Input
        v-model="title"
        bare
        class="mb-6 text-display"
        :placeholder="t('notes.write.titlePlaceholder')"
        :aria-label="t('notes.write.titleLabel')"
        autofocus
        @keydown.enter.prevent="toText"
      />
      <NoteEditor
        ref="editor"
        v-model="body"
        :label="t('notes.field')"
        :placeholder="t('notes.write.bodyPlaceholder')"
        :assist="noteAssist"
        @ai-error="onAiError"
        @escape="exitZen"
      />
    </template>
  </FileDropZone>
</template>
