import { createParser } from '@openuidev/lang-core'
import './style.css'
import { buildLibrary, ROOT } from './catalog/index.js'
import { pieceTable } from './catalog/subjects.js'
import { toVideo } from './engine/model.js'
import { layoutVideo, soundEvents } from './engine/layout.js'
import { buildStage, measureOverflow, measureLegibility } from './engine/stage.js'
import { setAssets } from './engine/assets.js'

// The page HyperFrames captures. `window.__VIDEO__` (video-data.js, written by the worker) holds the
// plan in OpenUI Lang, its subject and when each beat starts; the plan is parsed by the real OpenUI
// parser and drawn by the stage. The timeline is registered synchronously at load: HyperFrames waits
// for `window.__timelines.main` and a later registration costs it a 45 s timeout.
const data = window.__VIDEO__
setAssets(data.images)
const root = document.getElementById('video')
window.__timelines = window.__timelines || {}

const library = buildLibrary({}, data.subject)
const parsed = createParser(library.toJSONSchema(), ROOT).parse(data.source)
const video = toVideo(parsed.root)
const beats = layoutVideo(video, pieceTable())
const starts = data.starts?.length === beats.length ? data.starts : beats.map((_, i) => i * 3)
const total = data.total ?? starts[starts.length - 1] + 3

if (!data.subtitles) root.querySelector('#sub').style.display = 'none'
const tl = buildStage(root, beats, starts, total, data.lead ?? 0)
root.setAttribute('data-duration', total.toFixed(6))
window.__timelines.main = tl
const starts0 = starts.map((t, i) => (i === 0 ? data.lead ?? 0 : t))
const legibility = measureLegibility(root, tl, starts0)
window.__VIDEO_REPORT__ = {
  errors: (parsed.meta?.errors ?? []).map((e) => e.message ?? String(e)),
  problems: beats.flatMap((b, i) => b.problems.map((p) => `Beat ${i + 1}: ${p}`)),
  overflow: measureOverflow(root, tl, starts.map((t, i) => (i === 0 ? data.lead ?? 0 : t))),
  small: legibility.small,
  overlaps: legibility.overlaps,
  legibility: { min_px: legibility.minPx, min_phone_px: legibility.minPhone },
  sounds: soundEvents(beats),
  beats: beats.length,
  duration: total,
}
document.documentElement.setAttribute('data-ready', '')
