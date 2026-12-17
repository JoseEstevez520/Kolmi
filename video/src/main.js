import { createApp, h } from 'vue'
import { Renderer } from '@openuidev/vue-lang'
import './style.css'
import { buildLibrary } from './catalog/index.js'
import { renderers } from './render/index.js'
import { measureOverflow } from './overflow.js'
import { buildTimeline } from './timeline.js'

// The page HyperFrames captures. `window.__VIDEO__` (video-data.js, written by the worker) holds
// the plan's OpenUI Lang, its subject and the measured timings; the plan is drawn by the same
// OpenUI renderer the app uses, over elastic-ui.
const data = window.__VIDEO__
const root = document.getElementById('video')
window.__timelines = window.__timelines || {}

const library = buildLibrary(renderers, data.subject)
const errors = []
createApp({
  render: () => h(Renderer, { response: data.source, library, onError: (e) => errors.push(...e) }),
}).mount(document.getElementById('stage'))

// Mounting is synchronous, so the timeline is registered before the page's load event: HyperFrames
// waits for `window.__timelines.main` and a later registration costs it a 45 s timeout.
const { tl, total } = buildTimeline(root, data.timing)
root.setAttribute('data-duration', total.toFixed(6))
window.__timelines.main = tl
window.__VIDEO_REPORT__ = { errors: errors.map((e) => e.message ?? String(e)), overflow: measureOverflow(root), duration: total }
document.documentElement.setAttribute('data-ready', '')
