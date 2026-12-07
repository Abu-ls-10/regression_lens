export const models = [
  {
    id: "dino",
    name: "DINOv2 B",
    short: "DINO",
    color: "#cfef7c",
    owner: "Abuzar Ansari",
    kind: "Frozen features · learned spatial head",
  },
  {
    id: "fc_siam_diff",
    name: "FC-Siam-diff",
    short: "FC-Siam",
    color: "#79d6da",
    owner: "Dev Vora",
    kind: "Dense Siamese change classification",
  },
  {
    id: "siglip",
    name: "SigLIP",
    short: "SigLIP",
    color: "#f3a583",
    owner: "Abdullah Safi",
    kind: "Fine-tuned vision encoder · calibrated heads",
  },
  {
    id: "sam2",
    name: "SAM2 B",
    short: "SAM2",
    color: "#b6a1e8",
    owner: "Zehao Fan",
    kind: "Hiera encoder · tile classification",
  },
] as const;
export type ModelId = (typeof models)[number]["id"];
export type Prediction = {
  model_id: ModelId;
  score: number;
  threshold: number;
  detected: boolean;
  box: number[] | null;
  point: number[] | null;
  op_pred?: string | null;
  prediction_id?: string;
  source?: string;
  elapsed_seconds?: number;
};
export type Verification = {
  decision: string;
  description: string;
  cached?: boolean;
  called?: boolean;
};
export type Case = {
  id: string;
  operator: string;
  tier: string;
  expected: string;
  actual: string;
  target_box?: number[];
  description?: string;
  models: Partial<
    Record<
      ModelId,
      {
        prediction?: Prediction;
        verification?: Verification;
        judge?: {
          is_true_positive?: boolean;
          is_true_negative?: boolean;
          judge_label?: unknown;
        };
      }
    >
  >;
};
export type Metric = {
  model: string;
  directory: string;
  detection_recall: number;
  pointing_all_changed: number;
  description_accuracy: number;
  description_recall: number;
  mean_iou_all_changed: number;
};

export type Cap = {
  models: { id: ModelId; available: boolean; reason: string | null }[];
  runtime: string;
  public_demo?: boolean;
  device: string;
  verification_configured: boolean;
  verification_requires_code?: boolean;
  capture_available: boolean;
  gpu_sponsored?: boolean;
  gpu_access?: {
    available: boolean;
    reason: string | null;
    remaining_calls: number;
    daily_calls: number;
    session_calls: number;
    calls_per_minute: number;
  };
};
export type Catalog = {
  cases: Case[];
  metrics: Metric[];
  coverage: Record<string, number>;
  source: string;
};

export const percent = (n: number) => `${(n * 100).toFixed(1)}%`;
