import { useEffect, useRef, useState } from "react";
import { models } from "./types";
import type { ModelId, Prediction } from "./types";

type Mode = "wipe" | "side" | "overlay" | "four";
type Props = {
  expected: string;
  actual: string;
  predictions: Prediction[];
  target?: number[];
  identical?: boolean;
  modelIds?: readonly ModelId[];
  coordinateLabel?: string;
};

export function Workspace({
  expected,
  actual,
  predictions,
  target,
  identical,
  modelIds,
  coordinateLabel = "original pixels",
}: Props) {
  const comparisonModels = modelIds
    ? models.filter((model) => modelIds.includes(model.id))
    : models;
  const [mode, setMode] = useState<Mode>("wipe");
  const [split, setSplit] = useState(50),
    [alpha, setAlpha] = useState(50);
  const [zoom, setZoom] = useState(1),
    [pan, setPan] = useState([0, 0]);
  const [size, setSize] = useState([1280, 800]);
  const [lens, setLens] = useState(false);
  const [showRegions, setShowRegions] = useState(true);
  const [cursor, setCursor] = useState<number[] | null>(null);
  const drag = useRef<number[] | null>(null);
  const wiping = useRef(false);

  useEffect(() => {
    let alive = true;
    const a = new Image(),
      b = new Image();
    const update = () => {
      if (alive && a.naturalWidth && b.naturalWidth)
        setSize([
          Math.max(a.naturalWidth, b.naturalWidth),
          Math.max(a.naturalHeight, b.naturalHeight),
        ]);
    };
    a.onload = update;
    b.onload = update;
    a.src = expected;
    b.src = actual;
    setPan([0, 0]);
    setZoom(1);
    return () => {
      alive = false;
    };
  }, [expected, actual]);

  async function exportImage() {
    const image = new Image();
    image.src = actual;
    await image.decode();
    const canvas = document.createElement("canvas");
    [canvas.width, canvas.height] = size;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, ...(size as [number, number]));
    ctx.drawImage(image, 0, 0);
    for (const p of predictions) {
      if (!p.box) continue;
      ctx.strokeStyle = models.find((m) => m.id === p.model_id)!.color;
      ctx.lineWidth = 3;
      ctx.setLineDash(p.detected ? [] : [8, 5]);
      ctx.strokeRect(...(p.box as [number, number, number, number]));
      ctx.setLineDash([]);
      ctx.fillStyle = ctx.strokeStyle;
      ctx.font = "16px sans-serif";
      ctx.fillText(p.model_id, p.box[0] + 4, Math.max(18, p.box[1] - 5));
    }
    const link = document.createElement("a");
    link.download = "regression-lens-proposals.png";
    link.href = canvas.toDataURL("image/png");
    link.click();
  }

  function view(
    ps: Prediction[],
    type: "wipe" | "side" | "overlay" | "actual" = "actual",
  ) {
    const transform = `translate(${pan[0]}px,${pan[1]}px) scale(${zoom})`;
    const endDrag = () => {
      drag.current = null;
      wiping.current = false;
    };
    return (
      <div
        className="image-frame"
        style={{ aspectRatio: `${size[0]}/${size[1]}` }}
        tabIndex={0}
        aria-label="Screenshot canvas; arrow keys pan when zoomed"
        onKeyDown={(e) => {
          if (
            zoom <= 1 ||
            !["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)
          )
            return;
          e.preventDefault();
          setPan(([x, y]) => [
            x + (e.key === "ArrowLeft" ? 25 : e.key === "ArrowRight" ? -25 : 0),
            y + (e.key === "ArrowUp" ? 25 : e.key === "ArrowDown" ? -25 : 0),
          ]);
        }}
        onPointerDown={(e) => {
          if (zoom > 1) {
            drag.current = [e.clientX - pan[0], e.clientY - pan[1]];
            e.currentTarget.setPointerCapture(e.pointerId);
          }
        }}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
        onLostPointerCapture={endDrag}
        onPointerMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          setCursor([e.clientX - r.left, e.clientY - r.top, r.width, r.height]);
          if (wiping.current)
            setSplit(
              Math.min(
                100,
                Math.max(0, ((e.clientX - r.left) / r.width) * 100),
              ),
            );
          else if (drag.current)
            setPan([e.clientX - drag.current[0], e.clientY - drag.current[1]]);
        }}
        onPointerLeave={() => setCursor(null)}
      >
        <div
          className="image-transform"
          style={{
            transform,
          }}
        >
          <img
            src={type === "side" ? expected : actual}
            alt={
              type === "side" ? "Expected webpage" : "Actual webpage rendering"
            }
            draggable={false}
          />
        </div>
        {(type === "wipe" || type === "overlay") && (
          <div
            className="expected-layer"
            style={
              type === "wipe"
                ? { clipPath: `inset(0 ${100 - split}% 0 0)` }
                : { opacity: alpha / 100 }
            }
          >
            <div className="image-transform" style={{ transform }}>
              <img src={expected} alt="Expected webpage" draggable={false} />
            </div>
          </div>
        )}
        {((showRegions && ps.some((prediction) => prediction.box)) ||
          target) && (
          <div
            className="image-transform image-annotations"
            style={{ transform }}
          >
            <svg
              viewBox={`0 0 ${size[0]} ${size[1]}`}
              className="prediction-layer"
              aria-label="Predicted regions in original screenshot coordinates"
            >
              {showRegions &&
                ps.map(
                  (p) =>
                    p.box && (
                      <g
                        key={p.model_id}
                        style={{
                          color: models.find((m) => m.id === p.model_id)?.color,
                        }}
                      >
                        <rect
                          x={p.box[0]}
                          y={p.box[1]}
                          width={p.box[2]}
                          height={p.box[3]}
                          fill="currentColor"
                          fillOpacity=".10"
                          stroke="currentColor"
                          strokeWidth={3 / zoom}
                          vectorEffect="non-scaling-stroke"
                          strokeDasharray={p.detected ? undefined : "8 5"}
                        />
                        {p.point && (
                          <circle
                            cx={p.point[0]}
                            cy={p.point[1]}
                            r={5 / zoom}
                            fill="currentColor"
                          />
                        )}
                      </g>
                    ),
                )}
              {target && (
                <rect
                  x={target[0]}
                  y={target[1]}
                  width={target[2]}
                  height={target[3]}
                  stroke="#ed3be0"
                  strokeWidth="3"
                  fill="none"
                  strokeDasharray="4 4"
                  vectorEffect="non-scaling-stroke"
                />
              )}
            </svg>
          </div>
        )}
        {type === "wipe" && (
          <div className="wipe-line" style={{ left: `${split}%` }}>
            <button
              aria-label="Drag comparison divider"
              tabIndex={-1}
              onPointerDown={(e) => {
                e.stopPropagation();
                wiping.current = true;
                e.currentTarget.setPointerCapture(e.pointerId);
              }}
            >
              ↔
            </button>
          </div>
        )}
        {lens && cursor && zoom === 1 && (
          <div
            className="lens"
            aria-label="Magnified screenshot"
            style={{
              left: `${Math.min(cursor[2] - 70, Math.max(70, cursor[0]))}px`,
              top: `${Math.min(cursor[3] - 70, Math.max(70, cursor[1]))}px`,
              backgroundImage: `url(${type === "side" || (type === "wipe" && (cursor[0] / cursor[2]) * 100 < split) ? expected : actual})`,
              backgroundSize: `${cursor[2] * 4}px auto`,
              backgroundRepeat: "no-repeat",
              backgroundPosition: `${70 - cursor[0] * 4}px ${70 - cursor[1] * 4}px`,
            }}
          />
        )}
      </div>
    );
  }

  return (
    <section className="workspace" aria-label="Screenshot comparison workspace">
      <div className="workspace-tools">
        <div className="segmented">
          {(["wipe", "side", "overlay", "four"] as Mode[]).map((v) => (
            <button
              key={v}
              aria-pressed={mode === v}
              onClick={() => setMode(v)}
            >
              {v === "four" ? `${comparisonModels.length} models` : v}
            </button>
          ))}
        </div>
        <div className="tool-right">
          {predictions.length > 0 && (
            <button
              onClick={() => setShowRegions(!showRegions)}
              aria-pressed={showRegions}
            >
              Regions
            </button>
          )}
          <button onClick={() => setLens(!lens)} aria-pressed={lens}>
            ⊕ Lens
          </button>
          <button
            aria-label="Zoom out"
            onClick={() => setZoom(Math.max(1, zoom - 0.25))}
          >
            −
          </button>
          <span>{Math.round(zoom * 100)}%</span>
          <button
            aria-label="Zoom in"
            onClick={() => setZoom(Math.min(4, zoom + 0.25))}
          >
            +
          </button>
          <button
            onClick={() => {
              setZoom(1);
              setPan([0, 0]);
            }}
          >
            Reset
          </button>
          <button onClick={exportImage}>Save PNG</button>
        </div>
      </div>
      {identical && (
        <p className="comparison-note">
          Identical control · both images are the same.
        </p>
      )}
      <div className="canvas-area">
        {mode === "four" ? (
          <div className="four-grid">
            {comparisonModels.map((m) => (
              <div key={m.id}>
                <div className="image-label" style={{ color: m.color }}>
                  {m.name}
                  {!predictions.some((p) => p.model_id === m.id) &&
                    " · no evidence loaded"}
                </div>
                {view(predictions.filter((p) => p.model_id === m.id))}
              </div>
            ))}
          </div>
        ) : mode === "side" ? (
          <div className="side-grid">
            <div>
              <div className="image-label">Expected</div>
              {view([], "side")}
            </div>
            <div>
              <div className="image-label">Actual + predictions</div>
              {view(predictions)}
            </div>
          </div>
        ) : (
          <>
            <div className="image-label">
              <span>Expected</span>
              <span>
                {size[0]} × {size[1]} · {coordinateLabel}
              </span>
              <span>Actual</span>
            </div>
            {view(predictions, mode)}
          </>
        )}
      </div>
      {mode === "wipe" && (
        <label className="wipe-control">
          More actual{" "}
          <input
            aria-label="Expected actual wipe position"
            type="range"
            min="0"
            max="100"
            value={split}
            aria-valuetext={`${Math.round(split)}% expected, ${100 - Math.round(split)}% actual`}
            onChange={(e) => setSplit(+e.target.value)}
          />{" "}
          More expected
        </label>
      )}
      {mode === "overlay" && (
        <label className="wipe-control">
          Actual{" "}
          <input
            aria-label="Expected image opacity"
            type="range"
            min="0"
            max="100"
            value={alpha}
            onChange={(e) => setAlpha(+e.target.value)}
          />{" "}
          Expected {alpha}%
        </label>
      )}
      <div className="canvas-footer">
        <span>Drag to pan when zoomed · source images remain unchanged</span>
        <span>Dashed = below detector threshold</span>
      </div>
    </section>
  );
}
