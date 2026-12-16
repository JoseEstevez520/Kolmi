// Which course videos a person has watched: kept in this browser, keyed by the person's id so one
// account's watched pills never dim another's on a shared machine.
export function watchedKey(userId) {
  return `kolmi.videos.watched.${String(userId || 'anonymous')}`
}

export function readVideoWatched(userId, storage = globalThis.localStorage) {
  if (!storage) return new Set()
  try {
    const saved = JSON.parse(storage.getItem(watchedKey(userId)) || '[]')
    return new Set(Array.isArray(saved) ? saved : [])
  } catch {
    return new Set()
  }
}

export function markVideoWatched(userId, fileId, storage = globalThis.localStorage) {
  if (!storage) return
  try {
    const saved = readVideoWatched(userId, storage)
    saved.add(fileId)
    storage.setItem(watchedKey(userId), JSON.stringify([...saved]))
  } catch {
    // Storage blocked: it just does not remember.
  }
}
