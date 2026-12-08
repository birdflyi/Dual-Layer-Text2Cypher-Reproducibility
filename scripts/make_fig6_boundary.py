"""Render Fig. 6 using only de-identified, frozen per-question ledgers."""
import argparse
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

DATA = Path(__file__).resolve().parents[1] / "data"
THRESHOLDS = (512, 768, 1100, 1536, 2048, 3072, 4096, 5120, 6144, 8192)


def read_rows(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    if len(rows) != 500 or len({r["id"] for r in rows}) != 500:
        raise ValueError(f"Expected 500 distinct question IDs in {path}")
    return rows


def flips(rows, reference, candidate):
    gains = losses = 0
    for row in rows:
        first, second = (row["grades"][key] == "C" for key in (reference, candidate))
        gains += second and not first
        losses += first and not second
    return gains, losses


def paired_panel(ax, q4, q38, glm):
    comparisons = [
        ("Qwen4   checks", q4, "pure", "ours"),
        ("Qwen4   notes vs. NoNotes", q4, "no_notes", "ours"),
        ("Qwen3.8   checks", q38, "pure", "ours"),
        ("Qwen3.8   notes vs. NoNotes", q38, "no_notes", "ours"),
        ("GLM   checks (frozen)", glm, "pure", "ours"),
        ("GLM   frozen notes vs. NoNotes", glm, "no_notes", "ours"),
        ("GLM   admit bare notes: A1 vs. frozen", glm, "ours", "A1_ours"),
        ("GLM   fallback: A2 vs. A1", glm, "A1_ours", "A2_ours"),
        ("GLM   A2 vs. NoNotes", glm, "no_notes", "A2_ours"),
    ]
    for i, (_, rows, reference, candidate) in enumerate(comparisons):
        gains, losses = flips(rows, reference, candidate)
        ax.barh(i, -losses, height=.52, color="#aa583e", label="Lost" if i == 0 else None)
        ax.barh(i, gains, height=.52, color="#19776f", label="Gained" if i == 0 else None)
        ax.text(-losses-1.3, i, str(losses), ha="right", va="center", fontsize=7.4)
        ax.text(gains+1.3, i, str(gains), ha="left", va="center", fontsize=7.4)
    for border in (1.5,3.5):
        ax.axhline(border, color=".85", lw=.65)
    ax.axvline(0, color=".3", lw=.65)
    ax.set_yticks(range(len(comparisons)), [entry[0] for entry in comparisons])
    ax.set_ylim(len(comparisons)-.5, -.65)
    ax.set_xlim(-73, 50)
    ax.set_xticks([-60,-40,-20,0,20,40])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{abs(value):.0f}"))
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Lost (left) and gained (right), questions out of 500")
    ax.set_title("(a)  Changes on individual questions", loc="left")



def replay_panel(ax, rows):
    lengths = [row["stages"]["b_l1"]["calls"][-1]["output"] for row in rows]
    closed, fallback, fallback_counts = [], [], []
    for threshold in THRESHOLDS:
        correct_saved = sum(length <= threshold and row["grades"]["B1_ours"] == "C"
                            for length, row in zip(lengths, rows))
        correct_fallback = sum(length > threshold and row["grades"]["no_notes"] == "C"
                               for length, row in zip(lengths, rows))
        fallback_counts.append(correct_saved + correct_fallback)
        closed.append(100 * correct_saved / len(rows))
        fallback.append(100 * (correct_saved + correct_fallback) / len(rows))
    ax.plot(THRESHOLDS, fallback, marker="o", markersize=3.5, color="#19776f", lw=1.6,
            label="Use saved NoNotes above threshold")
    ax.plot(THRESHOLDS, closed, marker="s", markersize=3.1, color="#aa583e", lw=1.6,
            label="Mark over-threshold items undelivered")
    ax.annotate(f"{fallback_counts[THRESHOLDS.index(2048)]}/{len(rows)}", xy=(2048, fallback[THRESHOLDS.index(2048)]), xytext=(2700,63),
                fontsize=7.7, ha="center",
                arrowprops=dict(arrowstyle="-", lw=.7, color="#19776f"))
    ax.set_xscale("log", base=2)
    ax.set_xticks([512,1100,2048,4096,8192], ["512","1,100","2,048","4,096","8,192"])
    ax.set_ylim(0,70)
    ax.set_ylabel("Correct answers on panel (%)")
    ax.set_xlabel("Threshold on recorded L1 output (tokens, including reasoning)")
    ax.set_title("(b)  GLM: offline routing on observed 8K outputs", loc="left")
    ax.legend(loc="lower right", fontsize=7.2, frameon=False, borderaxespad=.4)
    ax.grid(axis="y", color=".9", linewidth=.6)
    ax.set_axisbelow(True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qwen4", type=Path, default=DATA / "qwen.jsonl.gz")
    parser.add_argument("--qwen38", type=Path, default=DATA / "qwen38_27b.jsonl.gz")
    parser.add_argument("--glm", type=Path, default=DATA / "glm_flash.jsonl.gz")
    parser.add_argument("--output", type=Path, default=Path("fig6_boundary_thinking.pdf"))
    args = parser.parse_args()
    q4, q38, glm = (read_rows(path) for path in (args.qwen4,args.qwen38,args.glm))
    ids = {r["id"] for r in glm}
    if any({r["id"] for r in rows} != ids for rows in (q4,q38)):
        raise ValueError("Cross-backbone ledgers do not contain the same questions")
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.titleweight": "bold",
                        "axes.spines.right": False, "axes.spines.top": False, "pdf.fonttype": 42})
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.4,3.35), gridspec_kw={"width_ratios":[.97,1.17]})
    paired_panel(left, q4, q38, glm)
    replay_panel(right, glm)
    fig.tight_layout(w_pad=2.2)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
