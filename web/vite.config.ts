import react from '@vitejs/plugin-react';
import { lovinspPlugin } from 'lovinsp';
import { defineConfig } from 'vite';

// lovinsp 必须排在 react() 之前；dev 下 Option+Shift 点元素跳源码。
export default defineConfig({
  plugins: [lovinspPlugin({ bundler: 'vite' }), react()],
  server: {
    port: 5273,
    // 续抓后端：先跑 `python3 serve.py`（:8765），这里把 /api 代理过去。
    proxy: { '/api': 'http://localhost:8765' },
  },
});
