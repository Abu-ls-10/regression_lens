import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig(({ command }) => ({
  publicDir: command === "build" ? false : "public",
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          gradio: ["@gradio/client"],
          motion: ["motion/react"],
        },
      },
    },
  },
}));
