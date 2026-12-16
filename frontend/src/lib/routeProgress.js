// The Route to pick up: the one with a next page whose latest activity (a completed page or a
// solved exercise) is the most recent.
export function continueRoute(routes = []) {
  let best = null
  for (const route of routes) {
    if (!route.last_activity_at || !route.next_page_id) continue
    if (!best || String(route.last_activity_at || '') > String(best.last_activity_at || '')) best = route
  }
  return best
}
