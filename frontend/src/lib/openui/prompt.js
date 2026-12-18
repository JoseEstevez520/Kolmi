// The catalogue without renderers, for `openui generate` (it loads this file in Node, where
// elastic-ui's components cannot run). Only the names, schemas and descriptions reach the
// prompt, so a stub renderer is enough. Run `npm run page-prompt` after changing catalog.js.
import { buildLibrary, promptOptions } from './catalog.js'

const stub = { render: () => null }

export const library = buildLibrary(
  new Proxy({}, { get: () => stub }),
)

// The course catalogue, for the course writer's prompt (scripts/page-prompt.mjs).
export const courseLibrary = buildLibrary(new Proxy({}, { get: () => stub }), { course: true })

// Explore's library, for the spec the backend checks its generated pieces against.
export const exploreLibrary = buildLibrary(new Proxy({}, { get: () => stub }), { explore: true })

export { promptOptions }
