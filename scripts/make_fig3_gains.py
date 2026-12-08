"""Draw the fixed-cohort component comparisons in Figure 3."""
from dataclasses import dataclass
import argparse
from pathlib import Path
import gzip
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA = Path(__file__).resolve().parents[1] / "data"


@dataclass(frozen=True)
class Pair:
    before: str
    after: str
    label: str
    height: float


def load_grades():
    with gzip.open(DATA / "items.jsonl.gz", "rt", encoding="utf-8") as stream:
        items = [json.loads(line) for line in stream]
    if len(items) != 15371 or len({i["id"] for i in items}) != 15371:
        raise ValueError("Expected 15,371 distinct question IDs")
    return [item["grades"] for item in items]


def counts(grades, pair):
    rescued = lost = 0
    for item in grades:
        a, b = item[pair.before], item[pair.after]
        assert a in {"C", "W", "M"} and b in {"C", "W", "M"}
        rescued += a != "C" and b == "C"
        lost += a == "C" and b != "C"
    return rescued, lost


def draw(output):
    grades = load_grades()
    pairs = [
        Pair("direct", "no_notes_pure", "Direct → NoNotes-Pure", 2.72),
        Pair("no_notes_pure", "pure", "NoNotes-Pure → Pure", 1.91),
        Pair("no_notes", "ours", "NoNotes → Enhanced Dual", 1.55),
        Pair("no_notes_pure", "no_notes", "NoNotes-Pure → NoNotes", 0.76),
        Pair("pure", "ours", "Pure → Enhanced Dual", 0.40),
    ]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.2,
                         "pdf.fonttype": 42, "axes.unicode_minus": True})
    width, height = 6.8, 3.48
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes((0, 0, 1, 1), xlim=(0, width), ylim=(0, height))
    ax.axis("off")
    ink, muted = "#172d38", "#405761"
    plus, minus = "#196f75", "#ad5939"
    zero, scale = 3.43, 0.00135
    def label(x, y, s, **opts):
        ax.text(x, y, s, va="center", color=opts.pop("color", ink), **opts)
    label(0.04, 3.34, "Intervention and comparison", fontweight="bold")
    label(zero - 0.09, 3.34, "← Lost", ha="right", color=minus, fontweight="bold")
    label(zero + 0.08, 3.34, "Rescued →", color=plus, fontweight="bold")
    label(6.74, 3.34, "Net items (pp)", ha="right", fontweight="bold")
    ax.hlines(3.21, 0.02, 6.76, color=ink, lw=0.8)
    for y in (2.44, 1.28):
        ax.hlines(y, 0.02, 6.76, color="#b8c4c5", lw=0.55)
    for y, title in [
        (3.03, "Change the prompt, format and parser"),
        (2.26, "Add notes; regenerate with the same query template"),
        (1.08, "Apply checks to identical raw queries"),
    ]:
        label(0.04, y, title, fontweight="semibold", color=muted)
    for y1, y2 in ((2.56, 2.89), (1.38, 2.08), (0.23, 0.93)):
        ax.vlines(zero, y1, y2, color=ink, lw=0.7, zorder=4)
    for pair in pairs:
        gain, loss = counts(grades, pair)
        net = gain - loss
        y = pair.height
        label(0.10, y, pair.label)
        for val, sign, shade in [(loss, -1, minus), (gain, 1, plus)]:
            end = zero + val * scale * sign
            if val:
                ax.barh(y, end - zero, left=zero, height=0.122, color=shade, linewidth=0)
            label(end + sign * 0.055, y, f"{val:,}", ha="left" if sign > 0 else "right")
        label(6.74, y, f"{net:+,} ({100*net/len(grades):+.2f})", ha="right")
    ax.hlines(0.16, 0.02, 6.76, color=ink, lw=0.8)
    fig.savefig(output, metadata={"Title": "Paired changes in answer correctness"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("fig3_gains.pdf"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    draw(args.output)
