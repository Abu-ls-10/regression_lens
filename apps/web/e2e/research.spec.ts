import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";

test("installed DINO returns a real saved-case prediction in the playground", async ({
  page,
}) => {
  test.skip(
    !process.env.DEMO_DINO_TEST,
    "Requires the selected DINO checkpoint and local backend",
  );
  const inferenceTimeout = Number(
    process.env.DEMO_INFERENCE_TIMEOUT_MS || 600000,
  );
  test.setTimeout(inferenceTimeout + 30000);
  const file = resolve(
    process.cwd(),
    "../../outputs/demo/parity/dino/fixtures.jsonl",
  );
  const row = JSON.parse(readFileSync(file, "utf8").trim().split("\n")[1]);
  await page.goto("/playground");
  for (const name of ["FC-Siam-diff", "SigLIP", "SAM2 B"])
    await page.getByLabel(name, { exact: true }).uncheck();
  await page
    .getByLabel("Expected screenshot", { exact: true })
    .setInputFiles(resolve(dirname(file), row.expected));
  await page
    .getByLabel("Actual screenshot", { exact: true })
    .setInputFiles(resolve(dirname(file), row.actual));
  await page.getByRole("button", { name: "Run selected models" }).click();
  const result = page.locator(".model-result");
  await expect(result).toHaveCount(1);
  await expect(result.locator(".result-details")).toContainText(
    row.prediction.score.toFixed(4),
    { timeout: inferenceTimeout },
  );
  await expect(page.locator(".prediction-layer rect")).toHaveCount(1);
  await expect(
    page.getByLabel("Enable paid Kimi verification"),
  ).not.toBeChecked();
  await page.screenshot({ path: "test-results/dino-live.png", fullPage: true });
});
test("research remains accessible independently of inference backend", async ({
  page,
}) => {
  await page.goto("/research");
  await expect(
    page.getByRole("heading", { name: "Beyond pixel differences." }),
  ).toBeVisible();
  for (const name of ["DINOv2 B", "FC-Siam-diff", "SigLIP", "SAM2 B"])
    await expect(
      page.getByRole("heading", { name, exact: true }),
    ).toBeVisible();
  await page.getByRole("link", { name: "Playground", exact: true }).click();
  for (const name of ["DINOv2 B", "FC-Siam-diff", "SigLIP", "SAM2 B"]) {
    const choice = page.getByRole("checkbox", { name, exact: true });
    await expect(choice).toBeVisible();
    await expect(choice).toBeEnabled();
  }
  await expect(
    page.getByRole("button", { name: "Run selected models" }),
  ).toBeDisabled();
  await expect(
    page.getByLabel("Enable paid Kimi verification"),
  ).not.toBeChecked();
});
test("recorded explorer has aligned native geometry and no live API calls", async ({
  page,
}) => {
  const live: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes(":7860")) live.push(r.url());
  });
  await page.goto("/explorer");
  await page.getByRole("button", { name: "Box overlap", exact: true }).click();
  await expect(page.getByText(/Average intersection over union/)).toBeVisible();
  await page.getByText("All benchmark scores", { exact: true }).click();
  await expect(
    page.getByRole("columnheader", { name: "Official accuracy" }),
  ).toBeVisible();
  await expect(
    page
      .getByRole("heading", { name: "Compare model evidence" })
      .or(page.getByText(/Recorded examples could not be loaded/)),
  ).toBeVisible();
  const installed = await page
    .getByRole("heading", { name: "Compare model evidence" })
    .isVisible();
  if (!installed) {
    await expect(
      page.getByText(/Recorded examples could not be loaded/),
    ).toBeVisible();
    return;
  }
  await page.getByRole("button", { name: "Reveal ground truth" }).click();
  await expect(page.locator(".truth")).toBeVisible();
  await page.getByRole("button", { name: "side", exact: true }).click();
  await expect(page.locator(".side-grid")).toBeVisible();
  await page.getByRole("button", { name: "overlay", exact: true }).click();
  await expect(page.getByLabel("Expected image opacity")).toBeVisible();
  await page.getByLabel("Expected image opacity").fill("25");
  await expect(page.locator(".expected-layer")).toHaveCSS("opacity", "0.25");
  await page.getByRole("button", { name: "4 models", exact: true }).click();
  await expect(page.locator(".four-grid .image-frame")).toHaveCount(4);
  await page.screenshot({ path: "test-results/benchmark.png", fullPage: true });
  expect(live).toEqual([]);
});

test("FC-Siam replay shows saved explanations, verdicts and skipped controls", async ({
  page,
}) => {
  const image =
    "data:image/svg+xml," +
    encodeURIComponent(
      '<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128"><rect width="128" height="128" fill="white"/></svg>',
    );
  const example = (control: boolean) => ({
    id: control ? "control" : "changed",
    operator: control ? "no_diff" : "border",
    tier: control ? "no_diff" : "easy",
    expected: image,
    actual: image,
    models: {
      fc_siam_diff: {
        prediction: {
          model_id: "fc_siam_diff",
          score: control ? 0 : 0.9,
          threshold: 0.0816,
          detected: !control,
          box: control ? null : [10, 10, 20, 20],
          point: control ? null : [15, 15],
        },
        verification: {
          decision: control ? "reject" : "accept",
          description: control
            ? "No differences identified."
            : "The button border is thicker in the actual page.",
          called: !control,
        },
        judge: {
          is_true_positive: !control,
          is_true_negative: control,
        },
      },
    },
  });
  await page.route("**/demo/catalog.json", (route) =>
    route.fulfill({ json: { cases: [example(false), example(true)] } }),
  );
  await page.goto("/explorer");
  const card = page.locator(".model-result").filter({
    has: page.getByRole("heading", { name: "FC-Siam-diff", exact: true }),
  });
  await expect(card.locator(".pill")).toContainText("accept");
  await expect(card).toContainText("The button border is thicker");
  await expect(card).not.toContainText("explanation unavailable");
  await expect(card).not.toContainText("Official description verdict");
  await page.getByRole("button", { name: "Reveal ground truth" }).click();
  await expect(card).toContainText("Official description verdict: correct");
  await page.getByLabel("Difficulty filter").selectOption("no_diff");
  await expect(card.locator(".pill")).toHaveText("Kimi skipped");
  await expect(card).toContainText("No differences identified.");
});

test("overview introduces the project and links to the live workflow", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "What should a visual test flag?" }),
  ).toBeVisible();
  await page.screenshot({ path: "test-results/overview.png", fullPage: true });
  await page.getByRole("button", { name: "Open playground" }).click();
  await expect(
    page.getByRole("heading", { name: "Compare a webpage" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Run selected models" }),
  ).toBeDisabled();
});

test("wipe reveals the expected and actual pixels at the visible divider", async ({
  page,
}) => {
  const panel = (color: string) =>
    "data:image/svg+xml," +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="512"><rect width="800" height="512" fill="${color}"/></svg>`,
    );
  await page.route("**/demo/catalog.json", (route) =>
    route.fulfill({
      json: {
        cases: [
          {
            id: "wipe-fixture",
            operator: "font_size",
            tier: "easy",
            expected: panel("#ff0000"),
            actual: panel("#0000ff"),
            models: {},
          },
        ],
      },
    }),
  );
  await page.goto("/explorer");
  const frame = page.locator(".image-frame");
  const slider = page.getByLabel("Expected actual wipe position");
  await expect(frame.locator("img")).toHaveCount(2);

  async function verifyPixels(positions: number[]) {
    const png = (await frame.screenshot()).toString("base64");
    return page.evaluate(
      async ({ png, positions }) => {
        const image = new Image();
        image.src = "data:image/png;base64," + png;
        await image.decode();
        const canvas = document.createElement("canvas");
        canvas.width = image.width;
        canvas.height = image.height;
        const context = canvas.getContext("2d")!;
        context.drawImage(image, 0, 0);
        return positions.map((x) =>
          Array.from(
            context.getImageData(
              Math.floor(x * image.width),
              Math.floor(image.height / 3),
              1,
              1,
            ).data,
          ).slice(0, 3),
        );
      },
      { png, positions },
    );
  }

  await slider.fill("0");
  expect(await verifyPixels([0.25, 0.75])).toEqual([
    [0, 0, 255],
    [0, 0, 255],
  ]);
  await slider.fill("100");
  expect(await verifyPixels([0.25, 0.75])).toEqual([
    [255, 0, 0],
    [255, 0, 0],
  ]);
  await slider.fill("25");
  await page.getByRole("button", { name: "Zoom in", exact: true }).click();
  await page.getByRole("button", { name: "Zoom in", exact: true }).click();
  expect(await verifyPixels([0.2, 0.3])).toEqual([
    [255, 0, 0],
    [0, 0, 255],
  ]);
  const handle = page.getByRole("button", { name: "Drag comparison divider" });
  await handle.scrollIntoViewIfNeeded();
  const from = (await handle.boundingBox())!;
  const bounds = (await frame.boundingBox())!;
  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
  await page.mouse.down();
  await page.mouse.move(
    bounds.x + bounds.width * 0.75,
    from.y + from.height / 2,
    { steps: 5 },
  );
  await page.mouse.up();
  await expect(slider).toHaveValue(/^(74|75|76)$/);
  expect(await verifyPixels([0.7, 0.8])).toEqual([
    [255, 0, 0],
    [0, 0, 255],
  ]);
});

test("mobile benchmark contains case scrolling and keeps every comparison mode usable", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const panel = (color: string) =>
    "data:image/svg+xml," +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="800"><rect width="1280" height="800" fill="${color}"/></svg>`,
    );
  await page.route("**/demo/catalog.json", (route) =>
    route.fulfill({
      json: {
        cases: Array.from({ length: 14 }, (_, i) => ({
          id: `mobile-${i}`,
          operator: i % 2 ? "background_color" : "font_size",
          tier: "easy",
          expected: panel("red"),
          actual: panel("blue"),
          models: Object.fromEntries(
            ["dino", "fc_siam_diff", "siglip", "sam2"].map((id) => [
              id,
              {
                prediction: {
                  model_id: id,
                  score: 0.9,
                  threshold: 0.7,
                  detected: true,
                  box: [10, 10, 100, 100],
                  point: [20, 20],
                },
                verification: {
                  decision: "accept",
                  description: "A button changed.",
                  called: true,
                },
              },
            ]),
          ),
        })),
      },
    }),
  );
  await page.goto("/explorer");
  await expect(
    page.getByRole("heading", { name: "Compare model evidence" }),
  ).toBeVisible();
  await page.getByText("All benchmark scores", { exact: true }).click();
  for (const width of [320, 390, 700]) {
    await page.setViewportSize({ width, height: 900 });
    for (const mode of ["wipe", "side", "overlay", "4 models"]) {
      await page.getByRole("button", { name: mode, exact: true }).click();
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
      const bounds = await page.locator(".workspace").boundingBox();
      expect(bounds!.x).toBeGreaterThanOrEqual(0);
      expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(width);
      await expect(
        page.getByRole("button", { name: "Zoom in", exact: true }),
      ).toBeInViewport();
    }
    await page.locator(".case-list").evaluate((e) => {
      e.scrollLeft = e.scrollWidth;
    });
    await expect(page.locator(".case-list button").last()).toBeInViewport();
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
    await page.getByRole("button", { name: "wipe", exact: true }).click();
    const slider = page.getByLabel("Expected actual wipe position");
    await slider.fill("25");
    await page.getByRole("button", { name: "Zoom in", exact: true }).click();
    await expect(page.locator(".expected-layer")).toHaveCSS(
      "clip-path",
      "inset(0px 75% 0px 0px)",
    );
    const handle = page.getByRole("button", {
      name: "Drag comparison divider",
    });
    await handle.scrollIntoViewIfNeeded();
    const from = (await handle.boundingBox())!;
    const frame = (await page.locator(".image-frame").boundingBox())!;
    await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
    await page.mouse.down();
    await page.mouse.move(
      frame.x + frame.width * 0.75,
      from.y + from.height / 2,
      { steps: 5 },
    );
    await page.mouse.up();
    await expect(slider).toHaveValue(/^(74|75|76)$/);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
    await page.getByRole("button", { name: "Reset", exact: true }).click();
  }
});

test("browser uploads a real pair through the Gradio client without checkpoints or paid calls", async ({
  page,
}) => {
  test.skip(
    !process.env.DEMO_LIVE_TEST || !!process.env.DEMO_DINO_TEST,
    "Requires the local Gradio backend with the empty checkpoint manifest",
  );
  await page.goto("/playground");
  const png = await page.evaluate(() => {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 512;
    const ctx = c.getContext("2d")!;
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, 512, 512);
    return c.toDataURL("image/png").split(",")[1];
  });
  for (const name of ["Expected screenshot", "Actual screenshot"])
    await page.getByLabel(name, { exact: true }).setInputFiles({
      name: "white.png",
      mimeType: "image/png",
      buffer: Buffer.from(png, "base64"),
    });
  await page.getByRole("button", { name: "Run selected models" }).click();
  await expect(page.locator(".pixel-readout")).toContainText("0.0%", {
    timeout: 30000,
  });
  await expect(page.locator(".model-result")).toHaveCount(4);
  await expect(page.locator(".model-result").first()).toContainText(
    "Trained checkpoint has not been installed",
  );
  await expect(
    page.getByLabel("Enable paid Kimi verification"),
  ).not.toBeChecked();
});
test("landing works at mobile width with reduced motion", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "See the change. Question the pixels." }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Browser variation", exact: true })
    .click();
  await expect(
    page.getByText("The text looks slightly different."),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBeTruthy();
});

test("different-size uploads preview exact shared pixels and padding before inference", async ({
  page,
}) => {
  const live: string[] = [];
  page.on("request", (request) => {
    if (/gradio_api|openrouter\.ai/.test(request.url()))
      live.push(request.url());
  });
  await page.goto("/playground");
  const images = await page.evaluate(() => {
    return [400, 600].map((width) => {
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = 700;
      const context = canvas.getContext("2d")!;
      context.fillStyle = "red";
      context.fillRect(0, 0, width, 700);
      if (width === 600) {
        context.fillStyle = "blue";
        context.fillRect(400, 0, 200, 700);
      }
      return canvas.toDataURL("image/png").split(",")[1];
    });
  });
  for (const [i, name] of [
    "Expected screenshot",
    "Actual screenshot",
  ].entries()) {
    await page.getByLabel(name, { exact: true }).setInputFiles({
      name: `${i}.png`,
      mimeType: "image/png",
      buffer: Buffer.from(images[i], "base64"),
    });
  }
  await expect(page.locator(".pair-preparation")).toContainText("512 × 700");
  await expect(page.locator(".pair-preparation")).toContainText(
    "Content outside this crop is not evaluated",
  );
  const actual = page.getByRole("img", {
    name: "Actual webpage rendering",
    exact: true,
  });
  async function pixels() {
    return actual.evaluate(async (element) => {
      const image = element as HTMLImageElement;
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      const context = canvas.getContext("2d")!;
      context.drawImage(image, 0, 0);
      return {
        size: [canvas.width, canvas.height],
        pixels: [350, 450].map((x) =>
          Array.from(context.getImageData(x, 200, 1, 1).data).slice(0, 3),
        ),
      };
    });
  }
  expect(await pixels()).toEqual({
    size: [512, 700],
    pixels: [
      [255, 0, 0],
      [255, 255, 255],
    ],
  });
  await page.getByLabel("Compare region").selectOption("center");
  await expect(
    page.getByRole("button", { name: "Run selected models" }),
  ).toBeEnabled();
  expect(await pixels()).toEqual({
    size: [512, 700],
    pixels: [
      [0, 0, 255],
      [255, 255, 255],
    ],
  });
  expect(live).toEqual([]);
});

test("quota failures preserve completed evidence and mark pending models as not run", async ({
  page,
}) => {
  await page.route("**/src/api.ts", (route) =>
    route.fulfill({
      contentType: "application/javascript",
      body: `
      let token = "";
      export const supportsHuggingFaceAuth = () => true;
      export const hasHuggingFaceToken = () => Boolean(token);
      export const setHuggingFaceToken = value => { token = value; };
      export const handle_file = file => file;
      export async function call(endpoint, params) {
        if (endpoint === "/capabilities") return {
          runtime: "zerogpu", device: "cuda", verification_configured: false,
          capture_available: false,
          models: ["dino", "fc_siam_diff", "siglip", "sam2"].map(id => ({id, available:true})),
        };
        if (endpoint === "/prepare_pair") return {pair_id:"test-pair", changed_pixel_fraction:0.01};
        if (endpoint === "/predict_one" && params[1] === "dino") return {
          model_id:"dino", score:0.9, threshold:0.7, detected:true,
          box:[10,10,20,20], point:[15,15], prediction_id:"test-prediction",
        };
        throw Error("You have exceeded your ZeroGPU quota");
      }
    `,
    }),
  );
  await page.goto("/playground");
  const png = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 390;
    canvas.height = 844;
    return canvas.toDataURL("image/png").split(",")[1];
  });
  for (const name of ["Expected screenshot", "Actual screenshot"]) {
    await page.getByLabel(name, { exact: true }).setInputFiles({
      name: "mobile.png",
      mimeType: "image/png",
      buffer: Buffer.from(png, "base64"),
    });
  }
  await page.getByRole("button", { name: "Run selected models" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Completed results are preserved",
  );
  const cards = page.locator(".model-result");
  await expect(cards.nth(0)).toContainText("0.9000");
  await expect(cards.nth(1)).toContainText("GPU quota exhausted");
  for (const card of [cards.nth(2), cards.nth(3)]) {
    await expect(card).toContainText("Not run");
    await expect(card).not.toContainText("Awaiting analysis");
  }
  await expect(page.getByLabel("Hugging Face access token")).toBeVisible();
  await page.getByLabel("Hugging Face access token").fill("hf_sessionTest");
  await page.getByRole("button", { name: "Use my GPU quota" }).click();
  await expect(
    page.getByText("Hugging Face GPU access · token active", { exact: true }),
  ).toBeVisible();
  await expect(page.getByLabel("Hugging Face access token")).toHaveValue("");
  const waiting = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export report" }).click();
  const download = await waiting;
  const text = readFileSync((await download.path())!, "utf8");
  expect(JSON.parse(text).alignment.originals[0]).toEqual({
    width: 390,
    height: 844,
  });
  expect(text).not.toContain("hf_sessionTest");
  await page.getByRole("button", { name: "Forget token" }).click();
  await expect(
    page.getByText("Hugging Face GPU access · optional", { exact: true }),
  ).toBeVisible();
});

test("sponsored GPU access works without visitor tokens and reports shared limits", async ({
  page,
}) => {
  await page.route("**/src/api.ts", (route) =>
    route.fulfill({
      contentType: "application/javascript",
      body: `
      export const supportsHuggingFaceAuth = () => true;
      export const hasHuggingFaceToken = () => false;
      export const setHuggingFaceToken = () => {throw Error("Visitor tokens are unnecessary");};
      export const handle_file = file => file;
      let attempts = 0;
      export async function call(endpoint, params) {
        if (endpoint === "/capabilities") return {
          runtime:"sponsored-gateway", device:"cuda", verification_configured:false,
          capture_available:false, gpu_sponsored:true,
          gpu_access:{available:true, reason:null, remaining_calls:100-attempts, daily_calls:100, session_calls:8, calls_per_minute:4},
          models:["dino","fc_siam_diff","siglip","sam2"].map(id=>({id, available:true})),
        };
        if (endpoint === "/prepare_pair") return {pair_id:"test-pair", changed_pixel_fraction:0};
        if (endpoint === "/predict_one") { attempts++; return {
          model_id:params[1], score:0, threshold:0.7, detected:false,
          box:null, point:null, prediction_id:params[1],
        }; }
      }
    `,
    }),
  );
  await page.goto("/playground");
  await page.getByRole("button", { name: "Connect inference" }).click();
  await expect(
    page.getByRole("button", { name: "Shared demo GPU" }),
  ).toBeVisible();
  await expect(
    page.getByRole("region", { name: "Shared GPU access" }),
  ).toContainText("No Hugging Face account or token needed");
  await expect(
    page.getByRole("region", { name: "Shared GPU access" }),
  ).toContainText("100 shared model attempts");
  await expect(page.getByLabel("Hugging Face access token")).toHaveCount(0);
  const png = await page.evaluate(() => {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 512;
    return c.toDataURL("image/png").split(",")[1];
  });
  for (const name of ["Expected screenshot", "Actual screenshot"])
    await page.getByLabel(name, { exact: true }).setInputFiles({
      name: "control.png",
      mimeType: "image/png",
      buffer: Buffer.from(png, "base64"),
    });
  await page.getByRole("button", { name: "Run selected models" }).click();
  await expect(page.locator(".model-result .result-details")).toHaveCount(4);
  await expect(
    page.getByRole("region", { name: "Shared GPU access" }),
  ).toContainText("96 of 100");
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("browser tab capture previews local pixels and releases the stream", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator.mediaDevices, "getDisplayMedia", {
      configurable: true,
      value: async () => {
        const canvas = document.createElement("canvas");
        canvas.width = 640;
        canvas.height = 512;
        const context = canvas.getContext("2d")!;
        const stream = canvas.captureStream(20);
        const track = stream.getVideoTracks()[0];
        track.getSettings = () => ({ displaySurface: "browser" });
        const timer = setInterval(() => context.fillRect(0, 0, 640, 512), 50);
        const stop = track.stop.bind(track);
        track.stop = () => {
          clearInterval(timer);
          stop();
          document.body.dataset.captureStopped = "true";
        };
        return stream;
      },
    });
  });
  await page.goto("/playground");
  const png = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 640;
    canvas.height = 512;
    return canvas.toDataURL("image/png").split(",")[1];
  });
  await page.getByLabel("Expected screenshot", { exact: true }).setInputFiles({
    name: "reference.png",
    mimeType: "image/png",
    buffer: Buffer.from(png, "base64"),
  });
  await page.getByLabel("Actual UI source").selectOption("tab");
  await page
    .getByRole("button", { name: "Capture browser tab", exact: true })
    .click();
  await expect(
    page.getByText("Browser tab captured.", { exact: true }),
  ).toBeVisible();
  await expect(page.locator(".image-frame img")).toHaveCount(2);
  await expect(page.locator("body")).toHaveAttribute(
    "data-capture-stopped",
    "true",
  );
});
