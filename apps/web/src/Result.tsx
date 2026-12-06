import type { ReactNode } from "react";
import { models } from "./types";
import type { ModelId, Prediction, Verification } from "./types";
export function Result({
  id,
  result,
  verification,
  status,
  action,
  explanationNote,
  footer,
}: {
  id: ModelId;
  result?: Prediction;
  verification?: Verification;
  status: string;
  action?: ReactNode;
  explanationNote?: ReactNode;
  footer?: ReactNode;
}) {
  const m = models.find((v) => v.id === id)!;
  return (
    <article
      className="model-result"
      style={{ "--model-color": m.color } as React.CSSProperties}
    >
      <div className="result-top">
        <span className="model-dot" />
        <h3>{m.name}</h3>
        <span className="result-state">
          {result
            ? result.detected
              ? "Predicted change"
              : "Below threshold"
            : status}
        </span>
      </div>
      {result ? (
        <>
          <div className="result-details">
            <span>
              Score <strong>{result.score.toFixed(4)}</strong>
            </span>
            <span>Threshold {result.threshold.toFixed(4)}</span>
            <span>{result.box ? "Region proposed" : "No region returned"}</span>
            {result.elapsed_seconds !== undefined && (
              <span>
                {result.elapsed_seconds.toFixed(2)} s server time (includes cold
                load)
              </span>
            )}
            {result.op_pred && (
              <span>Type: {result.op_pred.replaceAll("_", " ")}</span>
            )}
          </div>
          {verification ? (
            <div className="description">
              <span className="pill">
                {verification.called === false
                  ? "Kimi skipped"
                  : `Kimi · ${verification.decision}${verification.cached ? " · cached" : ""}`}
              </span>
              <p>{verification.description}</p>
            </div>
          ) : (
            <p className="small-note">
              {explanationNote ??
                (result.box
                  ? "Region available for verification."
                  : "No region proposed. Kimi needs a box to inspect.")}
            </p>
          )}
          {action}
          {footer && <div className="result-footer">{footer}</div>}
        </>
      ) : (
        <p className="small-note">{status}</p>
      )}
    </article>
  );
}
