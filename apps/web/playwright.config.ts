import { defineConfig } from "@playwright/test";
const gpu = process.env.DEMO_GPU_BROWSER_TEST === "1";
const baseURL = gpu ? "http://127.0.0.1:5174" : "http://127.0.0.1:5173";
export default defineConfig({
  testDir: "./e2e",
  use: {
    baseURL,
    browserName: "chromium",
    channel: process.env.CI ? undefined : "msedge",
    headless: true,
  },
  webServer: {
    command: gpu
      ? "node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort"
      : "npm run dev",
    url: baseURL,
    env: gpu ? { VITE_GRADIO_URL: "http://127.0.0.1:7861" } : {},
    reuseExistingServer: !process.env.CI,
  },
  reporter: "list",
});
