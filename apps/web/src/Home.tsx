import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  Crosshair,
  Layers,
  ScanLine,
} from "lucide-react";
import { Button } from "./Button";
import { models, percent } from "./types";
import benchmark from "./benchmark.json";

const examples = {
  regression: {
    label: "Layout regression",
    title: "The payment button moves out of line.",
    explanation:
      "A CSS change shifts the button away from its form. The useful report names the element and describes how it moved.",
  },
  browser: {
    label: "Browser variation",
    title: "The text looks slightly different.",
    explanation:
      "Browsers can draw the same text with different edges. The form and its controls still occupy the same places.",
  },
} as const;

function ChangeExhibit() {
  const [example, setExample] = useState<keyof typeof examples>("regression");
  const detail = examples[example];
  return (
    <section className="change-exhibit" aria-labelledby="exhibit-title">
      <div className="specimen-header">
        <h2 id="exhibit-title">
          <Crosshair size={17} /> What should a visual test flag?
        </h2>
        <span>Illustrated examples</span>
      </div>
      <div className="exhibit-switch" aria-label="Illustrated example">
        {Object.entries(examples).map(([key, item]) => (
          <button
            key={key}
            type="button"
            aria-pressed={example === key}
            onClick={() => setExample(key as keyof typeof examples)}
          >
            {item.label}
          </button>
        ))}
      </div>
      <div className="specimen-pair" aria-hidden="true">
        {["Expected", "Actual"].map((label) => (
          <div key={label} className="specimen">
            <div className="specimen-chrome">
              <i />
              <i />
              <i />
              <span>{label}</span>
            </div>
            <div
              className={`specimen-page ${label === "Actual" ? example : ""}`}
            >
              <span className="specimen-store">FORMA / STORE</span>
              <strong>Checkout</strong>
              <span className="specimen-field">Delivery address</span>
              <span className="specimen-field">Payment details</span>
              <span className="specimen-pay">
                Pay now <ArrowRight size={11} />
              </span>
            </div>
          </div>
        ))}
      </div>
      <div className="specimen-caption" aria-live="polite">
        <strong>{detail.title}</strong>
        <p>{detail.explanation}</p>
      </div>
    </section>
  );
}

export function Home({ navigate }: { navigate: (page: string) => void }) {
  const dino = benchmark.models.find((model) => model.directory === "dino")!;
  const fcSiam = benchmark.models.find(
    (model) => model.directory === "fc_siam_diff",
  )!;
  return (
    <>
      <section className="welcome">
        <div className="welcome-copy">
          <p className="eyebrow">University of Toronto · CSC490 capstone</p>
          <h1>
            See the change. <em>Question the pixels.</em>
          </h1>
          <p className="welcome-lead">
            Regression Lens compares the webpage you expected with the one that
            rendered. Our goal is to find visual bugs, show where they occurred,
            and explain them in plain language.
          </p>
          <div className="welcome-actions">
            <Button onClick={() => navigate("playground")}>
              Open playground <ArrowUpRight size={17} />
            </Button>
            <Button variant="secondary" onClick={() => navigate("explorer")}>
              Explore benchmark <ArrowRight size={16} />
            </Button>
          </div>
        </div>
        <ChangeExhibit />
      </section>
      <section
        className="field-guide section"
        aria-labelledby="field-guide-title"
      >
        <div className="section-heading">
          <h2 id="field-guide-title">From screenshot pair to bug report</h2>
          <p>
            We trained with both intentional CSS edits and ordinary browser
            variation, then compared four pipelines on a separate webpage
            benchmark.
          </p>
        </div>
        <div className="guide-grid">
          <article>
            <ScanLine />
            <h3>Detect</h3>
            <p>
              Compare the expected and rendered UI. Each model gives a score for
              whether a meaningful change occurred.
            </p>
          </article>
          <article>
            <Crosshair />
            <h3>Locate</h3>
            <p>
              Inspect the proposed box or point on the original image. The
              benchmark checks these against annotated webpage elements.
            </p>
          </article>
          <article>
            <Layers />
            <h3>Explain</h3>
            <p>
              Kimi examines the two screenshots and crops around the proposal,
              then describes the visible change if it accepts the region.
            </p>
          </article>
        </div>
      </section>
      <section className="section finding-story">
        <div>
          <h2>Different models lead on different tasks.</h2>
          <p>
            Across 3,900 changed DiffSpot pairs, DINOv2 B most often pointed
            inside the edited element. FC-Siam-diff with Kimi earned the most
            credit for describing the change among our four pipelines.
          </p>
          <Button variant="secondary" onClick={() => navigate("research")}>
            How we tested it <ArrowRight size={16} />
          </Button>
        </div>
        <div className="finding-values">
          <div>
            <strong>{percent(dino.pointing_all_changed)}</strong>
            <span>DINO points inside the target</span>
          </div>
          <div>
            <strong className="fc-siam-stat">
              {percent(fcSiam.description_recall)}
            </strong>
            <span>FC-Siam-diff + Kimi descriptions credited</span>
          </div>
        </div>
      </section>
      <section className="section team-section" aria-labelledby="team-title">
        <h2 id="team-title">Four approaches, one shared evaluation</h2>
        <div className="team-grid">
          {models.map((model) => (
            <article
              key={model.id}
              style={{ "--model-color": model.color } as React.CSSProperties}
            >
              <span className="model-dot" />
              <h3>{model.name}</h3>
              <p>{model.kind}</p>
              <span>{model.owner}</span>
            </article>
          ))}
        </div>
        <Button variant="secondary" onClick={() => navigate("research")}>
          Meet the models <ArrowRight size={16} />
        </Button>
      </section>
    </>
  );
}
