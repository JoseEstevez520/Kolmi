import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// Relative asset paths: HyperFrames serves the folder it is given, wherever that is.
export default defineConfig({ base: './', plugins: [vue(), tailwindcss()], build: { target: 'es2022' } })
