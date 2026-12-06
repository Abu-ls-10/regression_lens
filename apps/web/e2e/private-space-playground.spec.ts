import { expect, test } from "@playwright/test";
import { readFileSync, mkdirSync, writeFileSync } from "node:fs";
import { resolve, dirname } from "node:path";

test("private Space playground processes two real pairs with all four models", async ({
  page,
}, info) => {
  test.skip(
    process.env.DEMO_PRIVATE_SPACE_BROWSER_TEST !== "1",
    "Requires owner-only private Space bridge and hosted reference outputs",
  );
  test.setTimeout(240000);
  const root = resolve(process.cwd(), "../..");
  const fixtureFile = resolve(root, "outputs/demo/parity/dino/fixtures.jsonl");
  const fixtures = readFileSync(fixtureFile, "utf8")
    .trim()
    .split("\n")
    .map((line) => JSON.parse(line));
  const baseline = JSON.parse(
    readFileSync(
      resolve(root, "outputs/demo/deployment/four-model-space-acceptance.json"),
      "utf8",
    ),
  );
  const registry = JSON.parse(
    readFileSync(resolve(root, "configs/demo.models.json"), "utf8"),
  ).models;
  const ids = Object.keys(registry);
  await page.goto("/playground");
  await page.locator("button.connection").click();
  await expect(page.locator("button.connection")).toContainText("cuda", {
    timeout: 30000,
  });
  // A rejected upload must leave the interface usable for the valid pairs below.
  for (const [label, width] of [
    ["Expected screenshot", 512],
    ["Actual screenshot", 576],
  ] as const) {
    const png = await page.evaluate((width) => {
      const c = document.createElement("canvas");
      c.width = width;
      c.height = 512;
      return c.toDataURL("image/png").split(",")[1];
    }, width);
    await page.getByLabel(label, { exact: true }).setInputFiles({
      name: "width-check.png",
      mimeType: "image/png",
      buffer: Buffer.from(png, "base64"),
    });
  }
  await page.getByRole("button", { name: "Run selected models" }).click();
  await expect(page.getByRole("alert")).toContainText("matching image widths", {
    timeout: 30000,
  });
  await expect(
    page.getByRole("button", { name: "Run selected models" }),
  ).toBeEnabled();
  const reports = [];
  const evidence = resolve(
    root,
    "outputs/demo/browser-private-space-acceptance",
  );
  mkdirSync(evidence, { recursive: true });
  for (const [index, row] of fixtures.slice(0, 2).entries()) {
    await page
      .getByLabel("Expected screenshot", { exact: true })
      .setInputFiles(resolve(dirname(fixtureFile), row.expected));
    await page
      .getByLabel("Actual screenshot", { exact: true })
      .setInputFiles(resolve(dirname(fixtureFile), row.actual));
    await expect(
      page.getByLabel("Enable paid Kimi verification"),
    ).not.toBeChecked();
    await expect(page.locator(".result-details")).toHaveCount(0);
    const progress = await page.evaluateHandle(() => {
      const counts: number[] = [];
      const observer = new MutationObserver(() => {
        const n = document.querySelectorAll(".result-details").length;
        if (counts.at(-1) !== n) counts.push(n);
      });
      observer.observe(document.querySelector(".results-list")!, {
        childList: true,
        subtree: true,
      });
      return { counts, stop: () => observer.disconnect() };
    });
    const started = Date.now();
    await page.getByRole("button", { name: "Run selected models" }).click();
    await expect(page.locator(".result-details")).toHaveCount(4, {
      timeout: 90000,
    });
    await expect(
      page.getByRole("button", { name: "Run selected models" }),
    ).toBeEnabled();
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "Export report" }).click(),
    ]);
    const path = resolve(evidence, `pair-${index + 1}.json`);
    await download.saveAs(path);
    const report = JSON.parse(readFileSync(path, "utf8"));
    expect(Object.keys(report.results).sort()).toEqual(ids.slice().sort());
    expect(report.verification).toEqual({});
    const counts = await progress.evaluate((v) => {
      v.stop();
      return v.counts;
    });
    expect(counts.some((n) => n > 0 && n < 4)).toBeTruthy();
    expect(counts.at(-1)).toBe(4);
    for (const id of ids) {
      const actual = report.results[id];
      const expected = baseline.runs.find(
        (r: { model: string; id: string }) => r.model === id && r.id === row.id,
      ).prediction;
      expect(actual.source).toBe("live");
      expect(actual.provenance.device).toBe("cuda");
      expect(actual.provenance.checkpoint_sha256).toBe(
        registry[id].checkpoint_sha256,
      );
      expect(Math.abs(actual.score - expected.score)).toBeLessThanOrEqual(1e-5);
      expect(actual.box).toEqual(expected.box);
      expect(actual.point).toEqual(expected.point);
      expect(actual.op_pred ?? null).toEqual(expected.op_pred ?? null);
      expect(actual.detected).toBe(expected.detected);
    }
    const boxes = Object.values(report.results).filter(
      (r: any) => r.box,
    ).length;
    await expect(page.locator(".prediction-layer rect")).toHaveCount(boxes);
    await page.getByRole("button", { name: "4 models", exact: true }).click();
    await expect(page.locator(".four-grid .image-frame")).toHaveCount(4);
    await page.getByRole("button", { name: "wipe", exact: true }).click();
    const [pngDownload] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "Save PNG", exact: true }).click(),
    ]);
    const pngPath = resolve(evidence, `pair-${index + 1}-proposals.png`);
    await pngDownload.saveAs(pngPath);
    const png = readFileSync(pngPath);
    expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([1280, 800]);
    await page.screenshot({
      path: resolve(evidence, `pair-${index + 1}.png`),
      fullPage: true,
    });
    reports.push({
      id: row.id,
      browser_seconds: (Date.now() - started) / 1000,
      progress_counts: counts,
      results: report.results,
    });
  }
  writeFileSync(
    resolve(evidence, "acceptance.json"),
    JSON.stringify(
      { status: "passed", mode: "private-owner-bridge", reports },
      null,
      2,
    ),
  );
  await info.attach("Private Space browser acceptance", {
    body: JSON.stringify(reports, null, 2),
    contentType: "application/json",
  });
});
