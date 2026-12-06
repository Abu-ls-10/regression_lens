import { expect, test } from "@playwright/test";
import { readFileSync, mkdirSync, writeFileSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";

test.afterEach(async ({ page }) => {
  // Playwright's failure snapshots must not retain even the private access code.
  const access = page.getByLabel("Demo access code");
  if (await access.count()) await access.fill("");
});

test("private Kimi GUI verification respects cache and two-attempt cap", async ({
  page,
}) => {
  test.skip(
    process.env.DEMO_KIMI_BROWSER_TEST !== "1",
    "Explicit paid-test opt-in required",
  );
  test.setTimeout(240000);
  const root = resolve(process.cwd(), "../..");
  const out = resolve(
    root,
    process.env.DEMO_KIMI_OUTPUT_DIR || "outputs/demo/browser-kimi-acceptance",
  );
  mkdirSync(out, { recursive: true });
  // A second execution must not silently consume another paid allowance.
  const { openSync, closeSync } = await import("node:fs");
  closeSync(openSync(resolve(out, "started.lock"), "wx"));
  const codePath = resolve(
    root,
    process.env.DEMO_KIMI_CODE_FILE || "outputs/demo/kimi-test-access-code.txt",
  );
  const code = existsSync(codePath)
    ? readFileSync(codePath, "utf8").trim()
    : "";
  const fixturesFile = resolve(root, "outputs/demo/parity/dino/fixtures.jsonl");
  const fixtures = readFileSync(fixturesFile, "utf8")
    .trim()
    .split("\n")
    .map((v) => JSON.parse(v));
  const evidence: any[] = [];
  const persist = () =>
    writeFileSync(
      resolve(out, "acceptance.json"),
      JSON.stringify(evidence, null, 2),
    );
  async function report(name: string) {
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("button", { name: "Export report" }).click(),
    ]);
    const path = resolve(out, name + ".json");
    await download.saveAs(path);
    return JSON.parse(readFileSync(path, "utf8"));
  }
  await page.goto("/playground");
  await page.locator("button.connection").click();
  await expect(page.locator("button.connection")).toContainText("cuda", {
    timeout: 30000,
  });
  // One model isolates shared VLM integration from the already-tested four-model loop.
  const checks = page.locator(".model-checks input");
  for (let i = 1; i < 4; i++) await checks.nth(i).uncheck();
  const paid = page.getByLabel("Enable paid Kimi verification");
  await expect(paid).not.toBeChecked();
  await paid.check();
  const access = page.getByLabel("Demo access code");
  const verify = page.getByRole("button", { name: "Verify with Kimi" });
  for (const [index, row] of fixtures.slice(0, 3).entries()) {
    await page
      .getByLabel("Expected screenshot", { exact: true })
      .setInputFiles(resolve(dirname(fixturesFile), row.expected));
    await page
      .getByLabel("Actual screenshot", { exact: true })
      .setInputFiles(resolve(dirname(fixturesFile), row.actual));
    await page.getByRole("button", { name: "Run selected models" }).click();
    await expect(page.locator(".result-details")).toHaveCount(1, {
      timeout: 90000,
    });
    await expect(verify).toBeEnabled();
    const before = await report(`pair-${index + 1}-detector`);
    expect(before.results.dino.box).toBeTruthy();
    if (index === 0 && (await access.count())) {
      await access.fill("deliberately-invalid-test-code");
      await verify.click();
      await expect(page.getByRole("alert")).toContainText(
        "access code is invalid",
        { timeout: 30000 },
      );
      expect((await report("invalid-code-preserves-detector")).results).toEqual(
        before.results,
      );
    }
    if (await access.count()) await access.fill(code);
    await verify.click();
    await expect(verify).toBeEnabled({ timeout: 90000 });
    if (index === 2) {
      await expect(page.getByRole("alert")).toContainText(
        "test call limit has been reached",
      );
      const blocked = await report("limit-preserves-detector");
      expect(blocked.results).toEqual(before.results);
      expect(blocked.verification).toEqual({});
      evidence.push({ id: row.id, blocked_at_limit: true });
    } else {
      // Fail immediately on provider errors; no automatic paid retry.
      if (await page.getByRole("alert").count()) {
        evidence.push({
          id: row.id,
          error: await page.getByRole("alert").innerText(),
          paid_result_received: false,
        });
        persist();
      }
      await expect(page.getByRole("alert")).toHaveCount(0);
      const after = await report(`pair-${index + 1}-verified`);
      expect(after.results).toEqual(before.results);
      const result = after.verification.dino;
      expect(result.called).toBe(true);
      expect(result.cached).toBe(false);
      expect(["accept", "reject", "unsure"]).toContain(result.decision);
      expect(result.description.length).toBeGreaterThan(0);
      evidence.push({ id: row.id, verification: result });
      persist();
      if (index === 0) {
        await verify.click();
        await expect(page.locator(".description .pill")).toContainText(
          "CACHED",
          { timeout: 30000 },
        );
        const cached = await report("cached-repeat");
        expect(cached.verification.dino).toEqual({ ...result, cached: true });
        evidence.push({ id: row.id, cached_repeat: true });
      }
    }
    await page.screenshot({
      path: resolve(out, `pair-${index + 1}.png`),
      fullPage: true,
    });
    persist();
  }
});
