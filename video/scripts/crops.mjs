// Enlarged crops of a prepared composition: for each beat, the pieces' area (every box drawn, with a
// margin) at 2x, once its change has settled. For looking at highlight states closely, which a contact
// sheet is too small to show. `node scripts/crops.mjs <dir> <outDir> <starts.json>`
import { createServer } from 'node:http'
import { existsSync, mkdirSync, readFileSync, statSync } from 'node:fs'
import { extname, join, normalize, resolve } from 'node:path'
import puppeteer from 'puppeteer-core'
import { findChrome } from './chrome.mjs'

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp' }
const dir = resolve(process.argv[2])
const out = resolve(process.argv[3])
const starts = JSON.parse(readFileSync(process.argv[4], 'utf8'))
mkdirSync(out, { recursive: true })
const server = createServer((req, res) => {
  const path = normalize(join(dir, decodeURIComponent(new URL(req.url, 'http://x').pathname)))
  if (!path.startsWith(dir) || !existsSync(path) || !statSync(path).isFile()) return res.writeHead(404).end()
  res.writeHead(200, { 'content-type': TYPES[extname(path)] ?? 'application/octet-stream' }).end(readFileSync(path))
})
await new Promise((ok) => server.listen(0, '127.0.0.1', ok))
const browser = await puppeteer.launch({ executablePath: findChrome(), headless: 'shell', args: ['--no-sandbox', '--disable-gpu'] })
try {
  const page = await browser.newPage()
  page.on('pageerror', (e) => console.error('PAGE ERROR', String(e.message ?? e), String(e.stack ?? '').split('\n').slice(1, 3).join(' ')))
  await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 2 })
  await page.goto(`http://127.0.0.1:${server.address().port}/index.html`, { waitUntil: 'load' })
  await page.waitForSelector('html[data-ready]', { timeout: 15000 })
  for (let i = 0; i < starts.length; i++) {
    const clip = await page.evaluate((t) => {
      window.__timelines.main.time(t, true)
      const boxes = [...document.querySelectorAll('#layer .p, #layer .cod')].filter((e) => parseFloat(getComputedStyle(e).opacity) > 0.05).map((e) => e.getBoundingClientRect())
      if (!boxes.length) return null
      const x = Math.max(0, Math.min(...boxes.map((b) => b.left)) - 24)
      const y = Math.max(0, Math.min(...boxes.map((b) => b.top)) - 24)
      return { x, y, width: Math.min(1920, Math.max(...boxes.map((b) => b.right)) + 24) - x, height: Math.min(1080, Math.max(...boxes.map((b) => b.bottom)) + 24) - y }
    }, starts[i] + 0.7)
    if (clip) await page.screenshot({ path: join(out, `beat-${String(i + 1).padStart(2, '0')}.png`), clip })
  }
} finally {
  await browser.close()
  server.close()
}
