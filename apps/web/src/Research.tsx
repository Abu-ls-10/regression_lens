import { ExternalLink, FileText, Info } from "lucide-react";
import { Button } from "./Button";
import { Metrics } from "./Metrics";
import { models } from "./types";
import benchmark from "./benchmark.json";
export function Research() {
  return (
    <div className="page research">
      <header className="research-intro">
        <h1>Beyond pixel differences.</h1>
        <p className="research-lead">
          A useful visual test tells a developer whether something broke, where
          to look, and what changed. We built and evaluated those three steps as
          one webpage inspection pipeline.
        </p>
        <div className="research-actions">
          <Button asChild variant="secondary">
            <a
              href="https://github.com/realdevvora/csc490-project/blob/main/docs/reports/final/Regression_Lens_Final_Report.pdf"
              target="_blank"
              rel="noopener noreferrer"
            >
              <FileText size={16} aria-hidden="true" />
              Read the final report (PDF)
              <ExternalLink size={14} aria-hidden="true" />
            </a>
          </Button>
        </div>
      </header>
      <div className="research-columns">
        <section>
          <h2>What counts as a bug?</h2>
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
          <h2>What we built</h2>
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
      <section className="research-contribution">
        <h2>What this project contributes</h2>
        <div className="guide-grid">
          <article>
            <h3>Training examples with realistic noise</h3>
            <p>
              We paired intentional CSS edits with browser-rendering variations.
              In the DINO experiments, removing benign examples from training
              dropped regression-versus-benign AUROC from 94.85% to 46.63% for
              DINOv2.
            </p>
          </article>
          <article>
            <h3>A shared test for four vision pipelines</h3>
            <p>
              Each pipeline produced spatial evidence for the same screenshot
              pairs. We selected configurations on Design2Code and used DiffSpot
              to test transfer to unfamiliar pages and edit types.
            </p>
          </article>
          <article>
            <h3>An audit of model explanations</h3>
            <p>
              We measured the detector, box quality, and Kimi descriptions
              separately. This shows where a pipeline loses useful evidence as
              it goes from finding a change to explaining it.
            </p>
          </article>
        </div>
      </section>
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
                      "A shared network compares the two screenshots pixel by pixel. It pools the strongest evidence into a region and votes on the most likely change type.",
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
