import { useEffect, useState } from "react";
import { ArrowUpRight, ChevronRight, Eye, Play } from "lucide-react";
import { Workspace } from "./Workspace";
import { Result } from "./Result";
import { Metrics } from "./Metrics";
import { models } from "./types";
import type { Catalog, ModelId } from "./types";
import benchmark from "./benchmark.json";
import { detectorOutcome, judgeVerdict } from "./outcomes";
export function Explorer({
  catalog,
  error,
}: {
  catalog: Catalog | null;
  error: string;
}) {
  const [filter, setFilter] = useState("all"),
    [op, setOp] = useState("all"),
    [id, setId] = useState(""),
    [reveal, setReveal] = useState(false),
    [stage, setStage] = useState(3),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState(1),
    [focusModel, setFocusModel] = useState<ModelId>("dino"),
    [outcome, setOutcome] = useState("all");
  const cases = (catalog?.cases || []).filter(
    (c) =>
      (filter === "all" || c.tier === filter) &&
      (op === "all" || c.operator === op) &&
      (outcome === "all" ||
        detectorOutcome(
          c.models[focusModel]?.prediction,
          c.tier !== "no_diff",
        ) === outcome),
  );
  const current =
    cases.find((c) => c.id === id) ||
    cases.find((c) => c.operator === "font_size" && c.tier === "easy") ||
    cases.find((c) => c.tier !== "no_diff") ||
    cases[0];
  useEffect(() => {
    setReveal(false);
    setStage(3);
    setPlaying(false);
  }, [current?.id]);
  useEffect(() => {
    if (!playing) return;
    const t = setTimeout(() => {
      setStage((s) => {
        if (s >= 3) {
          setPlaying(false);
          return 3;
        }
        return s + 1;
      });
    }, 1000 / speed);
    return () => clearTimeout(t);
  }, [playing, stage, speed]);
  return (
    <div className="page">
      <div className="page-title">
        <div>
          <h1>Benchmark explorer</h1>
          <p>
            Compare full DiffSpot scores, then inspect the saved evidence on
            individual screenshot pairs.
          </p>
        </div>
      </div>
      <Metrics metrics={benchmark.models} />
      {!catalog ? (
        <div className="notice">
          {error
            ? "Recorded examples could not be loaded. Refresh to try again, or explore the full benchmark scores above."
            : "Loading recorded cases…"}
        </div>
      ) : (
        <>
          <div className="explorer-layout">
            <aside className="case-browser">
              <div className="panel-title">
                Recorded cases <span>{cases.length}</span>
              </div>
              <select
                aria-label="Difficulty filter"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                {["all", "easy", "medium", "hard", "no_diff"].map((v) => (
                  <option key={v} value={v}>
                    {v === "all" ? "All difficulties" : v.replace("_", " ")}
                  </option>
                ))}
              </select>
              <select
                aria-label="Operator filter"
                value={op}
                onChange={(e) => setOp(e.target.value)}
              >
                <option value="all">All operators</option>
                {Array.from(new Set(catalog.cases.map((c) => c.operator)))
                  .sort()
                  .map((v) => (
                    <option key={v}>{v}</option>
                  ))}
              </select>
              <select
                aria-label="Outcome model"
                value={focusModel}
                onChange={(e) => setFocusModel(e.target.value as ModelId)}
              >
                {models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} outcomes
                  </option>
                ))}
              </select>
              <select
                aria-label="Detector outcome"
                value={outcome}
                onChange={(e) => setOutcome(e.target.value)}
              >
                {[
                  "all",
                  "detected",
                  "missed",
                  "correct_control",
                  "false_positive",
                  "unavailable",
                ].map((v) => (
                  <option key={v} value={v}>
                    {v.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
              <div className="case-list">
                {cases.map((c, i) => (
                  <button
                    key={c.id}
                    className={current?.id === c.id ? "active" : ""}
                    onClick={() => setId(c.id)}
                  >
                    <span className="case-index">
                      {String(i + 1).padStart(2, "0")}
                    </span>
                    <span>
                      {c.operator.replaceAll("_", " ")}
                      <small>{c.tier.replace("_", " ")}</small>
                    </span>
                    <ChevronRight size={14} />
                  </button>
                ))}
              </div>
              <p className="small-note">
                Saved examples across edit types and difficulties, including
                identical controls. These examples are separate from the full
                benchmark scores above.
              </p>
              <button
                className="reset-filters"
                onClick={() => {
                  setFilter("all");
                  setOp("all");
                  setOutcome("all");
                }}
              >
                Clear filters
              </button>
            </aside>
            <div className="inspection">
              {current ? (
                <>
                  <div className="case-heading">
                    <div>
                      <span className="eyebrow">
                        {current.tier} / {current.operator.replaceAll("_", " ")}
                      </span>
                      <h2>Compare model evidence</h2>
                    </div>
                    <button
                      onClick={() => setReveal(!reveal)}
                      aria-pressed={reveal}
                    >
                      <Eye size={16} />
                      {reveal ? "Hide" : "Reveal"} ground truth
                    </button>
                  </div>
                  <Workspace
                    key={current.id}
                    expected={current.expected}
                    actual={current.actual}
                    identical={current.tier === "no_diff"}
                    predictions={
                      stage >= 1
                        ? Object.values(current.models).flatMap((m) =>
                            m.prediction ? [m.prediction] : [],
                          )
                        : []
                    }
                    target={reveal ? current.target_box : undefined}
                  />
                  <div className="replay-controls">
                    <button
                      onClick={() => {
                        setStage(0);
                        setPlaying(true);
                      }}
                    >
                      <Play size={15} />
                      Replay evidence
                    </button>
                    <input
                      type="range"
                      min="0"
                      max="3"
                      value={stage}
                      aria-label="Replay stage"
                      onChange={(e) => {
                        setPlaying(false);
                        setStage(+e.target.value);
                      }}
                    />
                    <span>
                      {
                        [
                          "Input pair",
                          "Detector regions",
                          "Verification",
                          "Complete",
                        ][stage]
                      }
                    </span>
                    <select
                      aria-label="Playback speed"
                      value={speed}
                      onChange={(e) => setSpeed(+e.target.value)}
                    >
                      {[0.5, 1, 2].map((v) => (
                        <option key={v} value={v}>
                          {v}×
                        </option>
                      ))}
                    </select>
                  </div>
                  {reveal && (
                    <div className="truth">
                      <strong>Ground truth · {current.operator}</strong>
                      <p>{current.description || "No visible difference."}</p>
                      <small>
                        Magenta outline = annotated target element. Live
                        inference never receives this information. Each pipeline
                        returns at most one proposed region.
                      </small>
                    </div>
                  )}
                  <div className="results-list two-results">
                    {models.map((m) => {
                      const r = current.models[m.id];
                      return (
                        <Result
                          key={m.id}
                          id={m.id}
                          result={stage >= 1 ? r?.prediction : undefined}
                          verification={
                            stage >= 2 ? r?.verification : undefined
                          }
                          explanationNote={
                            stage < 2
                              ? "Explanation appears at the next replay stage."
                              : r?.prediction?.box
                                ? "Recorded Kimi explanation unavailable for this case."
                                : "No region proposed. The benchmark skipped Kimi."
                          }
                          status={
                            stage === 0
                              ? "Recorded input loaded"
                              : r?.prediction
                                ? ""
                                : "Recorded detector output unavailable"
                          }
                          footer={
                            <>
                              {reveal && stage >= 3 && r?.judge && (
                                <span className="judge-note">
                                  Official description verdict:{" "}
                                  {judgeVerdict(
                                    r.judge,
                                    current.tier !== "no_diff",
                                  )}
                                </span>
                              )}
                              {reveal &&
                                stage >= 3 &&
                                r?.prediction &&
                                !r.judge && (
                                  <span className="judge-note">
                                    Recorded judge verdict unavailable.
                                  </span>
                                )}
                              {m.id === "fc_siam_diff" &&
                                stage >= 2 &&
                                r?.prediction &&
                                !r.verification && (
                                  <a
                                    className="case-source"
                                    href="https://github.com/realdevvora/csc490-project/tree/main/docs/results/diffspot/fc_siam_diff"
                                    target="_blank"
                                    rel="noreferrer"
                                  >
                                    FC-Siam full benchmark results{" "}
                                    <ArrowUpRight size={12} />
                                  </a>
                                )}
                            </>
                          }
                        />
                      );
                    })}
                  </div>
                </>
              ) : (
                <div className="empty-workspace">
                  <h2>No cases match these filters.</h2>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
