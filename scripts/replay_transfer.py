"""Recompute the cross-model panel, GLM resource accounting and retrospective routing."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parents[1] / "data"
BANKS = ("CypherBench", "Text2GQL", "MindTheQuery", "ZOGRASCOPE", "OSDB-STKG")
THRESHOLDS = (512, 768, 1100, 1536, 2048, 3072, 4096, 5120, 6144, 8192)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_rows(directory, name):
    with gzip.open(directory / (name + ".jsonl.gz"), "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def by_id(rows):
    keyed = {row["id"]: row for row in rows}
    check(len(rows) == len(keyed), "duplicate item ID")
    return keyed


def pair(outcomes):
    wins = losses = count = 0
    for new, old in outcomes:
        wins += new == "C" and old != "C"
        losses += new != "C" and old == "C"
        count += 1
    discordant = wins + losses
    p = min(1, 2 * sum(math.comb(discordant, i) for i in range(min(wins, losses) + 1)) / 2 ** discordant)
    return {"n": count, "gains": wins, "losses": losses, "net": wins - losses, "mcnemar_p": p}


def compare(rows, new, old):
    return pair((r["grades"][new], r["grades"][old]) for r in rows)


def describe(values):
    values = sorted(v for v in values if v is not None)
    if not values:
        return {"n": 0, "median": None, "p95": None, "max": None}
    return {"n": len(values), "median": median(values), "p95": values[math.ceil(.95 * len(values)) - 1], "max": values[-1]}


def summarize_panel(rows, bank_for):
    arms = list(rows[0]["grades"])
    check(all(set(row["grades"]) == set(arms) and set(row["grades"].values()) <= set("CWM") for row in rows),
          "invalid grades")
    counts = {}
    for bank in (*BANKS, "All"):
        group = [r for r in rows if bank == "All" or bank_for[r["id"]] == bank]
        check(len(group) == (500 if bank == "All" else 100), "incorrect panel denominator")
        counts[bank] = {arm: {g: sum(r["grades"][arm] == g for r in group) for g in "CWM"} for arm in arms}
    checks = [("enhanced_direct", "direct"), ("ours", "pure"), ("ours", "no_notes")]
    if "no_notes_pure" in arms:
        checks.append(("no_notes", "no_notes_pure"))
    if "A1_ours" in arms:
        checks += [(prefix + "_ours", prefix + "_pure") for prefix in ("A1", "A2", "B1", "B2")]
        checks += [("A1_ours", "ours"), ("A2_ours", "A1_ours"), ("A2_ours", "no_notes"),
                   ("B1_ours", "A1_ours"), ("B1_ours", "no_notes"), ("B2_ours", "B1_ours")]
    return {"scores": counts, "pairs": {new + "/" + old: compare(rows, new, old) for new, old in checks}}


def usage(rows):
    stages, elapsed = defaultdict(list), defaultdict(list)
    for row in rows:
        s = row["stages"]
        a = [k for k in ("with_notes", "a_extra_l2") if k in s]
        b = ["b_l2"] if "b_l2" in s else []
        check(len(a) == (row["a_mode"] != "invalid") and len(b) == (row["b_mode"] != "invalid"),
              "GLM admission disagrees with L2 receipt")
        check(("a_extra_l2" in s) == (row["a_mode"] == "bare"), "GLM intervention cohort mismatch")
        routes = {"A_L1": ["intent"], "A_L2": a, "B_L1": ["b_l1"], "B_L2": b,
                  "Direct": ["direct"], "NoNotes": ["no_notes"],
                  "Frozen": ["intent"] + (["with_notes"] if "with_notes" in s else []),
                  "A1": ["intent"] + a, "A2": ["intent"] + (a or ["no_notes"]),
                  "B1": ["b_l1"] + b, "B2": ["b_l1"] + (b or ["no_notes"])}
        if a and b:
            routes.update(A_matched_L2=a, B_matched_L2=b)
        for name, keys in routes.items():
            receipts = [s[k]["calls"] for k in keys]
            stages[name].extend(receipts)
            times = [call["seconds"] for calls in receipts for call in calls]
            if times and all(t is not None for t in times):
                elapsed[name].append(sum(times))
    out = {}
    for name, stages_in_route in stages.items():
        sends = [call for calls in stages_in_route for call in calls]
        finals = [calls[-1] for calls in stages_in_route]
        prompt, output, reason = [sum(c[k] for c in sends if c[k] is not None) for k in ("prompt", "output", "reason")]
        countable = sum(c["output"] for c in sends if c["reason"] is not None)
        out[name] = {"logical_stages": len(finals), "physical_calls": len(sends), "prompt": prompt, "output": output,
                     "reasoning": reason, "total": prompt + output, "reasoning_share": reason / countable if countable else None,
                     "recorded_list_cny": (.8 * prompt + 2.8 * output) / 1_000_000,
                     "missing_usage": sum(c["output"] is None for c in sends),
                     "missing_reasoning": sum(c["reason"] is None for c in sends),
                     "final_output": describe(c["output"] for c in finals),
                     "above_1100": sum(c["output"] is not None and c["output"] > 1100 for c in finals),
                     "truncated_sends": sum(c["finish"] == "length" for c in sends),
                     "final_truncated": sum(c["finish"] == "length" for c in finals),
                     "cumulative_http_seconds": describe(elapsed[name])}
    return out


def last_length(row):
    return row["stages"]["b_l1"]["calls"][-1]["output"]


def retrospective(rows):
    lengths = [last_length(row) for row in rows]
    check(all(isinstance(v, int) and 0 <= v <= 8192 for v in lengths), "B L1 output length unavailable")
    bucket_arms = ("direct", "no_notes", "A1_ours", "A2_ours", "B1_ours")
    buckets = []
    for low, high in ((-1, 1100), (1100, 2048), (2048, 4096), (4096, 8192)):
        group = [r for r, n in zip(rows, lengths) if low < n <= high]
        counts = {k: sum(r["grades"][k] == "C" for r in group) for k in bucket_arms}
        buckets.append({"lower_exclusive": low, "upper_inclusive": high, "n": len(group), "correct": counts})
    replay = {}
    for cap in THRESHOLDS:
        kept = [n <= cap for n in lengths]
        saved = [r["grades"]["B1_ours"] if k else r["grades"]["no_notes"] for r, k in zip(rows, kept)]
        delivered = sum(r["grades"]["B1_ours"] == "C" and k for r, k in zip(rows, kept))
        replay[cap] = {"retained": sum(kept), "fail_closed_correct": delivered, "fail_open_correct": saved.count("C"),
                       "fallback_correct": saved.count("C") - delivered,
                       "vs_no_notes": pair((g, r["grades"]["no_notes"]) for g, r in zip(saved, rows)),
                       "vs_measured_B1": pair((g, r["grades"]["B1_ours"]) for g, r in zip(saved, rows)),
                       "hypothetical_last_l1_output_fraction_trimmed": sum(max(0, n - cap) for n in lengths) / sum(lengths)}
    return buckets, replay


def gate(rows):
    counts = Counter()
    for r in rows:
        counts["native"] += r["strict_accepted"]
        counts["additional_after_strip"] += r["fence_accepted"] and not r["strict_accepted"]
        counts["all_admitted"] += r["fence_accepted"]
        counts["l1_truncated"] += r["note_finish"] == "length"
    return dict(counts)


def feedback_boundary(directory, master):
    trajectories = defaultdict(list)
    for row in read_rows(directory, "feedback"):
        trajectories[row["arm"]].append(row)
    evidence = {}
    mtq = {key for key, row in master.items() if row["benchmark"] == "MindTheQuery"}
    for arm, rows in trajectories.items():
        check(set(by_id(rows)) == mtq and len(mtq) == 2410, "MindTheQuery trajectory coverage")
        check(all(row["grades"][-1] == master[row["id"]]["grades"][arm] for row in rows), "feedback grade mismatch")
        evidence[arm] = {
            "draft_correct": sum(row["grades"][0] == "C" for row in rows),
            "final_correct": sum(row["grades"][-1] == "C" for row in rows),
            "draft_to_final": pair((row["grades"][-1], row["grades"][0]) for row in rows),
            "empty_triggered": sum(row["empty_trigger"] for row in rows),
            "correct_empty_triggered": sum(row["empty_trigger"] and row["grades"][0] == "C" for row in rows),
            "C_C_M_final_truncations": sum(row["grades"] == ["C", "C", "M"] and row["final_truncated"] for row in rows)
        }
    cost = by_id(read_rows(directory, "cost"))
    check(cost.keys() == master.keys() and len(cost) == 15371, "main five-bank cost coverage")
    extra = sum(row["usage"]["ours_fb"][0] - row["usage"]["ours"][0] for row in cost.values())
    corpus = compare(master.values(), "ours_fb", "ours")
    check((extra, corpus["gains"], corpus["losses"]) == (215, 83, 0), "error-only feedback mismatch")
    return {"five_bank_error_only": corpus, "five_bank_extra_calls": extra, "mindthequery": evidence}


def run(directory):
    master = by_id(read_rows(directory, "items"))
    data = {name: read_rows(directory, filename) for name, filename in
            (("Qwen4", "qwen"), ("Qwen3.8", "qwen38_27b"), ("GLM", "glm_flash"))}
    ids = set(by_id(data["Qwen4"]))
    check(len(ids) == 500 and ids <= master.keys(), "frozen panel membership mismatch")
    bank = {i: master[i]["benchmark"] for i in ids}
    for name, rows in data.items():
        check(set(by_id(rows)) == ids, name + " ID mismatch")
    glm = data["GLM"]
    check(all(bank[r["id"]] == r["bench"] for r in glm), "incorrect GLM benchmark label")
    panels = {name: summarize_panel(rows, bank) for name, rows in data.items()}
    expected = {"Qwen4": [222, 240, 269, 255, 269], "Qwen3.8": [218, 221, 232, 234, 241],
                "GLM": [260, 262, 278, 243, 245]}
    for name, targets in expected.items():
        overall = panels[name]["scores"]["All"]
        check([overall[k]["C"] for k in ("direct", "enhanced_direct", "no_notes", "pure", "ours")] == targets,
              name + " original results disagree")
    scores = panels["GLM"]["scores"]["All"]
    check([scores[k]["C"] for k in ("A1_ours", "A2_ours", "B1_ours", "B2_ours")] == [275, 279, 274, 274],
          "GLM intervention results disagree")
    admission = {name: gate(data[name]) for name in ("Qwen4", "Qwen3.8")}
    admission["GLM_A"] = dict(Counter(r["a_mode"] for r in glm))
    admission["GLM_B"] = dict(Counter(r["b_mode"] for r in glm))
    accepted = [r for r in glm if r["a_mode"] in ("strict", "fence")]
    rejected = [r for r in glm if r["a_mode"] in ("bare", "invalid")]
    admission["frozen_admitted_notes_vs_no_notes"] = compare(accepted, "ours", "no_notes")
    admission["frozen_rejected_notes_vs_no_notes"] = compare(rejected, "ours", "no_notes")
    admission["A2_fallback_grades"] = dict(Counter(r["grades"]["no_notes"] for r in glm if r["a_mode"] == "invalid"))
    check(all(r["stages"]["intent"]["calls"][-1]["finish"] == "stop" for r in rejected), "non-normal A rejection")
    check(len(accepted) == 429 and len(rejected) == 71, "baseline GLM gate mismatch")
    resources = usage(glm)
    buckets, routing = retrospective(glm)
    check([b["n"] for b in buckets] == [213, 180, 77, 30], "incorrect GLM length buckets")
    check(routing[2048]["fail_open_correct"] == 281 and routing[8192]["fail_open_correct"] == 274, "replay differs")
    check(resources["A_L2"]["missing_usage"] == resources["B_L2"]["missing_usage"] == 1, "unexpected usage coverage")
    check(resources["B1"]["total"] == 6616059 and resources["B1"]["physical_calls"] == 1047, "B usage mismatch")
    return {"models": panels, "parser_admission": admission, "glm_usage": resources,
            "glm_length_buckets": buckets, "retrospective_thresholds": routing,
            "feedback_boundary": feedback_boundary(directory, master)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, help="write JSON here (default: stdout)")
    args = parser.parse_args()
    result = json.dumps(run(args.data_dir), indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
