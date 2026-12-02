import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { nodePolyfills } from 'vite-plugin-node-polyfills'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [
    vue(),
    nodePolyfills({ include: ['buffer', 'path'], globals: { Buffer: true } }),
  ],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    host: true,
    port: 8080,
    proxy: {
      '/api': { target: 'http://backend:8000', changeOrigin: true, ws: true },
    },
  },
  build: { sourcemap: true },
})