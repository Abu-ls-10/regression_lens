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
  await expect(
    page
      .getByRole("heading", { name: "One pair, multiple interpretations." })
      .or(page.getByText(/Recorded case bundle is not installed/)),
  ).toBeVisible();
  const installed = await page
    .getByRole("heading", { name: "One pair, multiple interpretations." })
    .isVisible();
  if (!installed) {
    await expect(
      page.getByText(/Recorded case bundle is not installed/),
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
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBeTruthy();
});
