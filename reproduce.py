"""Recalculate the paper's tables from anonymized frozen records (Python 3.9+)."""
import argparse
import gzip
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
BENCHMARKS = ("CypherBench", "Text2GQL", "MindTheQuery", "ZOGRASCOPE", "OSDB-STKG")
SIZES = (2328, 3783, 2410, 3350, 3500)
MATCHED = (("enhanced_direct", "ours"), ("dynamic", "ours_five"),
           ("direct_fb", "ours_fb"), ("adaptive", "ours_adaptive"))
COMPONENT = (("direct", "no_notes_pure"), ("no_notes_pure", "pure"),
             ("no_notes", "ours"), ("no_notes_pure", "no_notes"), ("pure", "ours"))
NOTE_PAIRS = (("no_notes", "no_notes_fb"), ("ours", "ours_fb"),
              ("no_notes_fb", "ours_fb"), ("direct_fb", "no_notes_fb"),
              ("adaptive", "no_notes_fb"))


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def records(name):
    with gzip.open(DATA / (name + ".jsonl.gz"), "rt", encoding="ascii") as reader:
        return [json.loads(line) for line in reader]


def unique(rows):
    indexed = {r["id"]: r for r in rows}
    require(len(indexed) == len(rows), "Repeated item ID")
    return indexed


def integrity():
    manifest = json.loads((ROOT / "MANIFEST.json").read_bytes())
    for name, expected in manifest.items():
        digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        require(digest == expected, "SHA-256 mismatch for " + name)


def by_group(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    return groups


def score(rows, method):
    return sum(item["grades"][method] == "C" for item in rows)


def summarize_scores(rows):
    return {m: score(rows, m) for m in rows[0]["grades"]}


def exact_mcnemar(gain, loss):
    size = gain + loss
    term = tail = 1
    for j in range(1, min(gain, loss) + 1):
        term = term * (size - j + 1) // j
        tail += term
    return min(1., 2 * tail / 2**size)


def pair(rows, before, after):
    matrix = Counter((r["grades"][before], r["grades"][after]) for r in rows)
    gain = sum(n for (a, b), n in matrix.items() if a != "C" and b == "C")
    loss = sum(n for (a, b), n in matrix.items() if a == "C" and b != "C")
    return {"rescued": gain, "lost": loss, "net": gain - loss,
            "delta_pp": 100 * (gain - loss) / len(rows),
            "exact_mcnemar_p": exact_mcnemar(gain, loss),
            "transitions": {a + ">" + b: n for (a, b), n in sorted(matrix.items())}}


def contrast_set(rows, pairs):
    return {a + " -> " + b: pair(rows, a, b) for a, b in pairs}


def graph_draws(width):
    """PCG64 XSL-RR with NumPy's seeded state and bounded uint32 sampling."""
    state = 320986358272066909263894951411868495396
    increment = 253698173882807274862915939926816716663
    multiplier = 47026247687942121848144207491837523525
    mask128 = (1 << 128) - 1
    mask64 = (1 << 64) - 1
    mask32 = (1 << 32) - 1
    threshold = (1 << 32) % width
    while True:
        state = (state * multiplier + increment) & mask128
        mixed = ((state >> 64) ^ state) & mask64
        rotation = state >> 122
        word = ((mixed >> rotation) | (mixed << ((-rotation) % 64))) & mask64
        for half in (word & mask32, word >> 32):
            product = half * width
            if (product & mask32) >= threshold:
                yield product >> 32


def quantile(sorted_values, probability):
    rank = (len(sorted_values) - 1) * probability
    i = math.floor(rank)
    return sorted_values[i] + (rank - i) * (sorted_values[math.ceil(rank)] - sorted_values[i])


def graph_bootstrap(rows):
    groups = by_group(rows, "graph")
    mat = []
    for graph in sorted(groups):
        members = groups[graph]
        mat.append([len(members)] + [score(members, b) - score(members, a) for a, b in MATCHED])
    width = len(mat)
    if width == 1:
        return [None] * len(MATCHED)
    rng = graph_draws(width)
    vals = [[] for _ in MATCHED]
    for _ in range(10000):
        draw = [mat[next(rng)] for _ in range(width)]
        totals = list(map(sum, zip(*draw)))
        for j, net in enumerate(totals[1:]):
            vals[j].append(100 * net / totals[0])
    bounds = []
    for v in vals:
        v.sort()
        bounds.append([f"{quantile(v, p):.2f}" for p in (0.025, 0.975)])
    return bounds


def rule_results(items):
    summary = defaultdict(Counter)
    for r in items:
        before, after = (r["grades"][k] == "C" for k in ("pure", "ours"))
        outcome = "rescued" if after > before else "lost" if before > after else "unchanged"
        require(r["rules"] or r["grades"]["pure"] == r["grades"]["ours"], "Unrecorded rule change")
        if r["rules"]:
            for op in ["any", *r["rules"]]:
                summary[op][outcome] += 1
                summary[op]["triggered"] += 1
                if outcome == "rescued":
                    summary[op][r["benchmark"]] += 1
    require(summary["any"]["triggered"] == 693 and summary["any"]["rescued"] == 179, "Rule panel")
    return summary


def attach_note_feedback(items):
    """Join the two actual error-trigger lists. Other questions inherit the checked draft."""
    repairs = unique(records("note_feedback"))
    require(len(repairs) == 294 and repairs.keys() <= items.keys(), "Repair ID coverage")
    for identifier, item in items.items():
        grades = item["grades"]
        row = repairs.get(identifier)
        repair = row["no_notes_repair"] if row else None
        notes_sends = row["notes_repair_sends"] if row else 0
        require(not row or repair or notes_sends, "Empty repair record")
        require(type(notes_sends) is int and 0 <= notes_sends <= 2, "Notes repair sends")
        if notes_sends:
            require(grades["ours"] == "M", "Ineligible notes draft")
        else:
            require(grades["ours_fb"] == grades["ours"], "Untriggered notes draft changed")
        if repair is None:
            grades["no_notes_fb"] = grades["no_notes"]
            continue
        require(grades["no_notes"] == "M" and repair["grade"] in {"C", "W", "M"}, "NoNotes repair grades")
        require(type(repair["same_source_node"]) is bool, "Repair route classification")
        sends = repair["sends"]
        require(len(sends) in (1, 2) and (len(sends) == 1 or sends[0]["finish"] == "length"), "Resend budget")
        for send in sends:
            require(send["finish"] in {"stop", "length"}, "Unknown finish label")
            require(all(type(send[k]) is int and send[k] >= 0 for k in ("input", "output", "reasoning")),
                    "Repair token counts")
            require(send["reasoning"] <= send["output"], "Repair reasoning tokens exceed output")
        require(sends[-1]["finish"] != "length" or repair["grade"] == "M", "Undelivered repair grade")
        grades["no_notes_fb"] = repair["grade"]
    return repairs


def note_feedback_report(items, repairs):
    panels = {"All": list(items.values()), **by_group(items.values(), "benchmark")}
    result = {}
    for label, rows in panels.items():
        counts = Counter()
        rescue_patterns = Counter()
        by_route = defaultdict(Counter)
        for item in rows:
            g = item["grades"]
            row = repairs.get(item["id"])
            nr = row["no_notes_repair"] if row else None
            ns = row["notes_repair_sends"] if row else 0
            ng = bool(nr and g["no_notes_fb"] == "C")
            og = bool(ns and g["ours_fb"] == "C")
            counts["both_triggered"] += bool(nr and ns)
            counts["no_notes_triggered"] += bool(nr)
            counts["notes_triggered"] += bool(ns)
            counts["notes_sends"] += ns
            if ng or og:
                pattern = "both" if ng and og else "no_notes_only" if ng else "notes_only"
                rescue_patterns[pattern] += 1
                if nr and ns:
                    rescue_patterns["shared_triggers_" + pattern] += 1
            if nr:
                route = "same_source_node" if nr["same_source_node"] else "different_source_node"
                by_route[route][nr["grade"]] += 1
                counts["repair_terminal_" + nr["grade"]] += 1
                for send in nr["sends"]:
                    counts["no_notes_sends"] += 1
                    counts["no_notes_prompt_tokens"] += send["input"]
                    counts["no_notes_completion_tokens"] += send["output"]
                    counts["no_notes_reasoning_tokens"] += send["reasoning"]
                    counts["no_notes_length_sends"] += send["finish"] == "length"
        counts["no_notes_total_tokens"] = counts["no_notes_prompt_tokens"] + counts["no_notes_completion_tokens"]
        result[label] = dict(n=len(rows), counts=counts, repair_grades_by_route=by_route,
                             rescue_patterns=rescue_patterns,
                             increment_comparison_p=exact_mcnemar(rescue_patterns["notes_only"],
                                                                  rescue_patterns["no_notes_only"]),
                             shared_trigger_comparison_p=exact_mcnemar(rescue_patterns["shared_triggers_notes_only"],
                                                                       rescue_patterns["shared_triggers_no_notes_only"]))
    pooled = result["All"]["counts"]
    require((pooled["no_notes_triggered"], pooled["notes_triggered"], pooled["both_triggered"]) ==
            (174, 200, 80), "Trigger overlap")
    require((pooled["no_notes_sends"], pooled["no_notes_total_tokens"], pooled["notes_sends"]) ==
            (182, 3294846, 215), "Incremental repair cost")
    return result


def cost_results(items, frozen, repairs):
    rows = unique(records("cost"))
    require(rows.keys() == items.keys(), "Incomplete cost coverage")
    for identifier, row in rows.items():
        calls, inp, out, missing = row["usage"]["no_notes"]
        extra = repairs.get(identifier, {}).get("no_notes_repair")
        if extra:
            calls += len(extra["sends"])
            inp += sum(s["input"] for s in extra["sends"])
            out += sum(s["output"] for s in extra["sends"])
        row["usage"]["no_notes_fb"] = [calls, inp, out, missing]
    methods = next(iter(rows.values()))["usage"].keys()
    results = {}
    for m in methods:
        values = [r["usage"][m] for r in rows.values()]
        require(all(len(v) == 4 and v[0] >= v[3] and min(v) >= 0 for v in values), "Cost vector")
        calls, inp, out, missing = map(sum, zip(*values))
        complete = [v[1] + v[2] for v in values if v[3] == 0]
        results[m] = dict(n=len(items), correct=score(items.values(), m), calls=calls, calls_per_item=calls / len(items),
                          prompt_tokens=inp, completion_tokens=out, observed_tokens=inp + out,
                          median_per_item=statistics.median(v[1] + v[2] for v in values), missing=missing,
                          complete_items=len(complete), complete_median=statistics.median(complete))
    for m, row in results.items():
        def dominated(others):
            for k in others:
                v = results[k]
                if v["correct"] >= row["correct"] and v["observed_tokens"] <= row["observed_tokens"]:
                    if v["correct"] > row["correct"] or v["observed_tokens"] < row["observed_tokens"]:
                        return True
            return False
        row["frontier_including_ablation"] = not dominated(results)
        if m in frozen:
            row["main_frontier"] = not dominated(frozen)
            e = frozen[m]
            require((row["calls"], row["observed_tokens"], row["missing"], row["main_frontier"]) ==
                    (e["physical_calls"], e["observed_tokens"], e["missing_usage"], e["pareto_on_observed_totals"]), m)
    new = results["no_notes_fb"]
    require((new["correct"], new["calls"], new["observed_tokens"], new["median_per_item"], new["missing"]) ==
            (8766, 16392, 119562492, 3673, 0), "NoNotes + 1-FB complete cost")
    return results


def load_cost_report():
    """Load the same per-method cost data used by the full replay, without running bootstrap."""
    items = unique(records("items"))
    repairs = attach_note_feedback(items)
    frozen = json.loads((DATA / "published_checks.json").read_bytes())["cost"]
    return cost_results(items, frozen, repairs)


def error_audit(all_items):
    rows = unique(records("errors"))
    eligible = by_group([r for r in all_items.values() if r["grades"]["ours"] != "C"], "benchmark")
    for bench, members in eligible.items():
        sample = sorted(members, key=lambda r: hashlib.sha256(("ch7-stage-diag-200-v1|" + r["id"]).encode()).digest())[:40]
        require({r["id"] for r in sample} == {i for i in rows if all_items[i]["benchmark"] == bench}, "Error panel sample")
    stats = defaultdict(Counter)
    for i, r in rows.items():
        require(r["grade"] == all_items[i]["grades"]["ours"], "Audited grade")
        require(r["note_parsed"], "Audited note failed to parse")
        for key in [all_items[i]["benchmark"], "All"]:
            stats[key]["parsed_notes"] += 1
            if r["category"] in {"syntax_or_execution", "stage2_no_query_other"}:
                stats[key]["syntax_execution_other_missing"] += 1
            stats[key][r["category"]] += 1
            if r["localization"]:
                stats[key][r["localization"]] += 1
            stats[key].update({k: int(v) for k, v in r["flags"].items()})
    return stats


def feedback(items):
    output = {}
    for arm, rs in by_group(records("feedback"), "arm").items():
        require(len(unique(rs)) == 2410, "MTQ trajectory coverage")
        c = Counter()
        for r in rs:
            g = r["grades"]
            require(items[r["id"]]["grades"][arm] == g[-1], "MTQ final grade")
            c["draft_correct"] += g[0] == "C"
            c["after_feedback_1"] += g[min(1, len(g) - 1)] == "C"
            c["final_correct"] += g[-1] == "C"
            c["rescued"] += g[0] != "C" and g[-1] == "C"
            c["lost"] += g[0] == "C" and g[-1] != "C"
            c["empty_triggered"] += r["empty_trigger"]
            c["correct_empty_triggered"] += r["empty_trigger"] and g[0] == "C"
            c["loss_to_length"] += bool(r["final_truncated"]) and g[0] == "C" and g[-1] != "C"
        output[arm] = c
    return output


def selection(items):
    votes = unique(records("historical_votes"))
    require(set(votes) == {i for i, r in items.items() if "band" in r}, "Vote coverage")
    for i, r in votes.items():
        v = r["votes"]
        require(len(v) == 7 and set(v.values()) <= {0, 1}, "Historical votes")
        n = sum(v.values())
        band = "hard" if n <= 2 else "easy" if n >= 6 else "middle"
        require(band == items[i]["band"] and v["cypher-ri"] == (items[i]["grades"]["ri"] == "C"), "OSDB historical vote")
    by_band = by_group(records("sampling_frame"), "band")
    quotas = {"hard": 1378, "middle": 1072, "easy": 1050}
    for band, quota in quotas.items():
        ranks = sorted(r["rank_sha256"] for r in by_band[band])
        selected = sorted(hashlib.sha256(("OSDB-STKG/20261130/stratified-v1|" + i).encode()).hexdigest()
                          for i in votes if items[i]["band"] == band)
        require(ranks[:quota] == selected, "Seeded challenge selection for " + band)
    return quotas


def intervention(items):
    result = {}
    intended = set()
    def rank(key):
        return hashlib.sha256(("ch7-causal-note-500-v1|" + key).encode()).digest()
    for b, rs in by_group(items.values(), "benchmark").items():
        graphs = by_group(rs, "graph")
        quotas = {g: 100 * len(group) // len(rs) for g, group in graphs.items()}
        order = sorted(graphs, key=lambda g: (-(100 * len(graphs[g]) % len(rs)), rank(b + g)))
        for g in order[:100 - sum(quotas.values())]:
            quotas[g] += 1
        for g, group in graphs.items():
            intended.update(sorted((r["id"] for r in group), key=rank)[:quotas[g]])
    for name in ("qwen", "thinking_off"):
        rows = unique(records(name))
        require(len(rows) == 500 and rows.keys() == intended, "Paired 500 panel")
        for i, r in rows.items():
            r["benchmark"] = items[i]["benchmark"]
        by_bench = by_group(rows.values(), "benchmark")
        require(all(len(rs) == 100 for rs in by_bench.values()), "Panel quotas")
        result[name] = {"counts": {b: summarize_scores(rs) for b, rs in by_bench.items()},
                        "all": summarize_scores(list(rows.values())),
                        "pairs": contrast_set(rows.values(), (("no_notes", "ours"), ("pure", "ours"), ("direct", "ours")))}
        if name == "qwen":
            result[name]["note_conditioned_terminal"] = Counter(r["note_conditioned_terminal"] or "issued" for r in rows.values())
            result[name]["strict_accepted"] = sum(r["strict_accepted"] for r in rows.values())
            result[name]["fence_accepted"] = sum(r["fence_accepted"] for r in rows.values())
    return result


def note_audit(items):
    rows = unique(records("note_flips"))
    expected = {i for i, r in items.items() if "band" in r and (r["grades"]["ours"] == "C") != (r["grades"]["no_notes"] == "C")}
    require(expected == rows.keys() and len(rows) == 397, "OSDB note audit coverage")
    output = {k: defaultdict(Counter) for k in ("category", "subtype", "outcome", "literal_only_in_wrong_query")}
    for i, r in rows.items():
        direction = "rescued" if items[i]["grades"]["ours"] == "C" else "harmed"
        require(direction == r["direction"], "OSDB note flip direction")
        for key in ("category", "subtype", "outcome"):
            output[key][r[key]][direction] += 1
        if r["wrong_arm_only_reference_literal"]:
            output["literal_only_in_wrong_query"][r["outcome"]][direction] += 1
    return output


def run():
    integrity()
    items = unique(records("items"))
    f = json.loads((DATA / "published_checks.json").read_bytes())
    groups = by_group(items.values(), "benchmark")
    require(tuple(len(groups[b]) for b in BENCHMARKS) == SIZES, "Benchmark denominators")
    for r in items.values():
        require(set(r["grades"]) == set(f["correct"]), "Item method coverage")
        for method, grade in r["grades"].items():
            allowed = {"C", "N"} if method == "ri" and "band" in r else {"C", "W", "M"}
            require(grade in allowed, "Unknown item outcome")
    repairs = attach_note_feedback(items)
    summary = {}
    expected_counts = dict(f["correct"], no_notes_fb=[1970, 1487, 1976, 1056, 2277])
    for m, expected in expected_counts.items():
        counts = [score(groups[b], m) for b in BENCHMARKS]
        require(counts == expected, "Benchmark numerator for " + m)
        summary[m] = {"correct_by_benchmark": counts, "total_correct": sum(counts),
                      "micro_pct": 100 * sum(counts) / len(items),
                      "macro_pct": statistics.mean(100 * c / n for c, n in zip(counts, SIZES))}
    allpairs = MATCHED + COMPONENT + NOTE_PAIRS + (("direct", "ours"), ("ours", "ours_five"))
    strata = selection(items)
    slices = {**by_group(groups["OSDB-STKG"], "band"), **by_group(groups["ZOGRASCOPE"], "split")}
    clusters = {}
    for j, b in enumerate(BENCHMARKS):
        ci = graph_bootstrap(groups[b])
        require(ci == f["graph_interval_endpoints"][j], "Interval endpoints for " + b + ": " + str(ci))
        clusters[b] = dict(graphs=len(by_group(groups[b], "graph")), matched_ci95=ci)
    exposed = unique(records("zog_development"))
    seen = Counter(items[i]["split"] for i in exposed)
    require(seen == {"IID": 71, "COMP": 95, "LEN": 114}, "Documented development cases")
    review = unique(records("cypherbench_panel_review"))
    require(len(review) == 17, "CB panel review")
    codes = defaultdict(Counter)
    for i, r in review.items():
        g = items[i]["grades"]
        direction = "rescued" if g["no_notes"] == "C" and g["direct"] != "C" else "lost"
        require((g["no_notes"] == "C") != (g["direct"] == "C"), "CB review discordance")
        codes[direction][r["feature"]] += 1
    panels = intervention(items)
    require(panels["qwen"]["note_conditioned_terminal"]["MODEL_OUTPUT_LENGTH"] == f["qwen_stage2_truncations"], "Qwen truncations")
    for b in BENCHMARKS:
        require(panels["qwen"]["counts"][b] == f["qwen"][b], "Qwen counts for " + b)
    return {"benchmark_order": BENCHMARKS, "accuracy": summary,
            "paired_changes": {b: contrast_set(rs, allpairs) for b, rs in dict(groups, All=list(items.values())).items()},
            "rule_attribution": rule_results(items.values()), "error_sample": error_audit(items),
            "feedback": feedback(items), "note_feedback": note_feedback_report(items, repairs),
            "cost": cost_results(items, f["cost"], repairs), "historical_strata": strata,
            "subsets": {s: dict(n=len(rs), correct=summarize_scores(rs), pairs=contrast_set(rs, MATCHED + COMPONENT)) for s, rs in slices.items()},
            "documented_zog_development": seen, "cypherbench_panel_review": codes,
            "bootstrap_pair_order": MATCHED, "graph_bootstrap": clusters, **panels, "osdb_note_flips": note_audit(items),
            "sealed_summary_only": {k: f[k] for k in ("one_time_schema_calls", "one_time_schema_tokens")}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write all recalculated cells and comparisons as JSON.")
    args = parser.parse_args()
    report = run()
    import importlib.util, sys
    def extension(name):
        spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    report["submission"] = extension("replay_submission").load_report(sys.modules[__name__])
    require(report["submission"] == json.loads((ROOT/"results/submission_replay.json").read_bytes()), "Submission replay mismatch")
    report["development_exposure"] = extension("replay_development_exposure").analyze(DATA/"items.jsonl.gz", DATA/"development_exposure.jsonl.gz")
    require(report["development_exposure"] == json.loads((ROOT/"results/development_subsets.json").read_bytes()), "Development replay mismatch")
    mtq_zr = report["submission"]["zero_row_policies"]["MindTheQuery"]
    require(mtq_zr["adaptive"]["K"] == 251 and mtq_zr["adaptive"]["valid"] == 172 and mtq_zr["adaptive"]["K"] - mtq_zr["adaptive"]["valid"] == 79,
            "MTQ Adaptive false-empty count (79 of 251)")
    require(mtq_zr["ours_adaptive"]["K"] == 209 and mtq_zr["ours_adaptive"]["valid"] == 166 and mtq_zr["ours_adaptive"]["K"] - mtq_zr["ours_adaptive"]["valid"] == 43,
            "MTQ Notes+Checks+Adaptive false-empty count (43 of 209)")
    zog_aud = report["development_exposure"]["zog_official_id_audit"]
    require(zog_aud["distinct_official_ids"] == 2652 and zog_aud["unexposed_distinct_official_ids"] == 2094 and zog_aud["unexposed_records"] == 2585,
            "ZOG deduplicated and unexposed denominators")
    require(zog_aud["checks_without_notes"] == {"R": 117, "H": 0, "net": 117} and zog_aud["checks_with_notes"] == {"R": 126, "H": 0, "net": 126},
            "ZOG 2,585 unexposed check gains and zero harm")
    report["table2"] = extension("replay_table2").run(ROOT)
    require(report["table2"] == json.loads((ROOT/"results/table2.json").read_bytes()), "Table 2 profile mismatch")
    report["lineage"] = extension("replay_lineage").run(ROOT)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8")
    print("Verified 15,371 items, 15 configurations, 12 item-level cost series, 200 audited errors,")
    print("three feedback trajectories per MTQ item, 397 OSDB flips, two 500-item panels and graph intervals.")
    print("Configuration            Correct     Micro     Macro")
    for m, r in report["accuracy"].items():
        print(f"{m:23} {r['total_correct']:7d} {r['micro_pct']:8.2f}% {r['macro_pct']:8.2f}%")
