import { expect, test } from "vitest";
import { captureViewport, planPair } from "./imagePair";

test("crop anchors select the shared area without translating equal-size pairs", () => {
  const a = { width: 1200, height: 900 };
  const b = { width: 800, height: 600 };
  expect(planPair(a, b, "top-left").crops).toEqual([
    { x: 0, y: 0, width: 800, height: 600 },
    { x: 0, y: 0, width: 800, height: 600 },
  ]);
  expect(planPair(a, b, "center").crops).toEqual([
    { x: 200, y: 150, width: 800, height: 600 },
    { x: 0, y: 0, width: 800, height: 600 },
  ]);
  const identity = planPair(b, b, "center");
  expect(identity.crops[0]).toEqual(identity.crops[1]);
  expect(identity.scale).toBe(1);
  expect(identity.output).toEqual(b);
});

test("small and very long screenshots fit all model limits without upscaling", () => {
  for (const [width, height] of [
    [1, 1],
    [390, 844],
    [1600, 20000],
    [40000, 10],
    [10000, 8000],
  ]) {
    const result = planPair({ width, height }, { width, height }, "top-left");
    expect(
      Math.min(result.output.width, result.output.height),
    ).toBeGreaterThanOrEqual(512);
    expect(result.output.width * result.output.height).toBeLessThanOrEqual(
      2_000_000,
    );
    expect(result.scale).toBeLessThanOrEqual(1);
    expect(result.content.width).toBeLessThanOrEqual(width);
    expect(result.content.height).toBeLessThanOrEqual(height);
  }
  expect(
    planPair(
      { width: 390, height: 844 },
      { width: 390, height: 844 },
      "top-left",
    ).output,
  ).toEqual({ width: 512, height: 844 });
  expect(() =>
    planPair({ width: 0, height: 800 }, { width: 800, height: 800 }, "center"),
  ).toThrow("valid dimensions");
});

test("capture preserves a mobile page width and bounds long-page viewports", () => {
  expect(captureViewport({ width: 390, height: 844 })).toEqual({
    width: 390,
    height: 844,
  });
  expect(captureViewport({ width: 1280, height: 20000 })).toEqual({
    width: 1280,
    height: 1562,
  });
  const largest = captureViewport({ width: 20000, height: 20000 });
  expect(largest.width).toBe(4096);
  expect(largest.width * largest.height).toBeLessThanOrEqual(2_000_000);
});
