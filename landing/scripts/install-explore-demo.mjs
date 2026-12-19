import { cp, mkdir, rename, rm, stat } from 'node:fs/promises'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const [directory] = process.argv.slice(2)
if (!directory) throw new Error('Pass the demo build directory (frontend/dist/explore-demo).')

const source = resolve(directory)
const target = fileURLToPath(new URL('../public/explore-demo/', import.meta.url))
await stat(join(source, 'explore-demo.html'))
await stat(join(source, 'assets'))
await mkdir(target, { recursive: true })
await rm(join(target, 'assets'), { recursive: true, force: true })
await cp(join(source, 'assets'), join(target, 'assets'), { recursive: true })
await cp(join(source, 'explore-demo.html'), join(target, 'explore-demo.html'))
await rename(join(target, 'explore-demo.html'), join(target, 'index.html'))
