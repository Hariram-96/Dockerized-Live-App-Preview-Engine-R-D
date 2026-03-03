import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import preload from 'vite-plugin-preload'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    preload({
      includeJs: true,
      includeCss: true,
      mode: 'preload',
    }),
  ],
  server: {
    host: '0.0.0.0',
    port: 5173,
    cors: true,
    hmr: {
      // Critical: HMR WebSocket connects through Traefik on port 80
      // Without this, HMR tries port 5173 which isn't exposed
      clientPort: 80,
    },
  },
  build: {
    target: 'esnext',
    outDir: 'build',
    minify: 'esbuild',
    cssCodeSplit: true,
    rollupOptions: {
      output: {
        manualChunks: (id) => {
          if (id.includes('node_modules/react') || id.includes('node_modules/react-dom')) {
            return 'react-vendor';
          }
          if (id.includes('node_modules/lucide-react')) {
            return 'icons-vendor';
          }
          if (id.includes('node_modules/recharts')) {
            return 'recharts-vendor';
          }
          if (id.includes('node_modules')) {
            return 'vendor';
          }
        },
      },
    },
    chunkSizeWarningLimit: 1000,
  },
})
