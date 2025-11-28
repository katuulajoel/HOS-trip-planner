import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  // Look for .env one level up so root-level .env works for both backend and frontend.
  envDir: "..",
  plugins: [react()],
  server: {
    port: 5173,
  },
});
