import { ref } from 'vue'
import { api } from './api.js'
import { mcpUrl } from './mcp-clients.js'

// How this instance is reached by a member's AI: the address (the server's canonical one when it
// has one) and whether chat apps can sign in over OAuth instead of a token. Asked once.
export const connection = ref(null)
let asked = null

export function loadConnection() {
  asked ??= api
    .mcpConnection()
    .then((info) => (connection.value = { oauth: Boolean(info.oauth), url: info.url || mcpUrl() }))
    .catch(() => (connection.value = { oauth: false, url: mcpUrl() }))
  return asked
}
