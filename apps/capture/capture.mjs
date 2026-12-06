// Local owner-only worker; dependencies come from apps/web's existing installation.
import { chromium } from "../web/node_modules/playwright/index.mjs";
import { platform } from "node:os";

let input = "";
for await (const chunk of process.stdin) input += chunk;
const { url, width, height, proxy } = JSON.parse(input);
const browser = await chromium.launch({
  ...(platform() === "win32" ? { channel: "msedge" } : {}),
  chromiumSandbox: true,
  proxy: { server: proxy, bypass: "<-loopback>" },
  args: [
    "--disable-quic",
    "--disable-background-networking",
    "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
  ],
});
try {
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: 1,
    locale: "en-US",
    timezoneId: "UTC",
    colorScheme: "light",
    reducedMotion: "reduce",
    serviceWorkers: "block",
    acceptDownloads: false,
  });
  let requests = 0;
  await context.route("**/*", (route) => {
    const u = new URL(route.request().url());
    if (
      ++requests > 100 ||
      !["https:", "data:", "about:", "blob:"].includes(u.protocol)
    )
      return route.abort();
    return route.continue();
  });
  await context.routeWebSocket("**/*", (ws) => ws.close());
  context.on("page", (page) => {
    if (context.pages().length > 1) page.close();
  });
  const page = await context.newPage();
  page.on("dialog", (dialog) => dialog.dismiss());
  const response = await page.goto(url, {
    waitUntil: "domcontentloaded",
    timeout: 20000,
  });
  if (!response || response.status() >= 400)
    throw Error("Page did not load successfully");
  await page.evaluate(() =>
    Promise.race([
      document.fonts.ready,
      new Promise((r) => setTimeout(r, 3000)),
    ]),
  );
  await page.waitForTimeout(750);
  const png = await page.screenshot({
    type: "png",
    fullPage: false,
    animations: "disabled",
    timeout: 10000,
  });
  if (png.length > 10 * 1024 * 1024)
    throw Error("Screenshot exceeds upload limit");
  process.stdout.write(
    JSON.stringify({
      png_base64: png.toString("base64"),
      metadata: {
        requested_url: url,
        final_url: page.url(),
        viewport: { width, height },
        device_scale_factor: 1,
        locale: "en-US",
        timezone: "UTC",
        color_scheme: "light",
        frame: "viewport",
        captured_at: new Date().toISOString(),
        settle_ms: 750,
        source: "local-playwright",
        browser_version: browser.version(),
      },
    }),
  );
} finally {
  await browser.close();
}
