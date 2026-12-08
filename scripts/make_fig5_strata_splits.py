"""Render Figure 5 from the six frozen OSDB-STKG and ZOGRASCOPE subsets."""
import argparse
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


DATA = Path(__file__).resolve().parents[1] / "data"
LABELS = {
    "enhanced_direct": ("Enh. Direct", "#94a3b8"),
    "no_notes": ("NoNotes", "#60a5fa"),
    "ours": ("Ours (0-FB)", "#0d9488"),
    "ours_fb": ("Ours + 1-FB", "#1e3a8a"),
    "ours_adaptive": ("Ours + Adaptive", "#7c3aed"),
}


def summarize():
    with gzip.open(DATA / "items.jsonl.gz", "rt", encoding="utf-8") as stream:
        items = [json.loads(line) for line in stream]
    if len(items) != 15371 or len({r["id"] for r in items}) != len(items):
        raise ValueError("Incomplete frozen question ledger")
    panels = {}
    for bank, field, groups, fourth in (
        ("OSDB-STKG", "band", ("easy", "middle", "hard"), "ours_fb"),
        ("ZOGRASCOPE", "split", ("IID", "COMP", "LEN"), "ours_adaptive"),
    ):
        rows = [r for r in items if r["benchmark"] == bank]
        if {r[field] for r in rows} != set(groups):
            raise ValueError(f"Unexpected subsets for {bank}")
        panel = {}
        for group in groups:
            subset = [r for r in rows if r[field] == group]
            counts = {m: sum(r["grades"][m] == "C" for r in subset)
                      for m in ("enhanced_direct", "no_notes", "ours", fourth)}
            delta = {ref: 100 * (counts["ours"] - counts[ref]) / len(subset)
                     for ref in ("no_notes", "enhanced_direct")}
            panel[group] = {"n": len(subset), "correct": counts, "ours_minus_reference_pp": delta}
        panels[bank] = panel
    return panels


def render(panels, output):
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "font.size": 8})
    fig, axes = plt.subplots(1, 2, figsize=(9.1, 3.12))
    fig.subplots_adjust(left=.069, right=.989, bottom=.16, top=.84, wspace=.18)
    titles = ("(a) OSDB-STKG by Historical Difficulty", "(b) ZOGRASCOPE Official Generalization Splits")
    for ax, (bank, groups), title in zip(axes, panels.items(), titles):
        is_osdb = bank == "OSDB-STKG"
        methods = tuple(next(iter(groups.values()))["correct"])
        for j, method in enumerate(methods):
            x = [i + (j - 1.5) * .19 for i in range(len(groups))]
            y = [100 * row["correct"][method] / row["n"] for row in groups.values()]
            label, color = LABELS[method]
            ax.bar(x, y, width=.182, label=label, color=color)
        for i, (group, row) in enumerate(groups.items()):
            note = row["ours_minus_reference_pp"]["no_notes"]
            label = f"{note:+.2f} pp" if is_osdb else f"Note: {note:+.2f} pp"
            if group == "LEN":
                label = f'vs ED: {row["ours_minus_reference_pp"]["enhanced_direct"]:+.2f} pp\n' + label
            color, fill = ("#00756b", "#dcfaf4") if note >= 0 else ("#b91c1c", "#ffeded")
            tip = 100 * row["correct"]["ours"] / row["n"]
            ax.annotate(label, xy=(i + .095, tip + (1.3 if is_osdb else .7)),
                        xytext=(i + .04 if is_osdb else i - .04, (111, 104, 41)[i] if is_osdb
                                else (45.5, 45.5, 43)[i]),
                        ha="center", va="center", color=color, fontsize=7.2, weight="bold",
                        bbox=dict(boxstyle="round,pad=.20", edgecolor=color, facecolor=fill, lw=.65),
                        arrowprops=dict(arrowstyle="->", color=color, lw=.75))
        labels = [f'{g.title() if is_osdb else g}\n({row["n"]:,})' for g, row in groups.items()]
        ax.set_xticks(range(len(groups)), labels)
        ax.set_ylim(0, 122 if is_osdb else 52)
        ax.set_yticks(range(0, 101, 20) if is_osdb else range(0, 51, 10))
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=".85", ls="--", lw=.55)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.015), ncol=4, frameon=False,
                  fontsize=6.8, handlelength=1.8, handletextpad=.3, columnspacing=.9)
        ax.set_title(title, y=1.12, fontsize=9.2, weight="bold")
    axes[0].set_ylabel("Execution Accuracy (%)")
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("fig5_strata_splits.pdf"))
    parser.add_argument("--values", type=Path, help="Also save the plotted counts, denominators and deltas")
    args = parser.parse_args()
    panels = summarize()
    if args.values:
        args.values.parent.mkdir(parents=True, exist_ok=True)
        args.values.write_text(json.dumps(panels, indent=2) + "\n", encoding="utf-8")
    render(panels, args.output)
