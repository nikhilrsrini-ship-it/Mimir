import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// host: true is Vite's `--host`: listen on 0.0.0.0 so phones on the same
// LAN can open http://<laptop-ip>:5173
export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    strictPort: true,
  },
  preview: {
    host: true,
    port: 5173,
    strictPort: true,
  },
});
