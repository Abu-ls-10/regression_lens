import { afterEach, expect, test, vi } from "vitest";
import { loadCatalog } from "./catalog";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

test("hosted screenshot paths stay alongside the pinned catalog", async () => {
  vi.stubGlobal("location", { origin: "https://demo.example" });
  vi.stubEnv("VITE_REPLAY_URL", "https://files.example/revision/demo/catalog.json");
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({
      cases: [{
        id: "case",
        expected: "/demo/images/reference.png",
        actual: "/demo/images/candidate.png",
      }],
    }),
  }));
  const catalog = await loadCatalog();
  expect(catalog.cases[0].expected).toBe(
    "https://files.example/revision/demo/images/reference.png",
  );
  expect(catalog.cases[0].actual).toBe(
    "https://files.example/revision/demo/images/candidate.png",
  );
});

test("a missing catalog produces the recorded-examples error", async () => {
  vi.stubGlobal("location", { origin: "https://demo.example" });
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false }));
  await expect(loadCatalog()).rejects.toThrow("Recorded examples could not be loaded");
});
