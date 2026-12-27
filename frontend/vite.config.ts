import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      // Proxy REST calls to FastAPI during local development
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
      // Proxy WebSocket calls (used starting in Phase 4)
      "/ws": {
        target: "ws://127.0.0.1:8000",
        ws: true,
      },
    },
  },
});
