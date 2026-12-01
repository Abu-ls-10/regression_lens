"""Draw the architecture shared by all four team detectors, for the group poster.

FC-Siam-diff, CLIP/UIClip/SigLIP, ConvNeXt/SAM2 and DINOv2/v3 are all Siamese:
both screenshots are cut into aligned tiles, one backbone with shared weights
encodes both, features are compared location by location, and a trained head
(FC-Siam: a decoder) turns the comparison into a score, a location and, for the
CLIP family and FC-Siam, a type. Boxes carry titles only; model-specific parts
(which backbone, frozen or fine-tuned, tile size) are left to the comparison
table and the text next to it.

Sized for a quarter-width poster column (2.5 x 2.26 in). Writes a 600 dpi PNG with
a white background to docs/figures/poster/shared_architecture.png.

    python scripts/plot_poster_shared_architecture.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

# Same palette as scripts/plot_uiclip_findings.py and the earlier poster figures
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
BLUE_DARK = "#1c5cab"
AXIS, INK, INK_2, MUTED = "#c3c2b7", "#0b0b0b", "#52514e", "#898781"
BLUE_TINT, AQUA_TINT, ORANGE_TINT, GREY_TINT = "#e3eefb", "#ddf3ea", "#fde6dc", "#efeee9"

OUT = Path("docs/figures/poster/shared_architecture.png")
WIDTH_IN, HEIGHT_IN = 2.5, 2.26
HEAD = 7.0  # font size in points at print size


def box(ax, x, y, w, h, heading, fill=GREY_TINT, edge=AXIS):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.6",
                                facecolor=fill, edgecolor=edge, linewidth=0.8))
    ax.text(x + w / 2, y + h / 2, heading, ha="center", va="center", fontsize=HEAD,
            fontweight="bold", color=INK)


def arrow(ax, start, end, color=INK_2, rad=0.0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=6, color=color,
                                 linewidth=0.8, connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=0, shrinkB=0))


def page(ax, x, y, w, h, changed=False):
    """A tiny screenshot with a tile grid; the changed one has a moved, recoloured card."""

    ax.add_patch(Rectangle((x, y), w, h, facecolor="white", edgecolor=AXIS, linewidth=0.7))
    ax.add_patch(Rectangle((x + 0.07 * w, y + 0.78 * h), 0.86 * w, 0.12 * h, facecolor=BLUE_DARK, lw=0))
    for i in range(3):
        ax.add_patch(Rectangle((x + 0.09 * w, y + (0.6 - 0.12 * i) * h), (0.5 - 0.08 * i) * w,
                               0.05 * h, facecolor=AXIS, lw=0))
    ax.add_patch(Rectangle((x + (0.6 if changed else 0.55) * w, y + 0.1 * h), 0.33 * w, 0.3 * h,
                           facecolor=ORANGE if changed else BLUE, lw=0, alpha=0.85))
    for c in (1, 2):
        ax.plot([x + c * w / 3] * 2, [y, y + h], color=MUTED, lw=0.4, ls=(0, (1.5, 1.5)))
    ax.plot([x, x + w], [y + h / 2] * 2, color=MUTED, lw=0.4, ls=(0, (1.5, 1.5)))


def main() -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK})
    fig = plt.figure(figsize=(WIDTH_IN, HEIGHT_IN))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(7.5, 98)
    ax.axis("off")

    # 1. Inputs: two screenshots, cut into the same aligned tiles
    for x, label, changed in ((6, "Expected", False), (56, "Actual", True)):
        ax.text(x + 19, 95, label, ha="center", va="center", fontsize=HEAD, fontweight="bold")
        page(ax, x + 6, 77, 26, 15.5, changed)

    # 2. One backbone, used twice with the same weights
    box(ax, 6, 61, 88, 10, "Shared backbone", fill=BLUE_TINT, edge=BLUE)
    arrow(ax, (25, 76.6), (25, 71.2))
    arrow(ax, (75, 76.6), (75, 71.2))

    # 3. Compare features location by location
    box(ax, 6, 45, 88, 10, "Compare each location", fill=AQUA_TINT, edge=AQUA)
    arrow(ax, (25, 60.8), (25, 55.2))
    arrow(ax, (75, 60.8), (75, 55.2))

    # 4. Trained head (FC-Siam: decoder)
    box(ax, 6, 29, 88, 10, "Trained head", fill=GREY_TINT, edge=AXIS)
    arrow(ax, (50, 44.8), (50, 39.2))

    # 5. Outputs (type comes from the CLIP family and FC-Siam only)
    for i, heading in enumerate(("Regression?", "Where?", "What type?")):
        x = 1.5 + i * 33
        box(ax, x, 9, 31, 10, heading, fill=ORANGE_TINT, edge=ORANGE)
        arrow(ax, (50, 28.8), (x + 15.5, 19.2))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=600, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
