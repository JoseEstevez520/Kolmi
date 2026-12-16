import { api } from './api.js'

// What may be attached. The same limits as backend/app/files.py, which is the one that decides:
// this only lets the picker refuse a file before it goes up.
export const MAX_FILE_BYTES = 20 * 1024 * 1024
export const MAX_FILES_PER_NOTE = 5

export const KINDS = {
  zip: ['zip'],
  pdf: ['pdf'],
  image: ['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'avif'],
  text: ['txt', 'md', 'markdown', 'rst', 'log'],
  data: ['json', 'csv', 'tsv', 'xml'],
  config: ['yml', 'yaml', 'toml', 'ini', 'cfg', 'conf', 'properties', 'gradle', 'lock', 'gitignore'],
  code: [
    'py', 'js', 'mjs', 'ts', 'jsx', 'tsx', 'vue', 'svelte', 'html', 'css', 'scss', 'java', 'kt',
    'c', 'h', 'cpp', 'hpp', 'cs', 'go', 'rs', 'rb', 'php', 'swift', 'sql', 'r', 'lua', 'dart', 'ipynb',
  ],
  video: ['mp4', 'webm'],
}
const KIND_BY_EXT = new Map(
  Object.entries(KINDS).flatMap(([kind, exts]) => exts.map((ext) => [ext, kind])),
)
const ALL_EXTENSIONS = Object.values(KINDS).flat()
export const VIDEO_EXTENSIONS = KINDS.video
export const ACCEPT = ALL_EXTENSIONS.map((ext) => `.${ext}`).join(',')
export const VIDEO_ACCEPT = VIDEO_EXTENSIONS.map((ext) => `.${ext}`).join(',')
// Notes and pages never take videos: those are study material on a course, group or topic only.
export const NOTE_ACCEPT = ALL_EXTENSIONS.filter((ext) => !VIDEO_EXTENSIONS.includes(ext))
  .map((ext) => `.${ext}`)
  .join(',')

export function kindOf(name) {
  const base = String(name || '').split('/').pop().toLowerCase()
  const dot = base.lastIndexOf('.')
  return KIND_BY_EXT.get(dot >= 0 ? base.slice(dot + 1) : base) ?? null
}

// A file's size as people say it: 1.4 MB, 820 KB.
export function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  const units = ['KB', 'MB', 'GB']
  const i = Math.min(units.length - 1, Math.floor(Math.log(bytes) / Math.log(1024)) - 1)
  const value = bytes / 1024 ** (i + 1)
  return `${value < 10 ? value.toFixed(1) : Math.round(value)} ${units[i]}`
}

// The download link is short-lived and the request carries the session, so the link is asked
// for at the click and followed at once.
export async function downloadFile(fileId) {
  const { url } = await api.fileLink(fileId)
  const link = document.createElement('a')
  link.href = url
  link.rel = 'noopener'
  document.body.append(link)
  link.click()
  link.remove()
}

// The watch link lasts long enough for a lesson and lets the browser seek with range requests.
export async function videoUrl(fileId) {
  const { url } = await api.videoLink(fileId)
  return url
}

// A video's length as people write it: 0:42, 3:07.
export function formatDuration(seconds) {
  const n = Math.round(Number(seconds) || 0)
  if (!Number.isFinite(n) || n <= 0) return ''
  const m = Math.floor(n / 60)
  const s = n % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

// Read a local video's duration before uploading, so the course pill can show it.
export function videoDuration(file) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file)
    const video = document.createElement('video')
    let settled = false
    const done = (value) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      video.removeAttribute('src')
      URL.revokeObjectURL(url)
      resolve(value)
    }
    const timer = setTimeout(() => done(null), 5000)
    video.preload = 'metadata'
    video.onloadedmetadata = () => done(Number.isFinite(video.duration) && video.duration > 0 ? video.duration : null)
    video.onerror = () => done(null)
    video.src = url
  })
}
