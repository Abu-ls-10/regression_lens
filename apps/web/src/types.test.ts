import { expect, test } from "vitest";
import { models } from "./types";
test("all four selected research tracks have stable unique IDs and colours", () => {
  expect(models.map((m) => m.id)).toEqual([
    "dino",
    "fc_siam_diff",
    "siglip",
    "sam2",
  ]);
  expect(new Set(models.map((m) => m.color)).size).toBe(4);
});
