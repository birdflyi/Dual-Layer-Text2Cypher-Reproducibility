"""Draw Figure 2 and compute its diagnostic counts from the public error panel."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle


DATA = Path(__file__).resolve().parents[1] / "data"
INK = "#172c35"
MUTED = "#385765"
TEAL = "#116768"
LINE = "#718690"
WIDTH, HEIGHT = 489.6, 252


def draw(output):
    with gzip.open(DATA / "errors.jsonl.gz", "rt", encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    wrong_rows = [r for r in rows if r["grade"] == "W"]
    wrong = len(wrong_rows)
    localized = Counter(r["localization"] for r in wrong_rows)
    if len(rows) != 200 or len({r["id"] for r in rows}) != 200 or None in localized:
        raise ValueError("Inconsistent diagnosis panel")

    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig = plt.figure(figsize=(WIDTH / 72, HEIGHT / 72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0))
    ax.axis("off")

    def txt(x, y, label, size=9, bold=False, color=INK):
        ax.text(x, y, label, ha="left", va="center", color=color, fontsize=size,
                fontweight="bold" if bold else "normal", linespacing=1.28)

    def card(x, y, width, height, fill="white", stroke=LINE):
        ax.add_patch(Rectangle((x, y), width, height, facecolor=fill,
                               edgecolor=stroke, linewidth=.85))

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                     mutation_scale=8, color=MUTED,
                                     shrinkA=0, shrinkB=0, linewidth=1.05))

    # The two independent arrows are important: the question and schema are
    # available to the second stage even when the first stage omits a constraint.
    card(2, 2, 315, 22, "#e8f1f1", TEAL)
    txt(12, 13, "Original question and complete public graph schema", 9.3, True)
    arrow(73, 24, 73, 39)
    arrow(243, 24, 243, 39)

    top, height = 40, 99
    starts = [2, 169, 335]
    widths = [149, 148, 152]
    for x, width in zip(starts, widths):
        card(x, top, width, height)
    arrow(151, 91, 168, 91)
    arrow(317, 91, 334, 91)

    txt(11, 52, "Layer 1  ·  Intent", 10.1, True)
    txt(11, 76, "Also sees the graph\ndictionary and selected\npublic schema facts.", 9)
    txt(11, 111, "Saves a note", 9.1, True, TEAL)
    txt(11, 128, "Roles, unit, filters, output", 8.5)

    txt(178, 52, "Layer 2  ·  Query", 10.1, True)
    txt(178, 76, "Reads the saved note\nalongside the original\npublic input.", 9)
    txt(178, 111, "Saves a raw query", 9.1, True, TEAL)
    txt(178, 128, "Cypher extracted from JSON", 8.5)

    txt(344, 52, "Checks and execution", 10.0, True)
    txt(344, 76, "Reads the query and note.\nChecks schema and dialect.\nExecutes a read-only query.", 8.8)
    txt(344, 111, "Saves the outcome", 9.1, True, TEAL)
    txt(344, 128, "Edits, issued query, result", 8.5)

    # The reference enters the evaluator only. In particular, a correct empty
    # answer is decided by the evaluator rather than either generating stage.
    arrow(409, 139, 409, 149)
    card(239, 150, 248, 19, "#f0f3f4")
    txt(247, 159.5, "Score delivered answer against frozen reference", 8.8)

    ax.plot([2, 487], [180, 180], color=LINE, linewidth=.8)
    txt(3, 192, "Earliest supported divergence", 9.8, True)
    txt(188, 192, f"{wrong} executed wrong answers  ·  {localized['mixed_or_review']} unresolved or mixed",
        8.6, color=MUTED)
    txt(3, 211, f"Question → note  ({localized['Layer-1']})", 9, True)
    txt(3, 226, "The note chooses an address property;", 8.6)
    txt(3, 238, "the reference returns an Email node.", 8.6)
    txt(238, 211, f"Note → query  ({localized['Layer-2']})", 9, True)
    txt(238, 226, "The note preserves endpoint roles;", 8.6)
    txt(238, 238, "the query omits their type predicates.", 8.6)
    fig.savefig(output, metadata={"Title": "Inputs, traces and error localization"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("fig2_architecture.pdf"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draw(args.output)
