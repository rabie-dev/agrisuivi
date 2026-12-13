import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// En développement (npm run dev), les appels /api sont redirigés vers la gateway.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000" },
  },
});
