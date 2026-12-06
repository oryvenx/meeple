import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv } from 'vite'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const envDir = process.env.VITE_PORT ? process.cwd() : '..'
  const env = loadEnv(mode, envDir, 'VITE_')
  const port = Number(process.env.VITE_PORT ?? env.VITE_PORT)

  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error('VITE_PORT in the root .env must be a valid port number')
  }

  return {
    envDir,
    plugins: [vue(), tailwindcss()],
    server: {
      port,
      strictPort: true,
    },
  }
})
