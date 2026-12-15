import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
export default defineConfig({ plugins: [vue()], server: { port: 5176, proxy: { '/auth': 'http://localhost:8010', '/documents': 'http://localhost:8010' } } })
