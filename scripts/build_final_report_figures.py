"""Build final-report comparisons from saved results, without model/API calls."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MODELS = ("dino", "siglip", "sam2", "fc_siam_diff")
NAMES = ("DINOv2 B", "SigLIP", "SAM2 B", "FC-Siam-diff")
COLORS = ("#2563eb", "#d97706", "#7c3aed", "#0f766e")


def comparisons(rows, output):
    plt.rcParams.update({"font.size": 9, "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7), layout="constrained")
    for ax, key, title in zip(
        axes,
        ("detection_recall", "pointing_all_changed", "description_recall"),
        ("Test 1 detection", "Test 1 pointing", "Test 2 correct text"),
    ):
        values = [row[key] * 100 for row in rows]
        bars = ax.barh(NAMES[::-1], values[::-1], color=COLORS[::-1])
        ax.bar_label(bars, labels=[f"{v:.1f}" for v in values[::-1]], padding=3)
        ax.set(xlim=(0, 115), xlabel="Changed pairs (%)", title=title)
        ax.set_xticks((0, 50, 100))
        ax.spines[["top", "right"]].set_visible(False)
        if ax is not axes[0]:
            ax.tick_params(axis="y", labelleft=False)
    axes[2].axvline(36.4, color="0.35", linestyle="--", linewidth=1)
    axes[2].text(38, 3.55, "Kimi-only 36.4%", fontsize=8)
    fig.savefig(output / "four_model_comparison.pdf")
    plt.close(fig)


def stage_summary(rows, output):
    measures = (
        ("Detection", "detection_recall"),
        ("Pointing", "pointing_all_changed"),
        ("Kimi accepts", "accepted_issue_recall"),
        ("Correct text", "description_recall"),
        ("Text + IoU ≥ .5", "correct_text_and_iou50"),
    )
    fig, ax = plt.subplots(figsize=(7, 3.4), layout="constrained")
    for index, (name, color, row) in enumerate(zip(NAMES, COLORS, rows)):
        positions = [i + (index - 1.5) * 0.19 for i in range(len(measures))]
        values = [row[key] for _, key in measures]
        bars = ax.bar(positions, [(v or 0) * 100 for v in values], width=0.18,
                      color=color, label=name)
        ax.bar_label(bars, labels=["NA" if v is None else f"{v * 100:.0f}"
                                  for v in values], padding=3, fontsize=7)
    ax.set_xticks(range(len(measures)), [label for label, _ in measures])
    ax.set(ylabel="Changed pairs (%)", ylim=(0, 120))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(ncol=4, loc="upper center", fontsize=8)
    fig.savefig(output / "four_model_stages.pdf")
    plt.close(fig)


def metric_table(rows, output):
    measures = (
        ("Test 1 threshold", "threshold"),
        ("Detection precision", "detection_precision"),
        ("Detection recall", "detection_recall"),
        ("Detection F1", "detection_f1"),
        ("Detection accuracy", "detection_accuracy"),
        ("Detection AUROC", "auroc"),
        ("Identical-control specificity", "no_change_specificity"),
        ("Proposal boxes / 3,900", "proposal_box_count"),
        ("Pointing / all changed", "pointing_all_changed"),
        ("Mean IoU / all changed", "mean_iou_all_changed"),
        ("Mean IoU / returned boxes", "mean_iou_returned"),
        ("Thresholded localisation recall at IoU 0.5", "localized_recall_iou50"),
        ("Mapped type macro-F1", "type_macro_f1"),
        ("Kimi acceptance recall", "accepted_issue_recall"),
        ("Official overall accuracy", "description_accuracy"),
        ("Official description recall", "description_recall"),
        ("Correct descriptions / 3,900", "description_correct_count"),
        ("Official no-change specificity", "description_no_change_specificity"),
        ("Final mean IoU / all changed", "final_mean_iou_all_changed"),
        ("Correct text + accepted IoU 0.5", "correct_text_and_iou50"),
    )
    lines = [r"\begin{tabular}{@{}lrrrr@{}}", r"\toprule",
             r"Metric & DINOv2 B & SigLIP & SAM2 B & FC-Siam \\", r"\midrule"]
    for label, key in measures:
        values = []
        for row in rows:
            value = row[key]
            values.append("---" if value is None else str(value)
                          if isinstance(value, int) else f"{value:.4f}")
        lines.append(label + " & " + " & ".join(values) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    (output / "shared_metrics.tex").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )


def qualitative(replay, output):
    catalog = json.loads((replay / "catalog.json").read_text(encoding="utf-8"))
    selected = [
        next(c for c in catalog["cases"] if c["operator"] == op and c["tier"] == "easy")
        for op in ("position", "font_size")
    ]
    fig = plt.figure(figsize=(7.0, 5.7), layout="constrained")
    grid = fig.add_gridspec(4, 2, height_ratios=(1, 0.3, 1.7, 0.3))
    provenance = []
    for row, case in enumerate(selected):
        image_hashes = {}
        for column, field in enumerate(("expected", "actual")):
            path = replay / "images" / Path(case[field]).name
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if path.name != digest + ".png":
                raise ValueError("Replay image differs from its catalog fingerprint")
            image_hashes[field] = digest
            ax = fig.add_subplot(grid[row * 2, column])
            with Image.open(path) as image:
                ax.imshow(image)
            ax.set_title(f"{case['operator'].replace('_', ' ')} · {field}", fontsize=10)
            ax.axis("off")
            view = (64, 20, 640, 220) if case["operator"] == "position" else (380, 100, 910, 700)
            ax.set_xlim(view[0], view[2])
            ax.set_ylim(view[3], view[1])
            x, y, width, height = case["target_box"]
            ax.add_patch(Rectangle((x, y), width, height, fill=False,
                                   edgecolor="black", linestyle="--", linewidth=1))
            if field == "actual":
                for model, color in zip(MODELS, COLORS):
                    box = case["models"][model]["prediction"].get("box")
                    if box is not None:
                        x, y, width, height = box
                        ax.add_patch(Rectangle((x, y), width, height, fill=False,
                                               edgecolor=color, linewidth=1.3))
        outcomes = []
        for model, name in zip(MODELS, NAMES):
            record = case["models"][model]
            if "verification" not in record:
                verdict = "text record unavailable"
            else:
                decision = record["verification"]["decision"]
                correct = record.get("judge", {}).get("is_true_positive", False)
                verdict = f"{decision}, {'correct' if correct else 'incorrect'} text"
            outcomes.append(f"{name}: {verdict}")
        summary = fig.add_subplot(grid[row * 2 + 1, :])
        summary.axis("off")
        summary.text(0, 0.8, "  |  ".join(outcomes[:2]), fontsize=8)
        summary.text(0, 0.2, "  |  ".join(outcomes[2:]), fontsize=8)
        provenance.append({"id": case["id"], "operator": case["operator"],
                           "tier": case["tier"], "images": image_hashes})
    handles = [Patch(color=color, label=name) for color, name in zip(COLORS, NAMES)]
    handles.append(Patch(facecolor="white", edgecolor="black", linestyle="--",
                         label="Target element"))
    fig.legend(handles=handles, loc="outside upper center", ncol=5, fontsize=8)
    fig.savefig(output / "four_model_examples.pdf", bbox_inches="tight")
    plt.close(fig)
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, help="Existing 44-case replay bundle")
    parser.add_argument("--out", type=Path, default=ROOT / "docs/reports/final/figures")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    metrics = ROOT / "docs/results/diffspot/comparison.json"
    rows = json.loads(metrics.read_text(encoding="utf-8"))["models"]
    rows = [next(row for row in rows if row["directory"] == model) for model in MODELS]
    comparisons(rows, args.out)
    stage_summary(rows, args.out)
    metric_table(rows, args.out)
    provenance = {"comparison_sha256": hashlib.sha256(metrics.read_bytes()).hexdigest()}
    if args.replay:
        provenance["examples"] = qualitative(args.replay, args.out)
        provenance["replay_catalog_sha256"] = hashlib.sha256(
            (args.replay / "catalog.json").read_bytes()
        ).hexdigest()
    (args.out / "data/report_figure_provenance.json").parent.mkdir(exist_ok=True)
    (args.out / "data/report_figure_provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print("Built report figures from saved evidence:", args.out)


if __name__ == "__main__":
    main()
