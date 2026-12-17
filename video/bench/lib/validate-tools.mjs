import { spawnSync } from 'node:child_process'
import { mkdirSync, writeFileSync, existsSync } from 'node:fs'
import { dirname } from 'node:path'
import { resolve } from 'node:path'
import { extractFiles } from './text.mjs'

// Validation for arms (c) and (d): run the framework's own checker, never a render. These shell
// out to `npx hyperframes lint` and `tsc` (against real remotion types) and are only exercised on
// a real run; `--dry-run` and the tests skip them. Errors are parsed back into {where,message}
// for the retry loop.

export function runCommand(cmd, args, opts = {}) {
  const res = spawnSync(cmd, args, { encoding: 'utf8', ...opts })
  return { code: res.status, stdout: res.stdout ?? '', stderr: res.stderr ?? '' }
}

// Split a checker's output into error lines. Falls back to the whole stderr when the command
// failed but no line reads as an error, so a silent failure is still reported.
function errorLines(out, err, code) {
  const lines = [...String(out ?? '').split('\n'), ...String(err ?? '').split('\n')]
  const hits = lines.filter((l) => /error|failed|not found|missing|cannot|invalid/i.test(l)).map((l) => l.trim()).filter(Boolean)
  if (hits.length) return hits.slice(0, 20)
  if (code !== 0) return [String(err ?? '').trim().split('\n')[0] || `exited ${code}`].filter(Boolean)
  return []
}

export function validateHyperFrames(output, workDir) {
  const files = extractFiles(output)
  const index = files['index.html'] ?? files.default ?? String(output)
  const dir = resolve(workDir, 'hf')
  mkdirSync(dir, { recursive: true })
  for (const [path, content] of Object.entries(files)) {
    if (path === 'default') continue
    const target = resolve(dir, path)
    if (!target.startsWith(dir + '/')) continue // a model's path never leaves the scratch folder
    mkdirSync(dirname(target), { recursive: true })
    writeFileSync(target, content)
  }
  writeFileSync(resolve(dir, 'index.html'), index)
  const r = runCommand('npx', ['--yes', 'hyperframes@0.10.46', 'lint', dir])
  const errors = errorLines(r.stdout, r.stderr, r.code).map((message) => ({ where: 'hyperframes', message }))
  return { ok: errors.length === 0, errors, note: `npx hyperframes lint exited ${r.code}` }
}

const REMOTION_PKG = {
  name: 'bench-remotion-scratch',
  private: true,
  type: 'module',
  dependencies: {
    remotion: '^4.0.0',
    '@remotion/cli': '^4.0.0',
    react: '^18.3.1',
    'react-dom': '^18.3.1',
  },
  devDependencies: {
    typescript: '^5.5.0',
    '@types/react': '^18.3.0',
  },
}

const REMOTION_TSCONFIG = {
  compilerOptions: {
    target: 'ES2022',
    lib: ['DOM', 'DOM.Iterable', 'ES2022'],
    module: 'ESNext',
    moduleResolution: 'Bundler',
    jsx: 'react-jsx',
    noEmit: true,
    strict: false,
    skipLibCheck: true,
    esModuleInterop: true,
    allowSyntheticDefaultImports: true,
    forceConsistentCasingInFileNames: true,
    types: ['react'],
  },
  include: ['src'],
}

function ensureRemotionScratch(workDir) {
  const dir = resolve(workDir, 'remotion')
  mkdirSync(resolve(dir, 'src'), { recursive: true })
  writeFileSync(resolve(dir, 'package.json'), JSON.stringify(REMOTION_PKG, null, 2) + '\n')
  writeFileSync(resolve(dir, 'tsconfig.json'), JSON.stringify(REMOTION_TSCONFIG, null, 2) + '\n')
  writeFileSync(resolve(dir, 'src', 'index.ts'), "import './Root';\n")
  if (!existsSync(resolve(dir, 'node_modules'))) {
    runCommand('npm', ['install', '--no-audit', '--no-fund'], { cwd: dir })
  }
  return dir
}

export function validateRemotion(output, workDir) {
  const files = extractFiles(output)
  const root = files['Root.tsx'] ?? files.default ?? String(output)
  const dir = ensureRemotionScratch(workDir)
  for (const [path, content] of Object.entries(files)) {
    if (path === 'default' || path === 'Root.tsx') continue
    const target = resolve(dir, 'src', path)
    if (!target.startsWith(resolve(dir, 'src') + '/')) continue
    mkdirSync(dirname(target), { recursive: true })
    writeFileSync(target, content)
  }
  writeFileSync(resolve(dir, 'src', 'Root.tsx'), root)
  const r = runCommand(resolve(dir, 'node_modules', '.bin', 'tsc'), ['--noEmit', '-p', resolve(dir, 'tsconfig.json')])
  const errors = errorLines(r.stdout, r.stderr, r.code).map((message) => ({ where: 'remotion', message }))
  return { ok: errors.length === 0, errors, note: `tsc exited ${r.code}` }
}
