"""Draw Figure 4 from the public per-item usage and outcome ledgers; run directly from any directory."""
import argparse
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator


DATA = Path(__file__).resolve().parents[1] / "data"
INK = "#183544"
TEAL = "#12675F"
GOLD = "#96501A"

# Label positions are in data coordinates. The scatter positions and frontier
# below are calculated from the unrounded ledger values, independently.
LABELS = {
    "filter": ("Schema Filtering", 100, 45.4, "left"),
    "dynamic": ("Dynamic ICL", 99, 54.8, "left"),
    "direct": ("Direct", 112, 49.2, "left"),
    "enhanced_direct": ("Enhanced Direct", 111, 51.1, "left"),
    "direct_fb": ("Direct-feedback", 133, 52.0, "left"),
    "ours_five": ("Dual-Layer + 5-shot", 163, 54.2, "right"),
    "ours": ("Enhanced Dual-Layer", 173, 58.5, "right"),
    "ours_fb": ("Dual-Layer + 1-FB", 188, 59.8, "right"),
    "adaptive": ("Adaptive Text2GQL", 190, 55.8, "left"),
    "ours_adaptive": ("Dual-Layer + Adaptive", 231, 57.6, "right"),
    "no_notes": ("NoNotes (ablation)", 111, 57.7, "left"),
}


def load_costs():
    with gzip.open(DATA / "items.jsonl.gz", "rt", encoding="utf-8") as stream:
        items = {r["id"]: r for r in map(json.loads, stream)}
    with gzip.open(DATA / "cost.jsonl.gz", "rt", encoding="utf-8") as stream:
        costs = [json.loads(line) for line in stream]
    if len(costs) != 15371 or {r["id"] for r in costs} != items.keys() or len(items) != 15371:
        raise ValueError("Incomplete cost or outcome coverage")
    # Preserve the manuscript's draw order where points or arrows overlap.
    order = ("ours", "enhanced_direct", "direct", "direct_fb", "ours_fb", "ours_five",
             "dynamic", "filter", "adaptive", "ours_adaptive", "no_notes")
    rows = {}
    for method in order:
        observed = missing = 0
        for r in costs:
            calls, inp, out, missing_calls = r["usage"][method]
            if min(calls, inp, out, missing_calls) < 0 or missing_calls > calls:
                raise ValueError(f"Invalid usage vector for {method}")
            observed += inp + out
            missing += missing_calls
        rows[method] = {"n":len(items), "correct":sum(r["grades"][method] == "C" for r in items.values()),
                        "observed_tokens":observed, "missing_usage":missing}
    return rows


def observed_frontier(rows):
    best = -1
    frontier = []
    ordered = sorted((k for k in rows if k != "no_notes"),
                     key=lambda k: (rows[k]["observed_tokens"], -rows[k]["correct"]))
    for k in ordered:
        count = rows[k]["correct"]
        if count > best:
            frontier.append(k)
            best = count
    return frontier


def draw(output):
    rows = load_costs()
    frontier = observed_frontier(rows)
    xy = {k: (r["observed_tokens"] / 1e6, 100 * r["correct"] / r["n"])
          for k, r in rows.items()}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.3,
                         "pdf.fonttype": 42, "axes.labelcolor": INK,
                         "xtick.color": INK, "ytick.color": INK})
    fig, ax = plt.subplots(figsize=(6.8, 3.93))
    fig.subplots_adjust(left=.085, right=.987, bottom=.226, top=.977)
    ax.set(xlim=(88, 238), ylim=(44.4, 60.9),
           xlabel="Recorded tokens across 15,371 questions (millions)",
           ylabel="End-to-end accuracy (%)")
    ax.xaxis.set_major_locator(MultipleLocator(20))
    ax.yaxis.set_major_locator(MultipleLocator(2))
    ax.tick_params(length=2.4, width=.6)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DCE4E4", linewidth=.55)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#93A4AA")
        ax.spines[side].set_linewidth(.6)

    ax.step(*zip(*(xy[k] for k in frontier)), where="post", color=TEAL,
            linestyle=(0, (3, 2)), linewidth=1.05, alpha=.8, zorder=1)
    for k, row in rows.items():
        name, tx, ty, align = LABELS[k]
        x, y = xy[k]
        missing = row["missing_usage"]
        color = GOLD if k == "no_notes" else INK
        marker = "D" if k == "no_notes" else (">" if missing else "o")
        ax.annotate(name + (f" [{missing:,}]" if missing else ""),
                    xy=(x, y), xytext=(tx, ty), ha=align, va="center",
                    fontsize=7.75, color=color, zorder=3,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": .6},
                    arrowprops={"arrowstyle": "-", "color": "#889A9F",
                                "lw": .6, "shrinkA": 1, "shrinkB": 3.3})
        ax.scatter(x, y, s=26, marker=marker, edgecolors=color, linewidths=1,
                   facecolors="white" if missing or k == "no_notes" else color,
                   zorder=4)
    keys = [
        Line2D([], [], ls="--", color=TEAL, lw=1.2,
               label="Observed frontier (10 main configurations)"),
        Line2D([], [], ls="none", marker=">", color=INK, mfc="white",
               markersize=5.7, label="Lower bound [calls missing usage]"),
        Line2D([], [], ls="none", marker="o", color=INK, markersize=5,
               label="Complete usage"),
        Line2D([], [], ls="none", marker="D", color=GOLD, mfc="white",
               markersize=5, label="NoNotes (outside frontier calculation)"),
    ]
    fig.legend(handles=keys, loc="lower center", ncol=2, frameon=False,
               fontsize=7.8, columnspacing=1.8, handlelength=2.05,
               borderaxespad=0, bbox_to_anchor=(.52, .006))
    fig.savefig(output, metadata={"Title": "Recorded inference cost and accuracy"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("fig4_cost.pdf"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draw(args.output)
