import { resolve } from 'node:path'
import { defineConfig } from 'vite'

// The look of a video is a theme file of tokens only. The default is src/theme.css (white, one
// accent); set VIDEO_THEME to another file to restyle without touching the code
// (VIDEO_THEME=src/theme.dark.css).
const theme = resolve(process.env.VIDEO_THEME || 'src/theme.css')

// Relative asset paths: HyperFrames serves the folder it is given, wherever that is.
export default defineConfig({
  base: './',
  build: { target: 'es2022' },
  resolve: { alias: { '@video-theme': theme } },
})
