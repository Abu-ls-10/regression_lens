# Constraints, methodological reflections, and prospective improvements

**Regression Lens — report and discussion reference**

**Recorded:** 2026-11-30

This retrospective distinguishes practical constraints, observed limitations,
and improvements proposed with hindsight. It does not modify the completed
experiments, original split, frozen configurations, or evaluation protocol.
The [shared results](../results/diffspot/README.md) and
[research framing](research-framing.md) provide the corresponding evidence.

## 1. Align visual-property coverage before generating the training dataset

### What was done

Design2Code-derived training data and DiffSpot each use 13 mutation operators,
but equal category counts do not imply equivalent taxonomies. The implemented
mapping deliberately retains only exact visual-property correspondences and
explicit property-dependent matches. Of DiffSpot's 3,900 changed pairs, 2,616
have a supported Design2Code type mapping and 1,284 do not. All pairs remain in
detection, localization and description evaluation; only supplementary type
classification is restricted to the mapped subset.

The [versioned taxonomy](../../src/regression_lens/data/diffspot_taxonomy_v1.json)
records these decisions. For example:

| Relationship | Example | Consequence |
|---|---|---|
| Direct or renamed match | `font_size` → `font_size`; `rounded` → `border_radius` | Supports a meaningful closed-set type comparison |
| One benchmark category spans multiple training types | DiffSpot `color` can represent text or background colour | Requires the recorded CSS property; the name alone is insufficient |
| Only part of a category matches | `spacing` may mean margin, padding, or an unsupported gap change | Preserve property-specific distinctions |
| Unsupported visual operation | Text replacement, gradients, justification, and the current DiffSpot border category | No exact training-type equivalence is asserted |
| Training operation lacks a direct benchmark counterpart | Design2Code `width` | Do not force it into an unrelated class |

### Retrospective assessment

A stronger prospective dataset design would establish a **shared visual-property
ontology and coverage plan before mutation generation**. Each supported benchmark
operation would have an explicitly comparable training operation, with documented
target geometry, direction, magnitude and rendering behaviour. Missing operations
could be generated on Design2Code pages without importing DiffSpot screenshots,
reference descriptions or individual benchmark examples into training.

The objective should be semantic alignment rather than an artificial bijection
between 13 labels. Renaming border colour as border width, a gap as margin, or
a gradient as flat background colour would introduce incorrect supervision.
Where necessary, preserve parent categories and subtypes, expand the generated
training taxonomy, or retain an explicit unknown category. A many-to-one or
property-dependent mapping is preferable to a misleading one-to-one mapping.

Expected benefits include broader supervised coverage, more interpretable
operator-level errors, less ambiguity in type evaluation, and clearer target
descriptions for pipeline development. These are proposed benefits, not measured
improvements from a completed taxonomy-alignment experiment.

### Effect on the VLM: direct labels versus visual evidence

The completed Kimi runner did **not** send the detector's predicted CSS type,
mutation labels, sample IDs or ground-truth descriptions to Kimi. It supplied
the two page overviews and aligned crops. Taxonomy mismatch therefore cannot be
identified as direct confusion caused by conflicting labels in the VLM prompt.

An indirect effect is plausible: unsupported training operations may affect
detector sensitivity or proposal geometry, changing the visual evidence Kimi
receives. The DINO detector's recall is 91.25% on mapped changed pairs and 85.44%
on unmapped pairs. That difference is descriptive; operator difficulty and
other factors prevent attributing it solely to taxonomy coverage.

The existing mismatch also creates a meaningful transfer test: the model must
respond to visual operations outside its exact training labels. Future work
should distinguish performance on known operations from generalization to
unseen ones. Alignment should not erase that distinction or make the benchmark
appear more comprehensive than it is.

## 2. Reserve a development stage for VLM integration

### What was done

The completed Design2Code split contains 390 training and 69 validation source
pages, with 25 exclusions. Encoder/head checkpoints and thresholds were selected
using this internal validation set. The shared Kimi integration was frozen for
external evaluation; a dedicated, disjoint development partition for systematically
comparing prompts, crops and verification policies was not established.

### Proposed 80/10/10 design

For a new experiment round, an approximately 80/10/10 split could separate
learning, base-model selection, and integration development:

| Partition | Permitted use | Freeze point |
|---|---|---|
| 80%: detector training | Train encoder/head parameters; construct any fixed demonstration bank from permitted training examples | Before base-model selection |
| 10%: detector validation | Select checkpoint, training settings and detection threshold | Freeze the base detector before integration development |
| 10%: pipeline development | Compare VLM prompts, crop context, output contracts, reasoning settings and detection/description policies using the frozen detector | Freeze the complete pipeline before external evaluation |
| DiffSpot: external evaluation | Evaluate the frozen pipeline and report all required cases | No tuning or configuration selection on benchmark outcomes |

For the existing 459 eligible source pages, 367/46/46 pages would be one
approximate allocation. It is illustrative, not a new committed split. All
mutations, controls and browser variants from a source page must remain together;
screenshots derived from one page must not cross development boundaries.

The final 10% is **pipeline development data, not an untouched internal test
set**. Prompt and integration selection consume that partition. If a separate
unbiased internal pipeline estimate is required, another held-out partition or
a properly designed nested evaluation is needed. Smaller partitions also make
selection noisier; page diversity, operator coverage and learning-curve evidence
should guide the allocation rather than treating 80/10/10 as universally optimal.

This design would make pipeline selection more deliberate, but it would not
guarantee better results. Applying it now would require new page manifests and
appropriately retrained models, because some proposed development pages may
already have contributed to the completed detector training. Existing checkpoints
cannot be relabelled as if trained under a new split.

### What should be developed in that stage

Here, VLM tuning means **integration and inference configuration**, not training
Kimi's weights. A bounded, recorded experiment plan could compare:

- Precise instructions for identifying the affected element, visual property
  and direction, with an explicit uncertainty option.
- Tight versus wider-context crops, image ordering and fixed image budgets.
- VLM verification versus detector-controlled detection with uncertain descriptions.
- Thinking enabled versus disabled, where the serving endpoint supports both.
- Structured response validation and consistent treatment of incomplete answers.

Development should measure correct descriptions, partial descriptions,
hallucinations, detection retention, joint localization success, latency and
cost. The available evidence shows why acceptance alone is insufficient: among
2,104 DINO proposals accepted by Kimi, 1,211 descriptions were correct, 411
partial and 482 missed the recorded change.

Ground truth may be used to evaluate development outputs, but current-pair
mutation labels, oracle crops or expected answers must not be supplied during
inference. Demonstrations, if introduced, should come from a separately permitted
bank and should be fixed before final evaluation. Any generated reference
descriptions also require a documented quality-control procedure.

Aligning the source dataset with a published benchmark taxonomy is a legitimate
benchmark-aware design decision when disclosed. Adapting categories or prompts
after inspecting DiffSpot failures is a new exploratory round; it cannot be
presented as the original untouched evaluation.

## 3. Remote judge throughput constrained the experiment schedule

### Operational experience

The team reports that remote description judging took longer in practice than
local GPU training and testing. This is an operational observation, not an
instrumented timing comparison: the curated result bundle does not establish a
complete wall-clock breakdown across these stages.

The judge is the open-weight gpt-oss-120b model, accessed through OpenRouter
using authenticated **HTTPS** API requests. Open-weight availability does not
require API access. Remote inference was a practical infrastructure choice;
hosting a model of that scale locally was impractical within the available
single-GPU lab setup. Local or institutionally hosted serving would be a
different deployment option, not a different scoring definition.

The expensive stage is generating the judge labels. Subsequent metric aggregation
and consistency checks run locally and do not require another model call.
Remote generation can be affected by provider throughput, queues, network
round trips, per-request reasoning, concurrency limits and retries. The current
records do not isolate the contribution of each factor, so the delay should not
be attributed to HTTP transport or open-weight licensing alone.

### What could have been planned better

The judge should have been treated as a first-class experimental dependency
when estimating the schedule and budget. A small throughput pilot could record
per-stage elapsed time, token usage, retry counts, provider identity and effective
completed requests per minute. Full-run estimates should include both Kimi
generation and judging, along with contingency time for failed requests.

Resumable per-pair outputs, bounded concurrency, spending stops and cached judge
labels already reduced repeated work. Future rounds should additionally bind
resume state to the complete inference configuration, preserve failed-call costs
where available, and evaluate batch or dedicated serving options only if they
preserve the intended model and scoring contract. A cheaper judge can be studied
as a supplementary sensitivity analysis, but should not silently replace the
official judge in the primary benchmark result.

## 4. Reasoning configuration reflected cost and deployment constraints

### Recorded decision

The shared Test 2 configuration uses Kimi K2.5 with thinking disabled. The project discussion
identifies API cost control as a motivation; the team's earlier mapping document
also records serving/provider considerations. Both should be reported as
practical design constraints, without assuming that a named provider supports
every reasoning configuration or that a request flag proves it was honoured.

| Component | Completed-run setting | Relevant constraint |
|---|---|---|
| Kimi verifier/describer | Thinking disabled; temperature 0; 16,384 maximum output tokens; Amazon Bedrock | Keep the shared integration operationally affordable and consistent across tracks |
| Official judge | gpt-oss-120b; high reasoning effort | Preserve the official scoring configuration despite remote latency |

Disabling Kimi reasoning did **not** mean all reasoning was disabled: the judge
retained high reasoning effort. The settings and actual provider/token records
should remain separate for these two models.

For the completed full DINO run, recorded Kimi cost was $8.8998 and judge cost
was approximately $1.1429, totaling $10.0427 excluding pilots. These are observed
costs for the selected setup, not estimates of what thinking-enabled inference
would have cost. No paired on/off trial established a cost saving or accuracy
effect attributable specifically to the reasoning switch.

### Implication for interpretation

Thinking disabled is a plausible explanation for some verification or description
errors, but it has not been isolated from prompt, crop, provider and task effects.
The exact reasoning configuration behind the paper's published Kimi baseline
also remains unconfirmed. It is therefore inappropriate either to attribute the
score gap to detector guidance or to claim that reasoning would close it.

A prospective comparison should hold checkpoint, proposals, inputs, prompt,
judge and provider constant while changing only reasoning mode. The endpoint
must demonstrably honour both modes; otherwise a provider change introduces
another factor. Include cost, latency and hallucinations alongside accuracy.
Any such experiment now belongs to an explicitly identified follow-up round.

## 5. Synthesis for the final report

These constraints motivate a more complete experimental design rather than
invalidating the completed work. The original study provides reproducible
results under a documented configuration and identifies the boundary between
visual sensitivity and reliable issue reporting. Its limitations show where
additional supervision, pipeline development and infrastructure planning are
needed before stronger claims can be made.

Suggested discussion wording:

> The study highlights two methodological requirements for detector-guided
> visual regression reporting. First, training-data coverage should be aligned
> with the intended visual-property space while preserving an explicit distinction
> between supported and unseen operations. Second, integration of a visual
> detector with a language model requires its own development stage: strong
> detector validation does not determine an effective verification policy,
> visual context or explanation protocol. Resource constraints further affected
> deployment, with remote official judging limiting throughput and a non-thinking
> Kimi configuration selected within the available API budget. These factors were
> recorded rather than optimized on the external benchmark. Future studies should
> reserve disjoint pipeline-development data and assess accuracy, localization,
> hallucinations, latency and cost jointly under controlled inference settings.

## Status and evidence references

- This document records reflections and proposed improvements; it is not an ADR
  approving taxonomy regeneration, new partitions, reasoning changes or retraining.
- The completed 390/69 split and frozen results remain authoritative. Any adopted
  split or label change requires a new version and the project's ADR procedure.
- [Taxonomy and benchmark workflow](../guides/diffspot-benchmark.md).
- [Original split and evaluation protocol](../design/experiment-protocol.md).
- [Shared four-track results and comparability](../results/diffspot/README.md).
- [DINO text, cost and component evidence](../results/diffspot/dino/README.md).
- [Kimi run settings and usage](../results/diffspot/dino/kimi_run.json).
- [Judge metadata](../results/diffspot/dino/judge-metadata.json) and
  [recorded judge-provider/cost summary](../results/diffspot/dino/text_quality.json).
- [Original FC-Siam mapping and serving notes](../models/fc_siam_diff/diffspot-mapping.md).
