# Regression Lens: From Visual Change Detection to Grounded Webpage Issue Reporting

**Research framing and report-writing reference**

**Updated:** 2026-11-30

**Status:** Evidence-based positioning of completed work; proposed extensions are identified separately.

## Executive positioning

Regression Lens investigates the transition from identifying visual changes to
producing actionable webpage issue reports. It combines controlled data
generation, learned paired-image detection, spatial localization, and
vision-language verification and explanation within a modular experimental
framework. Its central contribution is a systematic account of how these
capabilities interact, transfer across datasets, and fail at different stages.

The project addresses a practical limitation of screenshot testing: a pixel
difference is neither a complete defect report nor evidence that an interface
violates its intended design. A useful system must distinguish relevant changes
from rendering variation, identify their location, and explain the observable
issue without inventing unsupported details. Regression Lens treats these as
separate, measurable responsibilities rather than relying on one aggregate score.

**Recommended central claim:**

> We develop and evaluate a modular framework for webpage visual regression
> analysis that separates nuisance-aware detection, spatial localization, and
> natural-language explanation. Controlled supervision ablations and frozen
> external evaluation reveal where learned visual representations transfer
> effectively and where verification and explanation constrain end-to-end utility.

This positions the work as a substantive **empirical and systems contribution**:
an implemented research artifact, controlled experiments, external evaluation,
and evidence connecting architectural decisions to practical reporting failures.
It does not require a claim that a new backbone was invented or that the system
exceeds the best published description benchmark result.

## Paper-ready abstract

Visual regression analysis requires more than identifying differences between
screenshots: useful issue reports must distinguish regressions from benign
rendering variation, localize affected regions, and describe observable changes
accurately. We present Regression Lens, a modular framework for investigating
these requirements through paired-image visual detectors and a shared
vision-language verification and description stage. Using Design2Code-derived
webpage pairs, we preserve source-page-disjoint partitions and explicitly
separate intentional mutations, benign browser variation, and identical controls.
Our DINO investigation compares training-free feature distances with frozen
backbones equipped with learned spatial heads, including matched ablations of
benign supervision across DINOv2 and DINOv3. For DINOv2, regression-versus-benign
validation AUROC increases from 0.0819 with training-free distances to
0.9485 ± 0.0092 with benign-supervised heads, while removing benign supervision
yields 0.4663 ± 0.0027 across three seeds. We then evaluate a selected DINOv2
configuration on all 4,400 DiffSpot pairs using a frozen validation threshold.
The detector achieves 89.33% change recall and 95.36% pointing accuracy. Its
integration with Kimi K2.5 achieves 38.89% overall accuracy under official
DiffSpot description scoring, while only 4.85% of changed pairs receive both a
correct description and an accepted box with IoU of at least 0.5. Independent
component analysis identifies a substantial gap between change sensitivity,
element-level localization, and explanation reliability. These findings support
explicit evaluation of detection and explanation as distinct responsibilities
when developing practical visual regression systems.

*Writing note:* ± values above are sample standard deviations across training
seeds, not confidence intervals. The abstract emphasizes the individually verified
DINO contribution; the final group abstract can incorporate the other completed
tracks once their evidence and attribution are consolidated.

## Research questions

| Question | Experimental approach | Evidence status |
|---|---|---|
| RQ1. Do pretrained patch representations distinguish regressions from benign browser variation without task-specific learning? | Training-free DINOv2/v3 feature-distance baselines with regression, benign and no-change controls | Completed on Design2Code |
| RQ2. How does explicit benign supervision affect paired-image discrimination? | Matched B/C spatial-head experiments, frozen backbones, three seeds, unchanged page split and update budget | Completed on Design2Code |
| RQ3. How do detection and localization transfer to an external webpage-change dataset? | Freeze a Design2Code-selected configuration and threshold; evaluate the entire DiffSpot release | All four tracks reported; DINO full scoring and FC-Siam Test 1 independently reproduced |
| RQ4. Does VLM verification preserve useful detections and produce accurate, localized explanations? | Shared Kimi input/prompt settings; independent detection, acceptance, geometry, text and joint metrics | Current DINO integration completed; causal comparison of alternative integration policies remains proposed |

These questions distinguish experimental findings from architectural hypotheses.
For example, current results quantify which DINO-positive pairs Kimi rejects;
they do not establish why those rejections occur or prove that another prompt
would recover them.

## Contribution statements

### 1. A reproducible experimental framework for nuisance-aware webpage comparison

The project organizes visual regression analysis around explicit data and
evaluation contracts. Design2Code-derived mutations provide controlled visual
changes; benign browser variation is generated separately; identical controls
provide a distinct negative condition. All derivatives of a webpage remain in
one partition. The committed split contains 390 training and 69 validation pages,
with 25 exclusions and 1,033 validation pairs.

This structure enables targeted investigation of learned invariance to rendering
variation rather than treating every pixel change as a defect. Explicit labels,
source identity, rendering provenance, and frozen thresholds make the resulting
comparisons inspectable and reproducible. These are methodological strengths;
they should not be described as unprecedented data-management techniques.

### 2. Controlled evidence about representation adaptation and negative supervision

The DINO study separates pretrained representation sensitivity from downstream
learning. Experiment A uses training-free feature distances. Experiment B trains
a compact spatial head over a frozen backbone with regression, benign and
no-change examples. Experiment C removes benign examples while retaining
no-change negatives and matching the positive stream and training update budget.

Across both backbones, benign supervision materially improves discrimination
under the reported Design2Code conditions. DINOv2 B achieves 0.9485 AUROC versus
0.4663 for C; DINOv3 B achieves 0.9145 versus 0.4609 for C. The experiment
therefore identifies a concrete limitation of relying on unchanged controls
alone when the intended application must tolerate benign rendering differences.

The completed study comprises six DINO configurations, twelve trained head runs
across three seeds, and 36 saved checkpoint evaluations. The seed variability,
selection rule and original v1 crop limitations remain explicit. This is a
controlled study within a bounded recipe, not an exhaustive hyperparameter search
or proof that one backbone is inherently superior.

### 3. External evaluation of detector-guided visual issue reporting

Regression Lens connects learned visual detectors to a shared Kimi K2.5
verification and explanation stage. The team implements four detector families:
DINO, CLIP/UIClip/SigLIP, ConvNeXt/SAM2, and FC-Siam-diff. Model configurations
are selected on Design2Code and evaluated on DiffSpot without external-dataset
training or threshold tuning under ADR 0007.

The implementation distinguishes base-model detection/localization (Test 1)
from detector-guided verification and descriptions (Test 2). Kimi receives page
overviews and aligned crops but no mutation labels or ground-truth boxes. It can
retain or reject a proposal, but cannot modify its coordinates. The common VLM
stage enables comparison of complete detector-guided pipelines while preserving
each family's original inference recipe.

Completed DiffSpot reports are available for all four tracks. DINO full scoring
and FC-Siam Test 1 were independently reproduced locally. The other peer
results retain their reported verification status; missing raw judge artifacts
limit independent Test 2 rescoring. See the [shared comparison](results/diffspot/README.md).

### 4. An auditable analysis of detection–localization–explanation failure

The evaluation distinguishes binary detection, proposal geometry, VLM
acceptance, semantic description correctness, hallucinations, retained-box
coverage, and joint description/localization success. This makes it possible to
identify capability gaps hidden by either a detector score or a language-only
aggregate. The joint measure is a project evaluation choice, not a claim of
inventing a previously unknown metric.

The DINO case demonstrates why this decomposition matters. Strong pointing
coexists with modest element-box overlap, and a substantial fraction of detected
changes receives no accepted explanation. The analysis further shows that
correct mutation descriptions can coexist with hallucinated additional claims
under the official reduction. A useful reporting system must therefore measure
more than whether some correct information appears in its answer.

## Evidence supporting the research narrative

| Finding | Verified measurement | Supported interpretation |
|---|---|---|
| Benign supervision changes internal discrimination substantially | DINOv2 B/C AUROC: 0.9485/0.4663; DINOv3 B/C: 0.9145/0.4609 | Negative-example composition matters under the controlled recipe |
| Visual detection transfers to the external task | DINO detects 3,484/3,900 changes using its frozen Design2Code threshold | Substantial external change sensitivity without DiffSpot retraining |
| Spatial evidence is usually concentrated inside the target | 95.36% proposal pointing; mean IoU 0.2184 | Finding the affected element and covering its extent are distinct capabilities |
| Verification suppresses many DINO-positive reports | 1,528 changed pairs exceed the DINO threshold but are rejected/unsure by Kimi | Detection and explanation uncertainty should be analyzed separately |
| Acceptance does not imply an accurate explanation | Among 2,104 accepted changes: 1,211 correct, 411 partial, 482 missed | Verification and description quality require independent evaluation |
| Correctness alone does not imply a fully reliable report | 922 accepted descriptions contain hallucinated claims; these can overlap correct verdicts | Explicit unsupported-claim analysis adds information beyond official recall |
| End-to-end requirements remain demanding | Correct text and accepted box IoU >= 0.5: 189/3,900, or 4.85% | Component strength does not directly translate into complete report quality |

The 1,528 rejections cannot be interpreted as 1,528 recoverable correct
descriptions. Their causes and recoverability require additional experiments.
The stages are also not a strictly nested funnel: the shared runner sends every
non-null box to Kimi, and Kimi correctly describes 92 below-threshold changes.

## Positioning relative to prior work

Prior research already investigates region-based screenshot comparison,
suppression of irrelevant visual differences, and natural-language descriptions
of UI changes. ReBDiff studies essential differences through region matching;
WUICC-bench studies web-UI image change captioning; DiffSpot evaluates fine-grained
visual difference descriptions with controlled mutations and no-diff examples.

Regression Lens should be positioned as a specific investigation at the
intersection of **nuisance-aware detector adaptation, external transfer, and
modular visual-language reporting**. Its strongest originality lies in the
particular controlled comparison, implemented system, and evidence linking
component decisions to practical reporting outcomes. Establishing a worldwide
priority claim for an architectural technique would require a broader review.

DiffSpot's standard protocol evaluates VLMs with its supplied prompts and full
image pairs. Regression Lens uses the official scoring procedure on a custom
detector-guided protocol. The distinction is essential: the DINO pipeline's
38.89% overall accuracy is a valid result under that scorer, but does not prove
that detector guidance improves the published Kimi result. Prompt, visual input,
reasoning mode and serving conditions are not isolated in that comparison.

The team's frozen Kimi configuration disables thinking. The exact reasoning
setting of the published Kimi baseline has not been established here. This is
a possible explanatory factor, not a demonstrated cause of the score gap.

### Related work to cite

1. Tanno et al. (2020), [Region-based Detection of Essential Differences in Image-based Visual Regression Testing](https://doi.org/10.2197/ipsjjip.28.268).
2. Licheng Zhang et al. (2026), [Beyond Pixel Diffs: Benchmarking Image Change Captioning for Web UI Visual Regression Testing](https://arxiv.org/abs/2607.01728).
3. Linhao Zhang et al. (2026), [DiffSpot: Can VLMs Spot Fine-Grained Visual Differences in Web Interfaces?](https://arxiv.org/abs/2605.29615).

These references establish relevant context, not an exhaustive novelty search.
Method sections must additionally cite the upstream model/backbone papers and
attribute reused architectures, checkpoints and evaluation code.

## Constraints and lessons learned

The [limitations and retrospective](limitations-and-retrospective.md) provides
report-ready discussion of taxonomy coverage, a proposed disjoint VLM-integration
development stage, remote judge throughput and the non-thinking Kimi configuration.
It separates observed constraints from untested explanations and preserves the
completed split and benchmark protocol.

## Distinguishing completed contributions from future hypotheses

| Status | Appropriate statement |
|---|---|
| Completed | We implemented a modular detector–VLM pipeline and evaluated distinct reporting capabilities. |
| Completed | Matched DINO experiments establish a substantial benign-supervision effect on internal validation. |
| Completed | A frozen DINOv2 B configuration was evaluated on all 4,400 external pairs and its scorer outputs reproduced exactly locally. |
| Completed analysis | Saved outputs quantify disagreement between detector decisions and VLM verification, without new API calls. |
| Proposed | Separating detection authority from explanation uncertainty may retain useful detections without requiring confident descriptions. |
| Proposed | Thinking-enabled inference may change verification or description quality. |
| Proposed | Detector-guided pixel or element refinement may improve box extent. |
| Not established | The proposed extensions improve external description or joint-success scores. |
| Not established | Regression Lens is the first detector–VLM UI comparison system or exceeds state of the art. |

The current architectural comparison supports questions about where decision
authority should reside; it does not constitute a completed comparison of
alternative decision policies. Retaining more existing detector outputs restores
detector coverage, but is not by itself a new detection algorithm.

## Recommended final report structure

1. **Introduction:** motivate actionable issue reporting; introduce the distinction
   between visible change, nuisance variation and a complete regression report.
2. **Related work:** visual regression testing, representation adaptation,
   visual change captioning and VLM-based comparison; state the specific gap
   investigated rather than asserting the field has no relevant solutions.
3. **Data and task:** mutation generation, labels, browser controls, page-level
   split, exclusions, weak localization targets and external dataset roles.
4. **Methods:** describe each detector family, original contributions versus
   reused components, full-page inference, box extraction, and the shared Kimi
   protocol. Describe the DINO B/C ablation precisely.
5. **Experimental design:** research questions, controls, seeds, checkpoint and
   threshold selection, frozen configurations, judge settings and reproducibility.
6. **Results:** present internal representation/supervision experiments, external
   Test 1 and Test 2, then independent and joint capability measures.
7. **Analysis:** explain threshold transfer, target-box mismatch, detector/VLM
   disagreement, partial descriptions, hallucinations and operator difficulty.
8. **Limitations:** identify what each dataset can establish, inference-protocol
   differences, single external checkpoints, judge dependence and incomplete runs.
9. **Conclusion:** articulate what the experiments establish about constructing
   reliable visual issue reports and which architectural questions remain open.

### Suggested assets

- [DINO experiment design and A/B/C results](results/dino/trained-validation-results.md).
- [External component-analysis figure](results/diffspot/dino/results.png).
- [Complete Test 1/Test 2 report and tables](results/diffspot/dino/README.md).
- [Independent text and disagreement counts](results/diffspot/dino/text_quality.json).
- [Scoring verification](results/diffspot/dino/verification.json) and
  [peer configuration comparison](results/diffspot/dino/peer_provenance.json).

Use separate visuals for the data/split design, the model pipeline, and the
component metrics. Every chart should name its denominator and distinguish
internal validation from external evaluation.

## Individual contribution and attribution

For Abu's individual account, emphasize the DINOv2/v3 dataset-fit investigation,
frozen spatial-head implementation and benign-data ablation, full-page inference,
box extraction, external adapter, evaluation verification and component-level
analysis. Attribute the other detector tracks to their respective owners and
credit Dev's shared Kimi/judge runners. Describe shared dataset work according
to the actual team contribution record; do not imply sole authorship of group
assets or upstream methods.

Suggested individual contribution wording:

> My contribution investigated the suitability of pretrained DINO representations
> for webpage visual regression analysis, implemented frozen-backbone spatial
> heads, and isolated the effect of benign supervision through matched experiments.
> I extended the selected detector to full-page external evaluation and analyzed
> how its spatial evidence interacts with a shared VLM verification and explanation
> stage. This work provides both a functioning component of the team system and
> a reproducible empirical account of its generalization and reporting limitations.

## Claim discipline and scope

Strong framing should emphasize demonstrated technical depth: explicit controls,
matched supervision ablations, source-page separation, external transfer, modular
integration, fixed inference policies and independently reproduced scoring. These
provide substance without unsupported adjectives or inflated priority claims.

- Use **“nuisance-aware”** to describe the training problem; do not claim DiffSpot
  establishes browser-noise robustness, because its negative controls are identical.
- Use **“visible regression/change under our label definition”** rather than claiming
  screenshots establish developer intent, business severity or all real-world bugs.
- Use **“validation-selected”** for Design2Code comparisons. There is no independent
  internal test split; three-seed SD is not an uncertainty interval for all webpages.
- Keep the original v1 results separate from corrected crop manifests and targets.
- Distinguish pointing from box quality and changed-pixel targets from element boxes.
- Report all-changed and conditional localization with their respective coverage.
- Treat official judge correctness and hallucination counts as separate dimensions.
- Describe peer results as their reported outputs unless independently rescored.
- Record the user's confirmation that all teammates used the same DiffSpot v1 ZIP.
  Prepared-manifest hash differences remain a provenance detail to explain, not
  evidence by themselves that the benchmark corpus differs.
- Preserve ADR 0007. Changes developed after observing DiffSpot findings belong to
  a separately declared exploratory round; they do not replace the original result.

**Recommended concluding statement:**

> Regression Lens demonstrates that reliable visual regression reporting requires
> evaluating visual sensitivity, localization, and explanation as distinct but
> interacting capabilities. Our experiments establish the importance of benign
> supervision within the studied setting and show that strong external detection
> and pointing can coexist with substantial explanation and box-extent failures.
> The resulting framework and analysis provide an empirical basis for designing
> systems that preserve useful visual evidence while expressing uncertainty in
> their natural-language reports.
