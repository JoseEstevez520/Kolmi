<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, CodeBlock, Logo, StatusText, Tooltip } from 'elastic-ui'
import { Check } from '@lucide/vue'
import { siClaude, siCursor } from 'simple-icons'
import openaiLogo from '../assets/logos/openai.svg'
import vscodeLogo from '../assets/logos/vscode.svg'
import { api } from '../lib/api.js'
import { connection, loadConnection } from '../lib/mcpConnection.js'
import { CHAT_APPS, cursorLink, vscodeLink } from '../lib/mcp-clients.js'

// One click per client. The editors take an install link; Claude and ChatGPT take the address in
// their connector dialog, so the click copies it and opens their page. Where the class has OAuth
// on there is no token at all: the client signs the person in itself. Without it, the editors
// get a token made for them (named after the client) inside the link.
const emit = defineEmits(['connected'])
const { t } = useI18n()

const CLIENTS = [
  { id: 'claude', icon: siClaude, chat: true, oauth: true },
  { id: 'chatgpt', src: openaiLogo, chat: true, oauth: true },
  { id: 'cursor', icon: siCursor, link: cursorLink },
  { id: 'vscode', src: vscodeLogo, link: vscodeLink },
]

const items = computed(() => CLIENTS.filter((c) => !c.oauth || connection.value?.oauth))
const busy = ref('')
const done = ref(new Set())
const error = ref('')
// The chat app whose address is on show, to copy again.
const shown = ref('')
const tokens = {}

async function tokenFor(client) {
  if (connection.value.oauth) return ''
  // One token per client and visit: pressing again opens the same link.
  tokens[client.id] ??= (await api.createToken({ name: t(`settings.connect.apps.${client.id}`) })).token
  return tokens[client.id]
}

async function connect(client) {
  error.value = ''
  busy.value = client.id
  try {
    const { url } = connection.value
    if (client.chat) {
      shown.value = client.id
      navigator.clipboard?.writeText(url).catch(() => {})
      window.open(CHAT_APPS[client.id], '_blank', 'noopener')
    } else {
      window.location.assign(client.link({ url, token: await tokenFor(client) }))
    }
    done.value = new Set([...done.value, client.id])
    emit('connected', client.id)
  } catch (e) {
    error.value = e.message || t('common.somethingWrongLong')
  } finally {
    busy.value = ''
  }
}

onMounted(loadConnection)
</script>

<template>
  <div v-if="connection" class="flex flex-col gap-3">
    <div class="flex items-center gap-2">
      <Tooltip v-for="client in items" :key="client.id" :content="t(`settings.connect.apps.${client.id}`)">
        <Button
          variant="ghost"
          size="icon"
          :loading="busy === client.id"
          :aria-label="t(`settings.connect.apps.${client.id}`)"
          @click="connect(client)"
        >
          <Check v-if="done.has(client.id) && busy !== client.id" class="size-5" aria-hidden="true" />
          <Logo v-else-if="client.icon" :icon="client.icon" alt="" mono />
          <Logo v-else :src="client.src" alt="" mono />
        </Button>
      </Tooltip>
    </div>
    <CodeBlock v-if="shown" wrap :code="connection.url" />
    <StatusText v-if="error" :text="error" error />
  </div>
</template>
