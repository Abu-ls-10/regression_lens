import { useState } from "react";
import { models, percent } from "./types";
import type { Metric } from "./types";

const measures = [
  {
    key: "detection_recall",
    label: "Detection",
    detail: "Share of changed pairs flagged by the base detector.",
  },
  {
    key: "pointing_all_changed",
    label: "Pointing",
    detail:
      "Share of changed pairs whose predicted point lands inside the edited element.",
  },
  {
    key: "mean_iou_all_changed",
    label: "Box overlap",
    detail:
      "Average intersection over union of the predicted box and edited element, including missed boxes.",
  },
  {
    key: "description_recall",
    label: "Description",
    detail:
      "Share of changed pairs whose Kimi description received credit from the benchmark judge.",
  },
] as const;

export function Metrics({ metrics }: { metrics: Metric[] }) {
  const [metric, setMetric] =
    useState<(typeof measures)[number]["key"]>("description_recall");
  const active = measures.find((measure) => measure.key === metric)!;
  return (
    <section className="benchmark-summary" aria-label="Full DiffSpot benchmark">
      <div className="benchmark-intro">
        <span className="eyebrow">Full DiffSpot benchmark</span>
        <h2>
          4,400 pairs.
          <br />
          Four ways to compare.
        </h2>
        <p>
          3,900 changes and 500 identical controls. Each model used a threshold
          selected on Design2Code.
        </p>
      </div>
      <div className="metric-panel">
        <div className="metric-switch" aria-label="Benchmark measure">
          {measures.map((measure) => (
            <button
              key={measure.key}
              aria-pressed={metric === measure.key}
              onClick={() => setMetric(measure.key)}
            >
              {measure.label}
            </button>
          ))}
        </div>
        <p className="measure-detail">{active.detail}</p>
        <div className="metric-bars" aria-live="polite">
          {metrics.map((model) => (
            <div className="metric-bar" key={model.directory}>
              <span>{model.model}</span>
              <span className="bar-track" aria-hidden="true">
                <i
                  style={{
                    width: `${model[metric] * 100}%`,
                    background: models.find(
                      (entry) => entry.id === model.directory,
                    )?.color,
                  }}
                />
              </span>
              <strong>{percent(model[metric])}</strong>
            </div>
          ))}
        </div>
      </div>
      <details className="metric-details">
        <summary>All benchmark scores</summary>
        <div
          className="metric-table"
          tabIndex={0}
          aria-label="Scrollable benchmark scores"
        >
          <table>
            <thead>
              <tr>
                <th scope="col">Model</th>
                {measures.map((m) => (
                  <th scope="col" key={m.key}>
                    {m.label}
                  </th>
                ))}
                <th scope="col">Official accuracy</th>
              </tr>
            </thead>
            <tbody>
              {metrics.map((model) => (
                <tr key={model.directory}>
                  <th scope="row">{model.model}</th>
                  {measures.map((m) => (
                    <td key={m.key}>{percent(model[m.key])}</td>
                  ))}
                  <td>{percent(model.description_accuracy)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="small-note">
          All four runs correctly identified the identical controls. Browser
          variation was evaluated separately on Design2Code.
        </p>
      </details>
    </section>
  );
}
