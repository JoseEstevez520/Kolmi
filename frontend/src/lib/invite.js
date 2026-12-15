// The invite link an admin shares: the app's own address with the class code in its fragment.
// A fragment never reaches a server, a log or a Referer header, so the code travels only as far
// as the link does. Whoever opens it keeps the code for this tab (sessionStorage, which also
// survives the round trip through Google's sign-in) and the address is cleaned at once;
// the Register screen prefills it. Approval still applies: the code only saves typing it.
const KEY = 'kolmi.invite'
const PARAM = 'join'

export function inviteLink(code) {
  return code ? `${window.location.origin}/login#${PARAM}=${encodeURIComponent(code)}` : ''
}

const inAddress = () => new URLSearchParams(window.location.hash.slice(1)).get(PARAM)

/** Called once at start, before the router: keeps the code from the address in this tab. */
export function captureInvite() {
  const found = inAddress()
  if (!found) return
  try {
    sessionStorage.setItem(KEY, found)
  } catch {
    // Storage blocked: the code is typed by hand, as before.
  }
}

/** Once the router has settled (it would put the fragment back before): clean the address. */
export function hideInvite() {
  if (inAddress()) history.replaceState(history.state, '', window.location.pathname + window.location.search)
}

export function invitedCode() {
  try {
    return sessionStorage.getItem(KEY) ?? ''
  } catch {
    return ''
  }
}

export function forgetInvite() {
  try {
    sessionStorage.removeItem(KEY)
  } catch {
    // nothing to clear
  }
}
