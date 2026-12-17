import educational from './educational/index.js'

// The registry of domains. A domain is a folder here with its own skill, sets and criteria; the
// engine (src/catalog, src/validate.js, src/render) only ever reads this object. To add one:
// create src/domains/<name>/index.js (see README.md) and list it below, or call
// registerDomain() at runtime (tests and external packages do). The engine files do not change.
export const DOMAINS = { educational }

export function registerDomain(domain) {
  if (!domain?.name || DOMAINS[domain.name]) throw new Error(`Cannot register domain "${domain?.name}"`)
  DOMAINS[domain.name] = domain
}

export function unregisterDomain(name) {
  delete DOMAINS[name]
}
