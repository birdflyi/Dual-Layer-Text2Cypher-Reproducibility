"""Reproduce Table 6 and selected paired findings from the public, frozen JSONL ledgers."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path


MAIN = ("ri", "filter", "direct", "enhanced_direct", "ours", "dynamic", "ours_five",
        "direct_fb", "ours_fb", "adaptive", "ours_adaptive")
ALL = MAIN + ("no_notes", "no_notes_pure", "pure")


def read_rows(directory, name):
    with gzip.open(directory / (name + ".jsonl.gz"), "rt", encoding="utf-8") as source:
        return [json.loads(line) for line in source]


def check(name, actual, expected):
    if actual != expected:
        raise ValueError(f"{name}: expected {expected!r}, got {actual!r}")
    return actual


def changes(rows, before, after):
    pairs = [(row["grades"][before] == "C", row["grades"][after] == "C") for row in rows]
    return {"gained": pairs.count((False, True)), "lost": pairs.count((True, False))}


def mtq_feedback(rows):
    # A question that stopped after its draft or first repair keeps that terminal grade.
    def grade(row, turn):
        return row["grades"][min(turn, len(row["grades"]) - 1)] == "C"

    correct = [sum(grade(row, t) for row in rows) for t in range(3)]
    gain = [sum(not grade(row, t - 1) and grade(row, t) for row in rows) for t in (1, 2)]
    loss = [sum(grade(row, t - 1) and not grade(row, t) for row in rows) for t in (1, 2)]
    truncated = sum(row["grades"] == ["C", "C", "M"] and row["empty_trigger"]
                    and row["final_truncated"] for row in rows)
    return {"correct_by_turn": correct, "gains_by_repair": gain,
            "losses_by_repair": loss, "empty_C_C_final_truncated": truncated}



def sampled_error_audit(directory, items):
    labels = {row["id"]: row["benchmark"] for row in items}
    errors = read_rows(directory, "errors")
    check("unique audited questions", (len(errors), len({r["id"] for r in errors})), (200, 200))
    groups = sorted({labels[r["id"]] for r in errors})
    report = {}
    for group in [*groups, "all"]:
        rows = [r for r in errors if group == "all" or labels[r["id"]] == group]
        check("audit sample size " + group, len(rows), 200 if group == "all" else 40)
        categories = Counter(r["category"] for r in rows)
        wrong = [r for r in rows if r["grade"] == "W"]
        report[group] = {
            "n": len(rows),
            "stage2_truncation": categories["stage2_length"],
            "syntax_exec_or_missing": categories["syntax_or_execution"] + categories["stage2_no_query_other"],
            "infrastructure": categories["infrastructure"],
            "executed_wrong": len(wrong),
            "earliest_divergence_among_W": dict(Counter(r["localization"] for r in wrong)),
            "multi_label_differences_among_W": dict(Counter(
                flag for r in wrong for flag, present in r["flags"].items()
                if present and flag != "direction_comparable")),
        }
    return report


def graph_scores(mtq, missed):
    graphs = sorted({r["graph"] for r in mtq})
    report = {}
    for graph in [*graphs, "all"]:
        rows = [r for r in mtq if graph == "all" or r["graph"] == graph]
        arms = ("direct", "enhanced_direct", "no_notes", "ours", "ours_adaptive")
        counts = {arm: sum(r["grades"][arm] == "C" for r in rows) for arm in arms}
        counts["all_missed"] = (missed["missed_total"] if graph == "all"
                                else missed["missed_by_graph"][graph])
        report[graph] = {"n": len(rows), "counts": counts,
                         "percentages": {key: round(100 * value / len(rows), 2)
                                         for key, value in counts.items()}}
    return report


def replay(directory):
    items = read_rows(directory, "items")
    check("distinct items", (len(items), len({r["id"] for r in items})), (15371, 15371))
    mtq = [r for r in items if r["benchmark"] == "MindTheQuery"]
    mtq_ids = {r["id"] for r in mtq}
    check("MTQ items", len(mtq_ids), 2410)
    missed = {}
    for title, arms, expected in (("main_11", MAIN, [39, 38, 191]),
                                  ("including_ablations_14", ALL, [37, 38, 188])):
        by_graph = {g: sum(all(r["grades"][a] != "C" for a in arms)
                           for r in mtq if r["graph"] == g)
                    for g in ("bloom50", "healthcare", "wwc")}
        check(title, list(by_graph.values()), expected)
        total = sum(by_graph.values())
        missed[title] = {"missed_by_graph": by_graph, "missed_total": total,
                         "correct_in_any": len(mtq) - total}

    feedback = read_rows(directory, "feedback")
    turns = {}
    item_graph = {r["id"]: r["graph"] for r in mtq}
    for arm, counts, gains, losses, truncated in (
        ("ours_adaptive", [1969, 1947, 1899], [13, 1], [35, 49], 44),
        ("adaptive", [1962, 1957, 1920], [31, 6], [36, 43], 41),
        ("ours_fb", [1978, 1980, 1980], [2, 0], [0, 0], 0),
    ):
        rows = [r for r in feedback if r["arm"] == arm]
        check(arm + " coverage", len(rows) == len(mtq) and {r["id"] for r in rows} == mtq_ids, True)
        result = mtq_feedback(rows)
        check(arm, result, dict(correct_by_turn=counts, gains_by_repair=gains,
                                losses_by_repair=losses, empty_C_C_final_truncated=truncated))
        result.update({
            "empty_draft": sum(r["empty_trigger"] for r in rows),
            "correct_empty_draft": sum(r["empty_trigger"] and r["grades"][0] == "C" for r in rows),
            "turn1_correct_to_truncated": sum(r["grades"] == ["C", "M"] and r["final_truncated"]
                                              for r in rows),
            "healthcare_losses_both_turns": sum(
                previous == "C" and current != "C" for r in rows if item_graph[r["id"]] == "healthcare"
                for previous, current in zip(r["grades"], r["grades"][1:])),
        })
        turns[arm] = result

    ours, adaptive = turns["ours_adaptive"], turns["adaptive"]
    margin = [x - y for x, y in zip(ours["correct_by_turn"], adaptive["correct_by_turn"])]
    fewer = sum(adaptive["gains_by_repair"]) - sum(ours["gains_by_repair"])
    extra = sum(ours["losses_by_repair"]) - sum(adaptive["losses_by_repair"])
    check("MTQ reversal", (margin, fewer, extra), ([7, -10, -21], 23, 5))

    other_banks = [r for r in items if r["benchmark"] != "CypherBench"]
    shots = changes(other_banks, "ours", "ours_five")
    check("five shots outside CypherBench", shots, {"gained": 394, "lost": 788})
    bands = {}
    for band, expected in (("easy", (1050, 21, 21, 11)), ("middle", (1072, 137, 79, 57)),
                           ("hard", (1378, 1119, 152, 77))):
        rows = [r for r in items if r["benchmark"] == "OSDB-STKG" and r["band"] == band]
        flips = changes(rows, "no_notes", "ours")
        eligible = sum(r["grades"]["no_notes"] != "C" for r in rows)
        check(band, (len(rows), eligible, flips["gained"], flips["lost"]), expected)
        bands[band] = {"n": len(rows), "at_risk_of_loss": len(rows) - eligible,
                       "eligible_for_rescue": eligible, **flips}

    stages = ("direct", "no_notes_pure", "no_notes", "ours")
    counts = [sum(r["grades"][s] == "C" for r in items) for s in stages]
    steps = [b - a for a, b in zip(counts, counts[1:])]
    check("contract, checks, notes", steps, [807, 186, 98])
    return {"error_audit": sampled_error_audit(directory, items),
            "mtq_graphs": graph_scores(mtq, missed["main_11"]), "mtq_coverage": missed, "mtq_turns": turns, "mtq_reversal": {
            "margin_by_turn": margin, "fewer_rescues": fewer, "extra_losses": extra},
            "five_shot_vs_zero_four_other_banks": shots, "osdb_notes_vs_no_notes": bands,
            "component_counts": dict(zip(stages, counts)), "contract_checks_notes_net": steps}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    parser.add_argument("--output", type=Path, help="Save the JSON report (default: stdout)")
    args = parser.parse_args()
    report = json.dumps(replay(args.data_dir), indent=2)
    if args.output is None:
        print(report)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")
