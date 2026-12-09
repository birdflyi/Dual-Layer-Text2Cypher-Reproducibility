"""Render the manuscript's Figure 4, the two observed cost–accuracy frontiers."""
import argparse
import importlib.util
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator


INK = "#183544"
TEAL = "#12675F"
GOLD = "#96501A"

LABELS = {
    "filter": ("Schema Filtering", 100, 45.4, "left"),
    "dynamic": ("Dynamic ICL", 99, 53.9, "left"),
    "direct": ("Direct", 111, 49.0, "left"),
    "enhanced_direct": ("Enhanced Direct", 111, 50.9, "left"),
    "direct_fb": ("Direct-feedback", 134, 51.9, "left"),
    "ours_five": ("Ours + 5-Shot", 163, 54.0, "right"),
    "ours": ("Ours (0-FB)", 172, 58.6, "right"),
    "ours_fb": ("Ours + 1-FB", 187, 59.9, "right"),
    "adaptive": ("Adaptive Text2GQL", 191, 55.6, "left"),
    "ours_adaptive": ("Ours + Adaptive", 229, 57.3, "right"),
    "no_notes": ("NoNotes (0-FB)", 109, 56.3, "right"),
    "no_notes_fb": ("NoNotes + 1-FB", 125, 58.6, "left"),
}


def load_costs():
    replay_path = Path(__file__).resolve().parents[1] / "reproduce.py"
    spec = importlib.util.spec_from_file_location("paper_replay", replay_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    costs = module.load_cost_report()
    if costs.keys() != LABELS.keys():
        raise ValueError("The figure needs the twelve reported cost configurations")
    order = ("ours", "enhanced_direct", "direct", "direct_fb", "ours_fb", "ours_five",
             "dynamic", "filter", "adaptive", "ours_adaptive", "no_notes", "no_notes_fb")
    return {
        method: {"n": costs[method]["n"], "correct": costs[method]["correct"],
                 "observed_tokens": costs[method]["observed_tokens"],
                 "missing_usage": costs[method]["missing"]}
        for method in order
    }


def observed_frontier(rows, exclude=()):
    best = -1
    frontier = []
    ordered = sorted(
        (k for k in rows if k not in exclude),
        key=lambda k: (rows[k]["observed_tokens"], -rows[k]["correct"]),
    )
    for k in ordered:
        count = rows[k]["correct"]
        if count > best:
            frontier.append(k)
            best = count
    return frontier


def draw(output):
    rows = load_costs()
    main_frontier = observed_frontier(rows, exclude=("no_notes", "no_notes_fb"))
    full_frontier = observed_frontier(rows, exclude=())
    xy = {
        k: (r["observed_tokens"] / 1e6, 100 * r["correct"] / r["n"])
        for k, r in rows.items()
    }
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 8.2,
        "pdf.fonttype": 42,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
    })
    fig, ax = plt.subplots(figsize=(6.8, 3.45))
    fig.subplots_adjust(left=0.082, right=0.988, bottom=0.235, top=0.975)
    ax.set(
        xlim=(84, 238),
        ylim=(44.4, 60.8),
        xlabel="Recorded tokens across 15,371 questions (millions)",
        ylabel="End-to-end accuracy (%)",
    )
    ax.xaxis.set_major_locator(MultipleLocator(20))
    ax.yaxis.set_major_locator(MultipleLocator(2))
    ax.tick_params(length=2.4, width=0.6)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DCE4E4", linewidth=0.55)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#93A4AA")
        ax.spines[side].set_linewidth(0.6)

    ax.step(
        *zip(*(xy[k] for k in main_frontier)),
        where="post",
        color=TEAL,
        linestyle=(0, (3, 2)),
        linewidth=1.0,
        alpha=0.65,
        zorder=1,
    )
    ax.step(
        *zip(*(xy[k] for k in full_frontier)),
        where="post",
        color=GOLD,
        linestyle="-",
        linewidth=1.15,
        alpha=0.82,
        zorder=2,
    )

    for k, row in rows.items():
        name, tx, ty, align = LABELS[k]
        x, y = xy[k]
        missing = row["missing_usage"]
        is_nn = k in ("no_notes", "no_notes_fb")
        color = GOLD if is_nn else INK
        marker = "D" if is_nn else (">" if missing else "o")
        filled = (k == "no_notes_fb") or (not is_nn and not missing)
        ax.annotate(
            name + (f" [{missing:,}]" if missing else ""),
            xy=(x, y),
            xytext=(tx, ty),
            ha=align,
            va="center",
            fontsize=7.65,
            fontweight="bold" if is_nn else "normal",
            color=color,
            zorder=4,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.55},
            arrowprops={
                "arrowstyle": "-",
                "color": "#889A9F",
                "lw": 0.6,
                "shrinkA": 1,
                "shrinkB": 3.3,
            },
        )
        ax.scatter(
            x,
            y,
            s=29 if is_nn else 25,
            marker=marker,
            edgecolors=color,
            linewidths=1.05,
            facecolors=color if filled else "white",
            zorder=5,
        )

    keys = [
        Line2D([], [], ls="-", color=GOLD, lw=1.2,
               label="All-arm frontier (incl. NoNotes / NoNotes + 1-FB)"),
        Line2D([], [], ls="--", color=TEAL, lw=1.05,
               label="Note-enabled / baseline frontier"),
        Line2D([], [], ls="none", marker="D", color=GOLD, mfc="white",
               markersize=5.2, label="NoNotes (0-FB) / filled: + 1-FB"),
        Line2D([], [], ls="none", marker=">", color=INK, mfc="white",
               markersize=5.6, label="Lower bound [calls missing usage]; filled circle: complete"),
    ]
    fig.legend(
        handles=keys,
        loc="lower center",
        ncol=2,
        frameon=False,
        fontsize=7.55,
        columnspacing=1.5,
        handlelength=2.0,
        borderaxespad=0,
        bbox_to_anchor=(0.51, 0.005),
    )
    fig.savefig(output, metadata={"Title": "Recorded inference cost and accuracy"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("fig4_cost.pdf"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draw(args.output)
