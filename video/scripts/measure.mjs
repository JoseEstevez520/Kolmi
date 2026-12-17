// Lays a prepared composition folder out in headless Chrome and prints the page's own report as
// JSON: {errors, overflow:[{scene, part, reason}], duration}. `node scripts/measure.mjs <dir>`.
// The folder is what the worker renders (index.html, assets, video-data.js); nothing is captured.
// The browser is CHROME_PATH, or the chrome-headless-shell HyperFrames downloads.
import { createServer } from 'node:http'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { homedir } from 'node:os'
import { extname, join, normalize, resolve } from 'node:path'
import puppeteer from 'puppeteer-core'

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml' }

function findChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH
  const base = join(homedir(), '.cache/hyperframes/chrome/chrome-headless-shell')
  if (existsSync(base)) {
    for (const version of readdirSync(base).sort().reverse()) {
      const dir = join(base, version)
      for (const sub of readdirSync(dir)) {
        const exe = join(dir, sub, 'chrome-headless-shell')
        if (existsSync(exe)) return exe
      }
    }
  }
  throw new Error('No Chrome found: set CHROME_PATH')
}

const dir = resolve(process.argv[2] ?? '.')
const server = createServer((req, res) => {
  const path = normalize(join(dir, decodeURIComponent(new URL(req.url, 'http://x').pathname)))
  if (!path.startsWith(dir) || !existsSync(path) || !statSync(path).isFile()) {
    res.writeHead(404).end()
    return
  }
  res.writeHead(200, { 'content-type': TYPES[extname(path)] ?? 'application/octet-stream' }).end(readFileSync(path))
})
await new Promise((ok) => server.listen(0, '127.0.0.1', ok))
const browser = await puppeteer.launch({ executablePath: findChrome(), headless: 'shell', args: ['--no-sandbox', '--disable-gpu'] })
try {
  const page = await browser.newPage()
  await page.setViewport({ width: 1280, height: 720 })
  const problems = []
  page.on('pageerror', (e) => problems.push(String(e.message ?? e)))
  await page.goto(`http://127.0.0.1:${server.address().port}/index.html`, { waitUntil: 'load' })
  await page.waitForSelector('html[data-ready]', { timeout: 15000 }).catch(() => problems.push('the page never finished drawing the plan'))
  const report = (await page.evaluate(() => window.__VIDEO_REPORT__)) ?? { errors: [], overflow: [], duration: 0 }
  report.errors = [...(report.errors ?? []), ...problems]
  process.stdout.write(JSON.stringify(report))
} finally {
  await browser.close()
  server.close()
}
