import { useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  Download,
  Play,
  ScanLine,
  Upload,
} from "lucide-react";
import { Button } from "./Button";
import { Workspace } from "./Workspace";
import { Result } from "./Result";
import { call, handle_file } from "./api";
import { canCaptureTab, captureTab } from "./tabCapture";
import { models, percent } from "./types";
import type { Cap, ModelId, Prediction, Verification } from "./types";
function UploadField({
  label,
  file,
  onFile,
  disabled,
}: {
  label: string;
  file: File | null;
  onFile: (f: File) => void;
  disabled: boolean;
}) {
  return (
    <label className="upload-field">
      <Upload size={20} />
      <strong>{label}</strong>
      <span title={file?.name}>
        {file?.name || "PNG or JPEG · up to 10 MB"}
      </span>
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

export function Playground() {
  const [actualSource, setActualSource] = useState("upload");
  const [website, setWebsite] = useState("");
  const [captureMetadata, setCaptureMetadata] = useState<Record<
    string,
    unknown
  > | null>(null);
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
    [activity, setActivity] = useState<"capture" | "models" | "kimi" | null>(
      null,
    ),
    [error, setError] = useState(""),
    [pair, setPair] = useState(""),
    [pixel, setPixel] = useState<number | null>(null),
    [code, setCode] = useState(""),
    [paid, setPaid] = useState(false);
  const stop = useRef(false);
  const busy = activity !== null;
  const publicDemo = import.meta.env.PROD || cap?.public_demo;
  const holdFcSiam =
    publicDemo &&
    !cap?.models.some(
      (model) => model.id === "fc_siam_diff" && model.available,
    );
  const playgroundModels = holdFcSiam
    ? models.filter((m) => m.id !== "fc_siam_diff")
    : models;
  const selectedModels = selected.filter((id) =>
    playgroundModels.some((model) => model.id === id),
  );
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
    setCaptureMetadata(null);
  };
  async function captureWebsite() {
    if (!files[0] || busy) return;
    setActivity("capture");
    setError("");
    try {
      const expected = await createImageBitmap(files[0]);
      const [width, height] = [expected.width, expected.height];
      expected.close();
      const result = await call<{
        png_base64: string;
        metadata: Record<string, unknown>;
      }>("/capture_page", [website, width, height]);
      const bytes = Uint8Array.from(atob(result.png_base64), (c) =>
        c.charCodeAt(0),
      );
      upload(1, new File([bytes], "actual-website.png", { type: "image/png" }));
      setCaptureMetadata(result.metadata);
    } catch (e) {
      setError(`Website capture unavailable: ${String(e)}`);
    } finally {
      setActivity(null);
    }
  }
  async function captureBrowserTab() {
    setActivity("capture");
    setError("");
    try {
      const { file, metadata } = await captureTab();
      if (files[0]) {
        const expected = await createImageBitmap(files[0]);
        const width = expected.width;
        expected.close();
        if (width !== metadata.viewport.width) {
          throw Error(
            `The expected screenshot is ${width}px wide. Resize the tab to match before capturing again.`,
          );
        }
      }
      upload(1, file);
      setCaptureMetadata(metadata);
    } catch (error) {
      const message =
        error instanceof DOMException && error.name === "NotAllowedError"
          ? "Tab capture was cancelled."
          : String(error);
      setError(message);
    } finally {
      setActivity(null);
    }
  }
  async function connect() {
    setError("");
    try {
      setConnection("Connecting…");
      const c = await call<Cap>("/capabilities", []);
      setCap(c);
      if (!c.verification_configured) setPaid(false);
      setConnection(`${c.runtime} · ${c.device}`);
    } catch (error) {
      setConnection("Backend unavailable");
      setCap(null);
      setError(
        error instanceof Error &&
          error.message.includes("Live inference is not configured")
          ? error.message
          : "Inference is offline or starting. Try connecting again. You can still explore the saved benchmarks.",
      );
    }
  }
  async function run() {
    if (!files[0] || !files[1] || !selectedModels.length) return;
    setActivity("models");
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
          "The playground requires images at least 512 × 512 pixels.",
        );
      const c = await call<Cap>("/capabilities", []);
      setCap(c);
      if (!c.verification_configured) setPaid(false);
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
      setActivity(null);
    }
  }
  async function verify(id: ModelId) {
    if (
      !paid ||
      !cap?.verification_configured ||
      !results[id]?.prediction_id ||
      !results[id]?.box
    )
      return;
    setActivity("kimi");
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
      setActivity(null);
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
            capture: captureMetadata,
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
          <h1>Compare a webpage</h1>
          <p>
            Start with an expected screenshot. Add the actual screenshot or
            capture a page, then inspect what the models find.
          </p>
        </div>
        <button className="connection" onClick={connect} disabled={busy}>
          <span className={`dot ${cap ? "" : "muted"}`} />
          {connection === "Not connected" ? "Connect inference" : connection}
        </button>
      </div>
      <div className="playground-layout">
        <aside className="input-panel">
          <div className="panel-title">Screenshot pair</div>
          <UploadField
            label="Expected screenshot"
            file={files[0]}
            disabled={busy}
            onFile={(f) => upload(0, f)}
          />
          <label className="small-note" htmlFor="actual-source">
            Actual UI source
          </label>
          <select
            id="actual-source"
            className="text-input"
            value={actualSource}
            disabled={busy}
            onChange={(e) => setActualSource(e.target.value)}
          >
            <option value="upload">Upload screenshot</option>
            {canCaptureTab() && (
              <option value="tab">Capture browser tab</option>
            )}
            {(!import.meta.env.PROD || cap?.capture_available) && (
              <option value="website">Capture website</option>
            )}
          </select>
          {actualSource === "upload" ? (
            <UploadField
              label="Actual screenshot"
              file={files[1]}
              disabled={busy}
              onFile={(f) => upload(1, f)}
            />
          ) : actualSource === "tab" ? (
            <>
              <Button
                variant="secondary"
                disabled={busy || !files[0]}
                onClick={captureBrowserTab}
              >
                {activity === "capture"
                  ? "Capturing browser tab…"
                  : "Capture browser tab"}
              </Button>
              <p className="small-note">
                Open the website in a tab with the same width as the expected
                screenshot. Choose that tab in the share picker, then review the
                captured image before running models.
              </p>
              {captureMetadata?.source === "browser-tab" && (
                <p className="small-note">Browser tab captured.</p>
              )}
            </>
          ) : (
            <>
              <input
                className="text-input"
                type="url"
                aria-label="Actual website URL"
                placeholder="https://example.com"
                value={website}
                disabled={busy}
                onChange={(e) => setWebsite(e.target.value)}
              />
              <Button
                variant="secondary"
                disabled={
                  busy || !files[0] || !website || !cap?.capture_available
                }
                onClick={captureWebsite}
              >
                {activity === "capture"
                  ? "Capturing website…"
                  : "Capture website"}
              </Button>
              <p className="small-note">
                Captures the visible viewport at the expected screenshot's width
                and height.
                {cap?.capture_available
                  ? " Use a public HTTPS page that opens without signing in."
                  : " Connect to a local capture-enabled service first."}
              </p>
              {captureMetadata && (
                <p className="small-note">
                  Website captured. Review the pair, then run the selected
                  models.
                </p>
              )}
            </>
          )}
          <p className="small-note">
            Use matching widths and at least 512 × 512 pixels. Images may have
            different heights.
          </p>
          <div className="panel-title">Models</div>
          <div className="model-checks">
            {playgroundModels.map((m) => (
              <label
                key={m.id}
                style={{ "--model-color": m.color } as React.CSSProperties}
              >
                <input
                  type="checkbox"
                  checked={selected.includes(m.id)}
                  disabled={
                    busy ||
                    (cap !== null &&
                      !cap.models.some(
                        (model) => model.id === m.id && model.available,
                      ))
                  }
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
                {cap &&
                  !cap.models.some(
                    (model) => model.id === m.id && model.available,
                  ) && <small>Unavailable on this backend</small>}
              </label>
            ))}
          </div>
          {holdFcSiam && (
            <p className="small-note">
              FC-Siam-diff results are available in{" "}
              <a href="/explorer">Benchmark</a>.
            </p>
          )}
          <Button
            onClick={run}
            disabled={
              busy ||
              !files[0] ||
              !files[1] ||
              !selectedModels.some(
                (id) =>
                  !cap ||
                  cap.models.some(
                    (model) => model.id === id && model.available,
                  ),
              )
            }
          >
            <Play size={15} />
            {activity === "models" ? "Running models…" : "Run selected models"}
          </Button>
          {activity === "models" && (
            <Button
              variant="secondary"
              onClick={() => {
                stop.current = true;
              }}
            >
              Stop after this model
            </Button>
          )}
          <div className="panel-title">Optional explanation</div>
          <label className="paid-toggle">
            <input
              type="checkbox"
              checked={paid}
              disabled={busy || !cap?.verification_configured}
              onChange={(e) => setPaid(e.target.checked)}
            />{" "}
            Enable paid Kimi verification
          </label>
          {!cap?.verification_configured && (
            <p className="small-note">
              {cap
                ? "Kimi is unavailable on this backend. Open Benchmark to see the recorded explanation scores."
                : "Connect inference to check whether Kimi is available."}
            </p>
          )}
          {paid && (
            <>
              {cap?.verification_requires_code !== false && (
                <input
                  className="text-input"
                  type="password"
                  aria-label="Demo access code"
                  placeholder="Demo access code"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                />
              )}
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
              modelIds={playgroundModels.map((model) => model.id)}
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
            </div>
          )}
          <div className="result-heading">
            <h2>
              Model evidence{" "}
              <span>
                {Object.keys(results).length} / {selectedModels.length}
              </span>
            </h2>
            <button onClick={download} disabled={!Object.keys(results).length}>
              <Download size={15} /> Export report
            </button>
          </div>
          {activity === "kimi" && (
            <p className="small-note" role="status">
              Kimi is reviewing the proposed region…
            </p>
          )}
          {pixel !== null && (
            <p className="pixel-readout" aria-live="polite">
              <Activity size={14} /> Pixel baseline:{" "}
              <strong>{percent(pixel)}</strong> of pixels differ. This is not a
              semantic regression decision.
            </p>
          )}
          <div className="results-list">
            {playgroundModels
              .filter((m) => selectedModels.includes(m.id))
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
                    paid &&
                    cap?.verification_configured &&
                    results[m.id]?.box ? (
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
