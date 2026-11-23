import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In production Django serves the build from /static/ via WhiteNoise.
// In development Vite serves on :5173 and proxies API calls to Django on :8000.
export default defineConfig(({ command }) => ({
  plugins: [react()],
  base: command === "build" ? "/static/" : "/",
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/admin": "http://127.0.0.1:8000",
      "/media": "http://127.0.0.1:8000",
    },
  },
}));
