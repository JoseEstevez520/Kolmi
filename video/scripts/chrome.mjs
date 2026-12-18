import { existsSync, readdirSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'

export function findChrome() {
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
