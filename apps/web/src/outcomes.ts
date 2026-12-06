import type { Prediction } from "./types";

export function detectorOutcome(
  prediction: Prediction | undefined,
  isChange: boolean,
) {
  if (!prediction) return "unavailable";
  if (isChange) return prediction.detected ? "detected" : "missed";
  return prediction.detected ? "false_positive" : "correct_control";
}

export function judgeVerdict(
  judge: { is_true_positive?: boolean; is_true_negative?: boolean } | undefined,
  isChange: boolean,
) {
  if (!judge) return "unavailable";
  return (isChange ? judge.is_true_positive : judge.is_true_negative) === true
    ? "correct"
    : "not credited";
}
