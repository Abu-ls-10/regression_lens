import { expect, test } from "vitest";
import { detectorOutcome, judgeVerdict } from "./outcomes";
import type { Prediction } from "./types";

const prediction = (detected: boolean): Prediction => ({
  model_id: "dino",
  detected,
  score: detected ? 0.9 : 0.1,
  threshold: 0.7154,
  box: null,
  point: null,
});
test("missing evidence is distinct from a missed change or a correct control", () => {
  expect(detectorOutcome(undefined, true)).toBe("unavailable");
  expect(detectorOutcome(prediction(false), true)).toBe("missed");
  expect(detectorOutcome(prediction(false), false)).toBe("correct_control");
  expect(detectorOutcome(prediction(true), false)).toBe("false_positive");
});
test("a true negative control receives the correct official verdict", () => {
  expect(
    judgeVerdict({ is_true_positive: false, is_true_negative: true }, false),
  ).toBe("correct");
  expect(
    judgeVerdict({ is_true_positive: false, is_true_negative: false }, true),
  ).toBe("not credited");
  expect(judgeVerdict(undefined, false)).toBe("unavailable");
});
