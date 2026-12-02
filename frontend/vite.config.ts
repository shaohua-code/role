import { fileURLToPath, URL } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // 本地直连开发默认用原生文件事件；Compose bind mount 需显式开启轮询以免 HMR 失效。
  const devWatchPolling = env.VITE_DEV_USE_POLLING === 'true' || env.CI_DOCKER === 'true'
  const pollingInterval = Number(env.VITE_DEV_POLLING_INTERVAL || 1000)
  return {
    plugins: [vue(), tailwindcss()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    server: {
      watch: devWatchPolling ? {
        usePolling: true,
        interval: Number.isFinite(pollingInterval) && pollingInterval > 0 ? pollingInterval : 1000,
      } : undefined,
      proxy: {
        '/api': {
          target: env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000',
          changeOrigin: true,
        },
      },
    },
    build: {
      rollupOptions: {
        output: {
          // Vue 运行时被入口与所有异步页面共用，单独成 chunk 便于长期缓存。
          // ant-design-vue 不再手工合并为单个 chunk：手工分组会把仅异步页面用到的表格、日期选择等
          // 一并拉进首屏 modulepreload，改为交给打包器按「静态可达 / 动态可达」自动拆分，
          // 登录页与壳层真正用到的组件仍随入口加载，管理台组件跟随各页面的动态 import 进入异步 chunk。
          manualChunks(id) {
            if (id.includes('node_modules/vue') || id.includes('node_modules/@vue')) {
              return 'vue-vendor'
            }
          },
        },
      },
    },
  }
})
