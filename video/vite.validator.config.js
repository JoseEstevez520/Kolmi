import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'

// `npm run build:validator`: the plan validator as a single IIFE (global `kolmiVideo`) in
// OUT_DIR (default ./dist-validator), for hosts that embed V8 instead of running Node.
export default defineConfig({
  define: { 'process.env.NODE_ENV': '"production"' },
  build: {
    outDir: process.env.OUT_DIR ?? 'dist-validator',
    emptyOutDir: false,
    minify: true,
    target: 'es2020',
    lib: { entry: fileURLToPath(new URL('./src/validator-entry.js', import.meta.url)), name: 'kolmiVideo', formats: ['iife'], fileName: () => 'validator.js' },
  },
})
