import { expect, test } from "@playwright/test";
import { readFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";

test("owner captures a website, runs DINO and preserves results after blocked capture", async ({
  page,
}) => {
  test.skip(
    process.env.DEMO_CAPTURE_BROWSER_TEST !== "1",
    "Requires capture-enabled owner bridge and public HTTPS access",
  );
  test.setTimeout(120000);
  const root = resolve(process.cwd(), "../..");
  const out = resolve(root, "outputs/demo/browser-capture-acceptance");
  mkdirSync(out, { recursive: true });
  await page.goto("/playground");
  await page.locator("button.connection").click();
  await expect(page.locator("button.connection")).toContainText(
    "private-space",
    { timeout: 30000 },
  );
  await page
    .getByLabel("Expected screenshot", { exact: true })
    .setInputFiles(resolve(root, "outputs/demo/capture-check/example.png"));
  await page.getByLabel("Actual UI source").selectOption("website");
  await page.getByLabel("Actual website URL").fill("https://example.com");
  await page
    .getByRole("button", { name: "Capture website", exact: true })
    .click();
  await expect(
    page.getByText(
      "Website captured. Review the pair, then run the selected models.",
    ),
  ).toBeVisible({ timeout: 45000 });
  for (const name of ["FC-Siam-diff", "SigLIP", "SAM2 B"])
    await page.getByLabel(name, { exact: true }).uncheck();
  await page.getByRole("button", { name: "Run selected models" }).click();
  await expect(page.locator(".result-details")).toHaveCount(1, {
    timeout: 45000,
  });
  await expect(
    page.getByRole("button", { name: "Run selected models" }),
  ).toBeEnabled();
  async function report(name: string) {
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "Export report" }).click(),
    ]);
    const path = resolve(out, name + ".json");
    await download.saveAs(path);
    return JSON.parse(readFileSync(path, "utf8"));
  }
  const before = await report("website-inference");
  expect(before.capture.viewport).toEqual({ width: 1280, height: 800 });
  expect(before.capture.requested_url).toBe("https://example.com");
  expect(before.results.dino.source).toBe("live");
  expect(before.verification).toEqual({});
  await page.screenshot({
    path: resolve(out, "website-inference.png"),
    fullPage: true,
  });
  await page.getByLabel("Actual website URL").fill("https://127.0.0.1");
  await page
    .getByRole("button", { name: "Capture website", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("private or reserved", {
    timeout: 15000,
  });
  const after = await report("blocked-capture-preserves-results");
  expect(after.results).toEqual(before.results);
  expect(after.capture).toEqual(before.capture);
});
