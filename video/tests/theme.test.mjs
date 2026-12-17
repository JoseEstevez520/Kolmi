import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

// Theming: the look of a video is tokens only, in src/theme.css (the default, light) or another
// file passed at build time with VIDEO_THEME. A theme defines the same tokens; only their values change.

const root = fileURLToPath(new URL('..', import.meta.url))
const tokenKeys = (css) => [...css.matchAll(/(--v-[a-z-]+):/g)].map((m) => m[1]).sort()

test('the light and dark themes define the same tokens', () => {
  const light = readFileSync(join(root, 'src/theme.css'), 'utf8')
  const dark = readFileSync(join(root, 'src/theme.dark.css'), 'utf8')
  assert.deepEqual(tokenKeys(light), tokenKeys(dark), 'a theme must define the same tokens as the default')
  assert.match(light, /--v-bg:\s*#ffffff/)
  assert.match(dark, /--v-bg:\s*#0f1115/)
})

test('the stage reads only tokens the themes define', () => {
  const css = readFileSync(join(root, 'src/style.css'), 'utf8') + readFileSync(join(root, 'src/engine/stage.js'), 'utf8')
  const defined = new Set(tokenKeys(readFileSync(join(root, 'src/theme.css'), 'utf8')))
  const used = [...css.matchAll(/var\((--v-[a-z-]+)\)/g)].map((m) => m[1])
  for (const token of used) assert.ok(defined.has(token), `${token} is used but no theme defines it`)
})

test('the dark theme builds and its tokens reach the output', () => {
  const out = mkdtempSync(join(tmpdir(), 'video-theme-'))
  try {
    execFileSync(process.execPath, ['node_modules/vite/bin/vite.js', 'build', '--outDir', out], {
      cwd: root,
      env: { ...process.env, VIDEO_THEME: 'src/theme.dark.css' },
      stdio: 'pipe',
    })
    const assets = join(out, 'assets')
    const css = readFileSync(join(assets, readdirSync(assets).find((f) => f.endsWith('.css'))), 'utf8')
    assert.match(css, /#0f1115/, 'the dark background token is in the built CSS')
    assert.doesNotMatch(css, /--v-bg:#ffffff|--v-bg:\s*#fff\b/, 'the light background token is not in a dark build')
  } finally {
    rmSync(out, { recursive: true, force: true })
  }
})
