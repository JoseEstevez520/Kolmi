import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

// Theming: the look of a video is tokens only, in src/theme.css (the default, dark) or another
// file passed at build time with VIDEO_THEME. A theme must define the same set of tokens; only
// their values (and color-scheme) change.

const root = fileURLToPath(new URL('..', import.meta.url))
const tokenKeys = (css) => [...css.matchAll(/(--[a-z-]+):/g)].map((m) => m[1]).sort()

test('the dark and light themes define the same tokens', () => {
  const dark = readFileSync(join(root, 'src/theme.css'), 'utf8')
  const light = readFileSync(join(root, 'src/theme.light.css'), 'utf8')
  assert.deepEqual(tokenKeys(dark), tokenKeys(light), 'a theme must define the same tokens as the default')
  assert.match(dark, /color-scheme:\s*dark/)
  assert.match(dark, /--color-bg:\s*#0d0d0c/)
  assert.match(light, /color-scheme:\s*light/)
  assert.match(light, /--color-bg:\s*#f8f7f4/)
})

test('the light theme builds and its tokens reach the output', () => {
  const out = mkdtempSync(join(tmpdir(), 'video-theme-'))
  try {
    execFileSync(process.execPath, ['node_modules/vite/bin/vite.js', 'build', '--outDir', out], {
      cwd: root,
      env: { ...process.env, VIDEO_THEME: 'src/theme.light.css' },
      stdio: 'pipe',
    })
    const assets = join(out, 'assets')
    const cssFile = readdirSync(assets).find((f) => f.endsWith('.css'))
    assert.ok(cssFile, 'a CSS bundle is produced')
    const css = readFileSync(join(assets, cssFile), 'utf8')
    assert.match(css, /#f8f7f4/, 'the light background token is in the built CSS')
    assert.doesNotMatch(css, /#0d0d0c/, 'the dark background token is not in a light build')
  } finally {
    rmSync(out, { recursive: true, force: true })
  }
})
