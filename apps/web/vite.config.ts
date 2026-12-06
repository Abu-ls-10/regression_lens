import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
export default defineConfig({
  publicDir: "public/site",
  plugins: [
    react(),
    tailwindcss(),
    {
      name: "site-sharing-metadata",
      transformIndexHtml(html) {
        const domain =
          process.env.VERCEL_PROJECT_PRODUCTION_URL || process.env.VERCEL_URL;
        if (!domain) return html;
        const image = new URL("/branding/social-card.png", `https://${domain}`);
        return html.replaceAll(
          'content="/branding/social-card.png"',
          `content="${image.href}"`,
        );
      },
    },
  ],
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
});
