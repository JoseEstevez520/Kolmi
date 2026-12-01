import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'

// Development only: a folder of course data (COURSE_DIR) to look over without a server, at
// /dev/route/<course>/<page>. Without it the alias points at an empty folder.
const course = process.env.COURSE_DIR || fileURLToPath(new URL('./src/dev-course', import.meta.url))

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue(), tailwindcss()],
  resolve: { alias: { '@course': course } },
  server: { fs: { allow: [fileURLToPath(new URL('.', import.meta.url)), course] } },
  // vue-i18n's feature flags, so its esm-bundler build tree-shakes what the app does not use:
  // the Composition API only, no legacy API and no devtools in production.
  define: {
    __VUE_I18N_FULL_INSTALL__: true,
    __VUE_I18N_LEGACY_API__: false,
    __INTLIFY_PROD_DEVTOOLS__: false,
  },
})
