import { StrictMode, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  ArrowUpRight,
  ScanLine,
  ChevronRight,
  Upload,
  Play,
  ArrowRight,
  Layers,
  ExternalLink,
  Download,
  Info,
  Activity,
  Eye,
} from "lucide-react";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
} from "recharts";
import { Button } from "./Button";
import { Workspace } from "./Workspace";
import { call, handle_file } from "./api";
import { models } from "./types";
import type { Case, Metric, ModelId, Prediction, Verification } from "./types";
import "./style.css";
import benchmark from "./benchmark.json";
import { detectorOutcome, judgeVerdict } from "./outcomes";

type Cap = {
  models: { id: ModelId; available: boolean; reason: string | null }[];
  runtime: string;
  device: string;
  verification_configured: boolean;
};
type Catalog = {
  cases: Case[];
  metrics: Metric[];
  coverage: Record<string, number>;
  source: string;
};
const number = (n: number) => `${(n * 100).toFixed(1)}%`;
function App() {
  const [page, setPage] = useState(location.pathname.split("/")[1] || "home"),
    [catalog, setCatalog] = useState<Catalog | null>(null),
    [dataError, setDataError] = useState("");
  const reduce = useReducedMotion();
  useEffect(() => {
    fetch("/demo/catalog.json")
      .then((r) => {
        if (!r.ok) throw Error("Recorded case bundle is not installed");
        return r.json();
      })
      .then(setCatalog)
      .catch((e) => setDataError(String(e.message)));
    const onpop = () => setPage(location.pathname.split("/")[1] || "home");
    addEventListener("popstate", onpop);
    return () => removeEventListener("popstate", onpop);
  }, []);
  const navigate = (to: string) => {
    history.pushState({}, "", to === "home" ? "/" : `/${to}`);
    setPage(to);
    scrollTo(0, 0);
  };
  return (
    <>
      <header className="site-header">
        <a
          className="brand"
          href="/"
          onClick={(e) => {
            e.preventDefault();
            navigate("home");
          }}
        >
          <span className="brand-icon">
            <ScanLine size={20} />
          </span>
          regression<span className="brand-light">lens</span>
          <span className="beta">RESEARCH</span>
        </a>
        <nav aria-label="Main navigation">
          {[
            ["home", "Overview"],
            ["playground", "Playground"],
            ["explorer", "Benchmark"],
            ["research", "Research"],
          ].map(([id, name]) => (
            <a
              key={id}
              href={id === "home" ? "/" : `/${id}`}
              className={page === id ? "active" : ""}
              onClick={(e) => {
                e.preventDefault();
                navigate(id);
              }}
            >
              {name}
            </a>
          ))}
        </nav>
        <span className="header-note">
          <span className="dot" />
          CSC490 · GROUP 04
        </span>
      </header>
      <AnimatePresence mode="wait">
        <motion.main
          key={page}
          initial={{ opacity: 0, y: reduce ? 0 : 10 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0 }}
          transition={{ duration: reduce ? 0 : 0.25 }}
        >
          {page === "home" ? (
            <Home catalog={catalog} navigate={navigate} />
          ) : page === "playground" ? (
            <Playground />
          ) : page === "explorer" ? (
            <Explorer catalog={catalog} error={dataError} />
          ) : (
            <Research catalog={catalog} />
          )}
        </motion.main>
      </AnimatePresence>
      <footer className="site-footer">
        <span>Regression Lens / University of Toronto · CSC490</span>
        <span>Detection ≠ localization ≠ explanation</span>
        <a
          href="https://github.com/realdevvora/csc490-project"
          target="_blank"
          rel="noreferrer"
        >
          Project repository <ArrowUpRight size={13} />
        </a>
      </footer>
    </>
  );
}

function Home({
  catalog,
  navigate,
}: {
  catalog: Catalog | null;
  navigate: (s: string) => void;
}) {
  const sample = catalog?.cases[0];
  return (
    <>
      <section className="hero">
        <div className="eyebrow">
          <span className="dot" /> AN INTERACTIVE VISION RESEARCH PROJECT{" "}
          <span className="rule" />
        </div>
        <div className="hero-heading">
          <h1>
            See the change.
            <br />
            <span>Question the pixels.</span>
          </h1>
          <p>
            Two screenshots can differ in thousands of pixels without anything
            being wrong. We investigate what it takes to find, localize and
            explain a meaningful visual change.
          </p>
        </div>
        <div className="hero-actions">
          <Button onClick={() => navigate("playground")}>
            Open the playground <ArrowUpRight size={17} />
          </Button>
          <Button variant="secondary" onClick={() => navigate("explorer")}>
            Explore the benchmark <ArrowRight size={16} />
          </Button>
          <span>Four approaches. The same pair of images.</span>
        </div>
        <div className="hero-exhibit">
          <div className="exhibit-top">
            <span>
              <ScanLine size={15} /> THE INSPECTION TABLE
            </span>
            <span className="pill">
              {sample ? "RECORDED EVIDENCE" : "RESEARCH OVERVIEW"}
            </span>
          </div>
          {sample ? (
            <Workspace
              expected={sample.expected}
              actual={sample.actual}
              predictions={Object.values(sample.models).flatMap((m) =>
                m.prediction ? [m.prediction] : [],
              )}
            />
          ) : (
            <div className="empty-exhibit">
              <div className="diagram-pair">
                <div>
                  Expected
                  <span className="mini-line" />
                  <span className="mini-line short" />
                  <span className="mini-button" />
                </div>
                <div>
                  Actual
                  <span className="mini-line" />
                  <span className="mini-line short" />
                  <span className="mini-button changed" />
                </div>
              </div>
              <p>
                Upload a pair to inspect a real prediction, or install the
                recorded case bundle.
              </p>
            </div>
          )}
          <div className="exhibit-caption">
            <span>01 / COMPARE THE EVIDENCE</span>
            <p>
              A useful location is a starting point. A trustworthy explanation
              is a separate challenge.
            </p>
          </div>
        </div>
      </section>
      <section className="section">
        <div className="section-heading">
          <div className="eyebrow">FOUR WAYS OF SEEING</div>
          <h2>
            Different representations.
            <br />
            One research question.
          </h2>
          <p>
            The encoders, heads, preprocessing and region rules differ. This is
            a comparison of complete pipelines.
          </p>
        </div>
        <div className="model-strips">
          {models.map((m, i) => (
            <button
              className="model-strip"
              key={m.id}
              onClick={() => navigate("research")}
              style={{ "--model-color": m.color } as React.CSSProperties}
            >
              <span className="strip-index">0{i + 1}</span>
              <div>
                <h3>{m.name}</h3>
                <p>{m.kind}</p>
              </div>
              <span className="strip-owner">{m.owner}</span>
              <ArrowUpRight size={24} />
            </button>
          ))}
        </div>
      </section>
      <section className="findings section">
        <div>
          <div className="eyebrow">WHAT THE EXPERIMENTS SHOW</div>
          <h2>
            Finding a difference
            <br />
            is only the beginning.
          </h2>
          <p>
            We separate whether a change is detected, whether the region fits,
            and whether the description is correct. A single accuracy number
            hides that distinction.
          </p>
          <Button variant="secondary" onClick={() => navigate("explorer")}>
            Inspect the results <ChevronRight size={16} />
          </Button>
        </div>
        <div className="finding-numbers">
          <div>
            <strong>4,400</strong>
            <span>external DiffSpot image pairs</span>
          </div>
          <div>
            <strong>
              95.36<span>%</span>
            </strong>
            <span>DINO proposal pointing · all changed pairs</span>
          </div>
          <div>
            <strong>
              31.05<span>%</span>
            </strong>
            <span>DINO + Kimi correct-description recall</span>
          </div>
        </div>
      </section>
    </>
  );
}

function UploadField({
  label,
  onFile,
  disabled,
}: {
  label: string;
  onFile: (f: File) => void;
  disabled: boolean;
}) {
  return (
    <label className="upload-field">
      <Upload size={20} />
      <strong>{label}</strong>
      <span>PNG / JPEG · up to 10 MB, 2 MP</span>
      <input
        aria-label={label}
        type="file"
        disabled={disabled}
        accept="image/png,image/jpeg"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onFile(f);
        }}
      />
    </label>
  );
}

function Playground() {
  const [files, setFiles] = useState<(File | null)[]>([null, null]),
    [urls, setUrls] = useState(["", ""]),
    [selected, setSelected] = useState<ModelId[]>(models.map((m) => m.id)),
    [results, setResults] = useState<Partial<Record<ModelId, Prediction>>>({}),
    [verification, setVerification] = useState<
      Partial<Record<ModelId, Verification>>
    >({}),
    [status, setStatus] = useState<Partial<Record<ModelId, string>>>({}),
    [cap, setCap] = useState<Cap | null>(null),
    [connection, setConnection] = useState("Not connected"),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [pair, setPair] = useState(""),
    [pixel, setPixel] = useState<number | null>(null),
    [code, setCode] = useState(""),
    [paid, setPaid] = useState(false);
  const stop = useRef(false);
  const urlRef = useRef(urls);
  urlRef.current = urls;
  useEffect(
    () => () =>
      urlRef.current.forEach((u) => {
        if (u) URL.revokeObjectURL(u);
      }),
    [],
  );
  const upload = (i: number, f: File) => {
    if (busy) return;
    if (f.size > 10 * 1024 * 1024) {
      setError("Each upload must be at most 10 MB");
      return;
    }
    if (urls[i]) URL.revokeObjectURL(urls[i]);
    setFiles((a) => a.map((v, j) => (j === i ? f : v)));
    setUrls((a) => a.map((v, j) => (j === i ? URL.createObjectURL(f) : v)));
    setResults({});
    setVerification({});
    setStatus({});
    setPair("");
    setPixel(null);
    setError("");
  };
  async function connect() {
    try {
      setConnection("Connecting…");
      const c = await call<Cap>("/capabilities", []);
      setCap(c);
      setConnection(`${c.runtime} · ${c.device}`);
    } catch {
      setConnection("Backend unavailable");
      setError(
        "The Gradio backend is offline, starting, or not configured. Recorded results remain available in Benchmark.",
      );
    }
  }
  async function run() {
    if (!files[0] || !files[1] || !selected.length) return;
    setBusy(true);
    setError("");
    stop.current = false;
    setResults({});
    setVerification({});
    setStatus({});
    try {
      const sizes: number[][] = [];
      for (const file of files) {
        if (!file || !["image/png", "image/jpeg"].includes(file.type))
          throw Error("Upload PNG or JPEG images.");
        let image: ImageBitmap;
        try {
          image = await createImageBitmap(file);
        } catch {
          throw Error(
            "The image could not be read. Choose a valid PNG or JPEG.",
          );
        }
        sizes.push([image.width, image.height]);
        image.close();
      }
      if (sizes.some(([w, h]) => w * h > 2_000_000))
        throw Error("Each image must be at most two megapixels.");
      if (sizes[0][0] !== sizes[1][0])
        throw Error(
          "Use matching image widths. Recapture the same viewport; images are never stretched.",
        );
      if (sizes.some(([w, h]) => w < 512 || h < 512))
        throw Error(
          "The four-model playground requires images at least 512 × 512 pixels.",
        );
      const c = await call<Cap>("/capabilities", []);
      setCap(c);
      setConnection(`${c.runtime} · ${c.device}`);
      const p = await call<{ pair_id: string; changed_pixel_fraction: number }>(
        "/prepare_pair",
        [handle_file(files[0]), handle_file(files[1])],
      );
      setPair(p.pair_id);
      setPixel(p.changed_pixel_fraction);
      for (const id of selected) {
        if (stop.current) break;
        const available = c.models.find((m) => m.id === id);
        if (!available?.available) {
          setStatus((s) => ({
            ...s,
            [id]: available?.reason || "Model unavailable",
          }));
          continue;
        }
        setStatus((s) => ({ ...s, [id]: "Queued" }));
        try {
          const r = await call<Prediction>(
            "/predict_one",
            [p.pair_id, id],
            (s) => setStatus((a) => ({ ...a, [id]: s })),
          );
          setResults((a) => ({ ...a, [id]: r }));
          setStatus((s) => ({ ...s, [id]: "Complete" }));
        } catch (e) {
          const message = String(e);
          setStatus((s) => ({ ...s, [id]: message }));
          if (/quota|exhausted/i.test(message)) {
            setError(
              "GPU quota exhausted. Completed results have been preserved.",
            );
            break;
          }
        }
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function verify(id: ModelId) {
    if (!paid || !results[id]?.prediction_id) return;
    setBusy(true);
    setError("");
    try {
      const r = await call<Verification>("/verify_one", [
        pair,
        results[id]!.prediction_id,
        code,
      ]);
      setVerification((v) => ({ ...v, [id]: r }));
    } catch (e) {
      setError(`Verification unavailable: ${String(e)}`);
    } finally {
      setBusy(false);
    }
  }
  function download() {
    const data = new Blob(
      [
        JSON.stringify(
          {
            source: "live",
            results,
            verification,
            pixel_difference_fraction: pixel,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
    const u = URL.createObjectURL(data);
    const a = document.createElement("a");
    a.href = u;
    a.download = "regression-lens-report.json";
    a.click();
    URL.revokeObjectURL(u);
  }
  return (
    <div className="page playground">
      <div className="page-title">
        <div>
          <div className="eyebrow">LIVE PLAYGROUND</div>
          <h1>Bring your own evidence.</h1>
          <p>
            Run one model or compare all four. Verification is a separate,
            optional step.
          </p>
        </div>
        <button className="connection" onClick={connect}>
          <span className={`dot ${cap ? "" : "muted"}`} />
          {connection}
        </button>
      </div>
      <div className="playground-layout">
        <aside className="input-panel">
          <div className="panel-title">
            <span>01</span> Screenshot pair
          </div>
          <UploadField
            label="Expected screenshot"
            disabled={busy}
            onFile={(f) => upload(0, f)}
          />
          <UploadField
            label="Actual screenshot"
            disabled={busy}
            onFile={(f) => upload(1, f)}
          />
          <p className="small-note">
            Matching widths, at least 512 × 512. Different heights are
            preserved. Hosted URL capture is not enabled until its browser
            isolation checks pass.
          </p>
          <div className="panel-title">
            <span>02</span> Choose your models
          </div>
          <div className="model-checks">
            {models.map((m) => (
              <label
                key={m.id}
                style={{ "--model-color": m.color } as React.CSSProperties}
              >
                <input
                  type="checkbox"
                  checked={selected.includes(m.id)}
                  disabled={busy}
                  onChange={() =>
                    setSelected((s) =>
                      s.includes(m.id)
                        ? s.filter((v) => v !== m.id)
                        : [...s, m.id],
                    )
                  }
                />
                <span className="model-dot" />
                <span>{m.name}</span>
              </label>
            ))}
          </div>
          <Button
            onClick={run}
            disabled={busy || !files[0] || !files[1] || !selected.length}
          >
            <Play size={15} />
            {busy ? "Investigating…" : "Run selected models"}
          </Button>
          {busy && (
            <Button
              variant="secondary"
              onClick={() => {
                stop.current = true;
              }}
            >
              Stop after this model
            </Button>
          )}
          <p className="small-note">
            Real inference · sequential GPU allocations · no paid API calls
          </p>
          <div className="panel-title">
            <span>03</span> Optional description
          </div>
          <label className="paid-toggle">
            <input
              type="checkbox"
              checked={paid}
              onChange={(e) => setPaid(e.target.checked)}
            />{" "}
            Enable paid Kimi verification
          </label>
          {paid && (
            <>
              <input
                className="text-input"
                type="password"
                aria-label="Demo access code"
                placeholder="Demo access code"
                value={code}
                onChange={(e) => setCode(e.target.value)}
              />
              <p className="small-note">
                Click Verify on a completed result to send the selected
                screenshots and region crops to OpenRouter. Up to one paid
                request per selected region.
              </p>
            </>
          )}
        </aside>
        <div className="inspection">
          {error && (
            <div role="alert" className="notice">
              {error}
            </div>
          )}
          {urls.every(Boolean) ? (
            <Workspace
              expected={urls[0]}
              actual={urls[1]}
              predictions={Object.values(results) as Prediction[]}
            />
          ) : (
            <div className="empty-workspace">
              <ScanLine size={52} />
              <h2>Your inspection starts here.</h2>
              <p>
                Upload expected and actual screenshots.
                <br />
                The comparison canvas will preserve their original geometry.
              </p>
              <div className="empty-coordinates">
                x: — &nbsp;&nbsp; y: — &nbsp;&nbsp; Δ: —
              </div>
            </div>
          )}
          <div className="result-heading">
            <h2>
              Model evidence{" "}
              <span>
                {Object.keys(results).length} / {selected.length}
              </span>
            </h2>
            <button onClick={download} disabled={!Object.keys(results).length}>
              <Download size={15} /> Export report
            </button>
          </div>
          {pixel !== null && (
            <p className="pixel-readout">
              <Activity size={14} /> Pixel baseline:{" "}
              <strong>{number(pixel)}</strong> of pixels differ. This is not a
              semantic regression decision.
            </p>
          )}
          <div className="results-list">
            {models
              .filter((m) => selected.includes(m.id))
              .map((m) => (
                <Result
                  key={m.id}
                  id={m.id}
                  result={results[m.id]}
                  verification={verification[m.id]}
                  status={
                    status[m.id] ||
                    cap?.models.find((v) => v.id === m.id)?.reason ||
                    "Awaiting analysis"
                  }
                  action={
                    paid && results[m.id]?.box ? (
                      <Button
                        variant="secondary"
                        disabled={busy}
                        onClick={() => verify(m.id)}
                      >
                        Verify with Kimi <ArrowUpRight size={14} />
                      </Button>
                    ) : undefined
                  }
                />
              ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function Result({
  id,
  result,
  verification,
  status,
  action,
}: {
  id: ModelId;
  result?: Prediction;
  verification?: Verification;
  status: string;
  action?: React.ReactNode;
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
                KIMI · {verification.decision}
                {verification.cached ? " · CACHED" : ""}
              </span>
              <p>{verification.description}</p>
            </div>
          ) : (
            <p className="small-note">
              Detector evidence only. A visual difference is not proof of an
              unintended regression.
            </p>
          )}
          {action}
        </>
      ) : (
        <p className="small-note">{status}</p>
      )}
    </article>
  );
}

function Explorer({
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
  const current = cases.find((c) => c.id === id) || cases[0];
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
          <div className="eyebrow">BENCHMARK EXPLORER</div>
          <h1>Follow the evidence.</h1>
          <p>
            Same image pair. Four approaches. Inspect what each model actually
            returned.
          </p>
        </div>
        <span className="pill recorded">
          <span className="dot" /> RECORDED RESULTS · NO INFERENCE
        </span>
      </div>
      <Metrics metrics={benchmark.models} />
      {!catalog ? (
        <div className="notice">
          {error || "Loading recorded research artifacts…"}
        </div>
      ) : (
        <>
          <div className="explorer-layout">
            <aside className="case-browser">
              <div className="panel-title">
                Case collection <span>{cases.length}</span>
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
                Seed 490 · one case per operator/tier + five identical controls.
                Missing peer records remain unavailable.
              </p>
            </aside>
            <div className="inspection">
              {current ? (
                <>
                  <div className="case-heading">
                    <div>
                      <span className="eyebrow">
                        {current.tier} / {current.operator.replaceAll("_", " ")}
                      </span>
                      <h2>One pair, multiple interpretations.</h2>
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
                    expected={current.expected}
                    actual={current.actual}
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
                  <p className="small-note">
                    Playback animation is not a measurement of model speed.
                  </p>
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
                        <div key={m.id}>
                          <Result
                            id={m.id}
                            result={stage >= 1 ? r?.prediction : undefined}
                            verification={
                              stage >= 2 ? r?.verification : undefined
                            }
                            status={
                              stage === 0
                                ? "Recorded input loaded"
                                : r?.prediction
                                  ? ""
                                  : "Per-case artifact not supplied"
                            }
                          />
                          {reveal && r?.judge && (
                            <span className="judge-note">
                              Official description verdict:{" "}
                              {judgeVerdict(
                                r.judge,
                                current.tier !== "no_diff",
                              )}
                            </span>
                          )}
                        </div>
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

function Metrics({ metrics }: { metrics: Metric[] }) {
  return (
    <section className="metrics">
      <div>
        <div className="eyebrow">FULL DIFFSPOT BENCHMARK</div>
        <h2>
          4,400 pairs.
          <br />
          Separate measures.
        </h2>
        <p>
          3,900 changes + 500 identical controls. These metrics describe the
          full benchmark, not the selected replay cases.
        </p>
      </div>
      <div className="chart">
        <h3>
          Correct-description recall <span>/ changed pairs</span>
        </h3>
        <div style={{ height: 165 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={metrics}
              layout="vertical"
              margin={{ left: 0, right: 25 }}
            >
              <XAxis
                type="number"
                domain={[0, 1]}
                tickFormatter={number}
                tick={{ fill: "#9ca594", fontSize: 11 }}
              />
              <YAxis
                type="category"
                dataKey="model"
                width={95}
                tick={{ fill: "#c4cbbb", fontSize: 12 }}
              />
              <Tooltip
                formatter={(v) => number(Number(v))}
                contentStyle={{
                  background: "#191e17",
                  border: "1px solid #414936",
                  borderRadius: 8,
                }}
              />
              <Bar dataKey="description_recall" radius={[0, 3, 3, 0]}>
                {metrics.map((m) => (
                  <Cell
                    key={m.directory}
                    fill={
                      models.find((v) => v.id === m.directory)?.color ||
                      "#b6a1e8"
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div className="metric-table">
        <table>
          <thead>
            <tr>
              <th>Model</th>
              <th>Detect recall</th>
              <th>Pointing</th>
              <th>Mean IoU</th>
              <th>Official acc.</th>
              <th>Description recall</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((m) => (
              <tr key={m.directory}>
                <td>{m.model}</td>
                <td>{number(m.detection_recall)}</td>
                <td>{number(m.pointing_all_changed)}</td>
                <td>{m.mean_iou_all_changed.toFixed(3)}</td>
                <td>{number(m.description_accuracy)}</td>
                <td>{number(m.description_recall)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="small-note">
          Pointing/IoU use all changed pairs. Identical-control specificity is
          100% for these runs; this does not test browser-noise rejection.
        </p>
      </div>
    </section>
  );
}

function Research({ catalog }: { catalog: Catalog | null }) {
  return (
    <div className="page research">
      <div className="eyebrow">ABOUT THE RESEARCH</div>
      <h1>Beyond pixel differences.</h1>
      <p className="research-lead">
        Regression Lens investigates the gap between noticing that pixels
        changed and producing a useful visual regression report for a developer.
      </p>
      <div className="research-columns">
        <section>
          <span className="section-number">01 / THE PROBLEM</span>
          <h2>
            Different pixels.
            <br />
            Different meanings.
          </h2>
          <p>
            Browser rendering can alter text edges across an entire interface. A
            genuine CSS regression can affect only a small border or a few
            characters. Pixel magnitude alone does not decide which difference
            matters.
          </p>
          <p>
            Our models learn from Design2Code-derived regression, benign-browser
            and no-change pairs. Every derivative of a source webpage stays in
            one split.
          </p>
        </section>
        <section>
          <span className="section-number">02 / THE METHOD</span>
          <h2>
            Detect. Localize.
            <br />
            Then describe.
          </h2>
          <p>
            Each selected pipeline compares expected and actual screenshots.
            Model-specific heads and region rules produce a score and spatial
            evidence. Kimi K2.5 optionally verifies a proposed region and
            describes visible differences.
          </p>
          <p>
            The language stage sees overviews and aligned crops. It can retain
            or reject a region; it does not refine its coordinates. Description
            judging and geometric evaluation are separate.
          </p>
        </section>
      </div>
      <section className="section">
        <div className="eyebrow">THE FOUR TRACKS</div>
        <div className="research-models">
          {models.map((m) => (
            <article
              key={m.id}
              style={{ "--model-color": m.color } as React.CSSProperties}
            >
              <span className="model-dot" />
              <h2>{m.name}</h2>
              <p>{m.kind}</p>
              <p>
                {
                  {
                    dino: "DINOv2 and DINOv3 were studied through training-free feature distances and frozen-backbone spatial heads. A three-seed ablation isolated the role of benign training examples.",
                    fc_siam_diff:
                      "A fully convolutional Siamese network predicts per-pixel change categories. Its pixel-difference gate, operator vote and box rule are retained. Public hosting permission for upstream code requires clarification.",
                    siglip:
                      "A shared SigLIP encoder with its last four blocks fine-tuned, paired patch features, self-calibration, and image, patch and type heads.",
                    sam2: "The SAM2 Hiera-Tiny image encoder is used in a Siamese tile classifier. The top-scoring tile provides a coarse box and centre point; the promptable segmentation decoder is not used.",
                  }[m.id]
                }
              </p>
              <div className="owner">{m.owner}</div>
            </article>
          ))}
        </div>
      </section>
      <Metrics metrics={benchmark.models} />
      <div className="research-columns">
        <section>
          <span className="section-number">03 / EXTERNAL TRANSFER</span>
          <h2>
            Thirteen labels do not
            <br />
            make the same taxonomy.
          </h2>
          <p>
            Design2Code and DiffSpot each contain thirteen edit types, but only
            2,616 of DiffSpot’s 3,900 changes have a compatible training-label
            mapping. All operators remain in detection, localization and
            description evaluation.
          </p>
          <p>
            Class F1 uses compatible labels only. DINO and SAM2 do not have type
            heads. A generative description can express an unmapped visual
            effect without inventing a new trained category.
          </p>
        </section>
        <section>
          <span className="section-number">04 / WHAT REMAINS</span>
          <h2>
            A useful point is
            <br />
            not a tight box.
          </h2>
          <p>
            High detection or pointing scores do not guarantee precise region
            extent or correct descriptions. DINO’s joint correct-description and
            accepted-box IoU ≥ 0.5 recall was 4.85%.
          </p>
          <p>
            Future work should align visual-property coverage and region
            targets, reserve separate data for VLM integration, and include a
            matched VLM-only control. Thinking-mode benefits have not been
            measured.
          </p>
        </section>
      </div>
      <section className="research-note">
        <Info />
        <div>
          <h3>Interpretation matters.</h3>
          <p>
            Models and thresholds were selected on Design2Code. DiffSpot
            remained an external benchmark without tuning. Its controls are
            identical images, not benign browser variations. Published VLM-only
            results use a different input/prompt protocol; this project does not
            establish a controlled improvement from detector guidance.
          </p>
          <a
            href="https://arxiv.org/html/2605.29615"
            target="_blank"
            rel="noreferrer"
          >
            DiffSpot paper <ExternalLink size={13} />
          </a>{" "}
          ·{" "}
          <a
            href="https://github.com/realdevvora/csc490-project/tree/main/docs/results/diffspot"
            target="_blank"
            rel="noreferrer"
          >
            Full experiment reports <ExternalLink size={13} />
          </a>
        </div>
      </section>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
