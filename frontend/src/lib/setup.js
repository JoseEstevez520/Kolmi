// The setup link (`/register?setup=<token>`) makes the account that signs up the first admin.
// With Supabase's Confirm email on, the tab leaves for the inbox and comes back to `/register`
// without the query: keep the token for this browser until the profile is created, then forget it.
const KEY = 'kolmi.setup'

export function rememberSetup(token, storage = globalThis.localStorage) {
  const value = typeof token === 'string' ? token.trim() : ''
  if (!value || !storage) return ''
  try {
    storage.setItem(KEY, value)
  } catch {
    // Storage blocked: the token still travels in the query until the form is sent.
  }
  return value
}

export function rememberedSetup(storage = globalThis.localStorage) {
  if (!storage) return ''
  try {
    return storage.getItem(KEY) || ''
  } catch {
    return ''
  }
}

export function forgetSetup(storage = globalThis.localStorage) {
  if (!storage) return
  try {
    storage.removeItem(KEY)
  } catch {
    // nothing to clear
  }
}
