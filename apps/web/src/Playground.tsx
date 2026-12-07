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
import {
  call,
  handle_file,
  hasHuggingFaceToken,
  setHuggingFaceToken,
  supportsHuggingFaceAuth,
} from "./api";
import { canCaptureTab, captureTab } from "./tabCapture";
import {
  captureViewport,
  MAX_UPLOAD_BYTES,
  prepareImages,
  readScreenshot,
} from "./imagePair";
import type { CropAnchor } from "./imagePair";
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
        {file?.name || "PNG or JPEG · up to 50 MB"}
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
  const [anchor, setAnchor] = useState<CropAnchor>("top-left");
  const [prepared, setPrepared] = useState<Awaited<
    ReturnType<typeof prepareImages>
  > | null>(null);
  const [preparing, setPreparing] = useState(false);
  const [hfToken, setHfToken] = useState("");
  const [authenticated, setAuthenticated] = useState(hasHuggingFaceToken);
  const [quota, setQuota] = useState(false);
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
  const busy = activity !== null || preparing || connection === "Connecting…";
  useEffect(() => {
    let cancelled = false;
    let previews: string[] = [];
    setPrepared(null);
    setUrls(["", ""]);
    if (!files[0] || !files[1]) {
      setPreparing(false);
      return;
    }
    setPreparing(true);
    prepareImages([files[0], files[1]], anchor)
      .then((value) => {
        if (cancelled) return;
        previews = value.files.map((file) => URL.createObjectURL(file));
        setUrls(previews);
        setPrepared(value);
      })
      .catch((e) => {
        if (!cancelled) setError(String(e));
      })
      .finally(() => {
        if (!cancelled) setPreparing(false);
      });
    return () => {
      cancelled = true;
      previews.forEach((url) => URL.revokeObjectURL(url));
    };
  }, [files, anchor]);
  function resetEvidence() {
    setResults({});
    setVerification({});
    setStatus({});
    setPair("");
    setPixel(null);
    setError("");
  }
  const upload = (i: number, f: File) => {
    if (busy) return;
    if (f.size > MAX_UPLOAD_BYTES) {
      setError("Each upload must be at most 50 MB");
      return;
    }
    setFiles((a) => a.map((v, j) => (j === i ? f : v)));
    resetEvidence();
    setCaptureMetadata(null);
  };
  async function captureWebsite() {
    if (!files[0] || busy) return;
    setActivity("capture");
    setError("");
    try {
      const expected = await readScreenshot(files[0]);
      const { width, height } = captureViewport(expected);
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
      setConnection(
        c.gpu_sponsored ? "Shared demo GPU" : `${c.runtime} · ${c.device}`,
      );
    } catch (error) {
      setConnection("Backend unavailable");
      setCap(null);
      setError(
        /401|403|unauthoriz|invalid.*token|authentication/i.test(String(error))
          ? "Hugging Face authentication failed. Check the token's validity and access to the inference Space, or forget it to connect anonymously."
          : error instanceof Error &&
              error.message.includes("Live inference is not configured")
            ? error.message
            : "Inference is offline or starting. Try connecting again. You can still explore the saved benchmarks.",
      );
    }
  }
  async function authenticate(clear = false) {
    try {
      setHuggingFaceToken(clear ? "" : hfToken);
      setAuthenticated(!clear);
      setHfToken("");
      setCap(null);
      setPair("");
      setQuota(false);
      await connect();
    } catch (e) {
      setError(String(e));
    }
  }
  async function run() {
    if (!prepared || !selected.length) return;
    setActivity("models");
    setError("");
    setQuota(false);
    stop.current = false;
    setResults({});
    setVerification({});
    setStatus({});
    try {
      const c = await call<Cap>("/capabilities", []);
      setCap(c);
      if (!c.verification_configured) setPaid(false);
      setConnection(
        c.gpu_sponsored ? "Shared demo GPU" : `${c.runtime} · ${c.device}`,
      );
      if (c.gpu_sponsored && c.gpu_access && !c.gpu_access.available)
        throw Error(
          c.gpu_access.reason ||
            "Shared GPU access is unavailable; try again later.",
        );
      const p = await call<{ pair_id: string; changed_pixel_fraction: number }>(
        "/prepare_pair",
        [handle_file(prepared.files[0]), handle_file(prepared.files[1])],
      );
      setPair(p.pair_id);
      setPixel(p.changed_pixel_fraction);
      let completed = 0;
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
          completed++;
          setStatus((s) => ({ ...s, [id]: "Complete" }));
        } catch (e) {
          const message = String(e);
          setStatus((s) => ({ ...s, [id]: message }));
          if (/quota|exhausted|shared gpu/i.test(message)) {
            const shared = Boolean(c.gpu_sponsored);
            setQuota(true);
            setStatus((statuses) => ({
              ...statuses,
              [id]: shared ? "Shared GPU access paused" : "GPU quota exhausted",
              ...Object.fromEntries(
                selected
                  .slice(selected.indexOf(id) + 1)
                  .map((model) => [
                    model,
                    shared
                      ? "Not run — shared GPU access paused"
                      : "Not run — GPU quota exhausted",
                  ]),
              ),
            }));
            setError(
              shared
                ? `${message.replace(/^Error:\s*/, "")} ${completed ? "Completed results are preserved." : "No model predictions were completed."}`
                : `Hugging Face GPU quota exhausted. ${completed ? "Completed results are preserved." : "No model predictions were completed."} Use your own Hugging Face quota below, wait for it to reset, or explore the recorded Benchmark examples.`,
            );
            break;
          }
        }
      }
      if (c.gpu_sponsored) {
        try {
          setCap(await call<Cap>("/capabilities", []));
        } catch {
          // A usage refresh must not discard completed model evidence.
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
            alignment: prepared?.geometry,
            coordinate_space:
              "Aligned preview pixels; use crop offsets and content/output sizes to relate boxes to the original screenshots.",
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
            onChange={(e) => {
              setActualSource(e.target.value);
              setFiles((current) => [current[0], null]);
              setCaptureMetadata(null);
              resetEvidence();
            }}
          >
            <option value="upload">Upload screenshot</option>
            {canCaptureTab() && (
              <option value="tab">Capture browser tab</option>
            )}
            <option value="website">Capture website URL</option>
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
                Captures the visible area of the tab you choose. Resize that tab
                to the expected page width for the closest layout match.
                Different image sizes are aligned below after capture.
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
                Playwright renders a fresh page at the expected screenshot's
                width (320–4096 px), then captures a bounded viewport. Long
                pages are limited to two megapixels before alignment.
                {cap?.capture_available
                  ? " Use a public HTTPS page that opens without signing in."
                  : " URL rendering requires a local capture-enabled backend. The hosted app supports browser-tab capture instead."}
              </p>
              {captureMetadata && (
                <p className="small-note">
                  Website captured. Review the pair, then run the selected
                  models.
                </p>
              )}
            </>
          )}
          <label className="small-note" htmlFor="crop-anchor">
            Compare region
          </label>
          <select
            id="crop-anchor"
            className="text-input"
            disabled={busy}
            value={anchor}
            onChange={(e) => {
              setAnchor(e.target.value as CropAnchor);
              resetEvidence();
            }}
          >
            <option value="top-left">Align top-left (webpages)</option>
            <option value="center">Align centres</option>
          </select>
          <div className="pair-preparation" role="status">
            {preparing ? (
              "Preparing aligned preview…"
            ) : prepared ? (
              <>
                <strong>
                  Aligned preview · {prepared.geometry.output.width} ×{" "}
                  {prepared.geometry.output.height} px
                </strong>
                <p>
                  Expected {prepared.geometry.originals[0].width} ×{" "}
                  {prepared.geometry.originals[0].height}; actual{" "}
                  {prepared.geometry.originals[1].width} ×{" "}
                  {prepared.geometry.originals[1].height}.
                  {prepared.geometry.originals.some(
                    (size) =>
                      size.width !== prepared.geometry.crops[0].width ||
                      size.height !== prepared.geometry.crops[0].height,
                  ) &&
                    " Cropped to the shared area. Content outside this crop is not evaluated."}
                  {prepared.geometry.scale < 1 &&
                    " Both images reduced together to fit the inference limit."}
                  {(prepared.geometry.output.width !==
                    prepared.geometry.content.width ||
                    prepared.geometry.output.height !==
                      prepared.geometry.content.height) &&
                    " White padding added at the right or bottom to meet model input sizes."}
                </p>
              </>
            ) : (
              "Upload or capture both images to preview the region the models will inspect."
            )}
          </div>
          <p className="small-note">
            Cropping preserves alignment; it cannot undo responsive-layout
            differences caused by different browser widths.
          </p>
          {cap?.gpu_sponsored && cap.gpu_access && (
            <section
              className="sponsored-access"
              aria-label="Shared GPU access"
            >
              <strong>Demo GPU included</strong>
              <p>
                No Hugging Face account or token needed. This demo shares a
                limited GPU allowance.
              </p>
              <p>
                {cap.gpu_access.session_calls} model calls per browser session
                per day; {cap.gpu_access.calls_per_minute} per minute across the
                demo. Running all four models uses four calls. Cached repeats on
                the same prepared pair do not use another call.
              </p>
              <p>
                {cap.gpu_access.remaining_calls} of {cap.gpu_access.daily_calls}{" "}
                shared model attempts remain today. Quota is checked again
                before every call.
              </p>
              {cap.gpu_access.reason && <p>{cap.gpu_access.reason}</p>}
              <a className="access-help" href="/explorer">
                Explore recorded benchmarks <ArrowUpRight size={12} />
              </a>
            </section>
          )}
          {cap && !cap.gpu_sponsored && supportsHuggingFaceAuth() && (
            <details
              className="inference-access"
              open={quota || authenticated || undefined}
            >
              <summary>
                Hugging Face GPU access
                {authenticated ? " · token active" : " · optional"}
              </summary>
              <p className="small-note">
                Anonymous GPU access has a smaller quota. Use a Hugging Face
                token restricted to this Space to use your account's quota. Your
                token stays in memory until refresh and is sent only to Hugging
                Face for authentication. It is not your Kimi API key.
              </p>
              <a
                className="access-help"
                href="https://huggingface.co/settings/tokens"
                target="_blank"
                rel="noopener noreferrer"
              >
                Create a Hugging Face token <ArrowUpRight size={12} />
              </a>
              <input
                className="text-input"
                type="password"
                aria-label="Hugging Face access token"
                autoComplete="off"
                spellCheck={false}
                value={hfToken}
                disabled={busy}
                placeholder="hf_…"
                onChange={(e) => setHfToken(e.target.value)}
              />
              <div className="access-actions">
                <Button
                  variant="secondary"
                  disabled={busy || !hfToken.trim()}
                  onClick={() => authenticate()}
                >
                  Use my GPU quota
                </Button>
                {authenticated && (
                  <button disabled={busy} onClick={() => authenticate(true)}>
                    Forget token
                  </button>
                )}
              </div>
              <p className="small-note">
                Account quotas still apply. After changing access, run the
                comparison again before requesting explanations.
              </p>
            </details>
          )}
          <div className="panel-title">Models</div>
          <div className="model-checks">
            {models.map((m) => (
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
          <Button
            onClick={run}
            disabled={
              busy ||
              !prepared ||
              !selected.some(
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
              {quota && (
                <p>
                  <a className="access-help" href="/explorer">
                    Explore recorded benchmarks <ArrowUpRight size={12} />
                  </a>
                </p>
              )}
            </div>
          )}
          {urls.every(Boolean) ? (
            <Workspace
              expected={urls[0]}
              actual={urls[1]}
              coordinateLabel="aligned pixels"
              predictions={Object.values(results) as Prediction[]}
              modelIds={models.map((model) => model.id)}
            />
          ) : (
            <div className="empty-workspace">
              <ScanLine size={52} />
              <h2>Your inspection starts here.</h2>
              <p>
                Upload expected and actual screenshots.
                <br />
                You will preview the aligned images before running the models.
              </p>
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
                    paid &&
                    cap?.verification_configured &&
                    results[m.id]?.box ? (
                      <Button
                        variant="secondary"
                        disabled={busy || !pair}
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
