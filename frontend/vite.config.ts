import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: 'localhost',
    port: 5173,
    strictPort: true,
  },
  build: {
    // ECharts 已按需拆分为独立懒加载 chunk；允许该图表依赖略高于
    // 默认 500 kB 的提示阈值。
    chunkSizeWarningLimit: 600,
  },
})
