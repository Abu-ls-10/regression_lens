import { defineConfig } from "@playwright/test";
const gpu = process.env.DEMO_GPU_BROWSER_TEST === "1";
const privateSpace = process.env.DEMO_PRIVATE_SPACE_BROWSER_TEST === "1";
const baseURL = privateSpace
  ? "http://127.0.0.1:5175"
  : gpu
    ? "http://127.0.0.1:5174"
    : "http://127.0.0.1:5173";
export default defineConfig({
  testDir: "./e2e",
  use: {
    baseURL,
    browserName: "chromium",
    channel: process.env.CI ? undefined : "msedge",
    headless: true,
  },
  webServer: {
    command: privateSpace
      ? "node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5175 --strictPort"
      : gpu
        ? "node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort"
        : "npm run dev",
    url: baseURL,
    env: privateSpace
      ? { VITE_GRADIO_URL: "http://127.0.0.1:7864" }
      : gpu
        ? { VITE_GRADIO_URL: "http://127.0.0.1:7861" }
        : {},
    reuseExistingServer: !process.env.CI,
  },
  reporter: "list",
});
