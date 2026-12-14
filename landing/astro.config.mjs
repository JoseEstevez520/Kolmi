import tailwindcss from '@tailwindcss/vite'
import vue from '@astrojs/vue'
import { defineConfig } from 'astro/config'

// A static site: every page is rendered to HTML at build time, so crawlers read the text without
// running JavaScript, and only the islands (`client:*`) ship any. `appEntrypoint` installs
// elastic-ui in every Vue app, the ones rendered at build time and each island in the browser.
// `fs.allow` lets the dev server read the library's Spanish labels, which live in the app and are
// shared, not copied.
export default defineConfig({
  site: 'https://kolmi.es',
  output: 'static',
  trailingSlash: 'ignore',
  build: { format: 'directory' },
  integrations: [vue({ appEntrypoint: '/src/vue-app.js' })],
  vite: {
    plugins: [tailwindcss()],
    server: { fs: { allow: ['..'] } },
  },
})
