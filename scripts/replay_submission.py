"""Replay the rerun cohort, isolated interventions, empty-result policies and figure data."""
import argparse
from collections import Counter
import gzip
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OSDB = "OSDB-STKG"
ARMS = ("ours_adaptive", "adaptive")
PAIRS = (
    ("no_notes_pure", "no_notes"), ("pure", "ours"),
    ("no_notes_pure", "pure"), ("no_notes", "ours"), ("no_notes_fb", "ours_fb"),
    ("no_notes", "no_notes_fb"), ("ours", "ours_fb"),
)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def records(path):
    with gzip.open(path, "rt", encoding="utf8") as stream:
        return list(map(json.loads, stream))


def summary(pairs):
    transition = Counter(pairs)
    gain = sum(n for (a, b), n in transition.items() if a != "C" and b == "C")
    loss = sum(n for (a, b), n in transition.items() if a == "C" and b != "C")
    n = sum(transition.values())
    return dict(n=n, gain=gain, loss=loss, net=gain-loss, changed_pct=100*(gain+loss)/n,
                transitions={a+">"+b: v for (a, b), v in sorted(transition.items())})


def reruns(core, items):
    rows = core.unique(core.records("cohort_2923_grades"))
    check(len(rows) == 2923, "rerun cohort coverage")
    for k, r in rows.items():
        item = items[k]
        check(item["grades"]["ours"] == r["new_notes_checks"] and
              item["grades"]["no_notes"] == r["released_sg_checks"] and
              item["benchmark"] == r["benchmark"], "rerun join")
    groups = dict(core.by_group(rows.values(), "benchmark"))
    groups["External_3"] = [r for r in rows.values() if r["benchmark"] != OSDB]
    groups["All_4"] = list(rows.values())
    return {a+" -> "+b: {g: summary((r[a], r[b]) for r in members) for g, members in groups.items()}
            for a, b in (("old_enhanced_direct", "new_enhanced_direct"),
                         ("old_notes_checks", "new_notes_checks"),
                         ("new_enhanced_direct", "new_notes_checks"),
                         ("released_sg_checks", "new_notes_checks"))}


def graph_intervals(core, groups):
    # Use the release's PCG64 stream and linear quantiles. Reinitialize per benchmark.
    result = {}
    for bank, rows in groups.items():
        clusters = core.by_group(rows, "graph")
        vectors = []
        for g in sorted(clusters):
            c = clusters[g]
            vectors.append([len(c)] + [core.score(c, b)-core.score(c, a) for a, b in PAIRS])
        width = len(vectors)
        points = [100 * value / len(rows) for value in list(map(sum, zip(*vectors)))[1:]]
        intervals = [None for _ in PAIRS]
        if width > 1:
            rng = core.graph_draws(width)
            draws = [[] for _ in PAIRS]
            for _ in range(10000):
                totals = list(map(sum, zip(*(vectors[next(rng)] for _ in range(width)))))
                for series, net in zip(draws, totals[1:]):
                    series.append(100 * net / totals[0])
            for i, series in enumerate(draws):
                series.sort()
                intervals[i] = [round(core.quantile(series, p), 2) for p in (0.025, 0.975)]
        result[bank] = {"graphs": width, "items": len(rows),
                        "contrasts": {a+" -> "+b: {"point_pp": round(x, 2), "ci95_pp": ci}
                                      for (a, b), x, ci in zip(PAIRS, points, intervals)}}
    return {"seed": 20261205, "draws": 10000, "by_benchmark": result}


def effects(core, groups, costs, repairs):
    result = {}
    # Unchecked variants share the generation calls of their checked counterpart.
    same_calls = {"no_notes_pure": "no_notes", "pure": "ours"}
    for a, b in PAIRS:
        aa, bb = same_calls.get(a, a), same_calls.get(b, b)
        for name, members in groups.items():
            stat = summary((r["grades"][a], r["grades"][b]) for r in members)
            def calls(k, arm):
                if arm == "no_notes_fb":
                    correction = repairs.get(k, {}).get("no_notes_repair")
                    return costs[k]["usage"]["no_notes"][0] + (len(correction["sends"]) if correction else 0)
                return costs[k]["usage"][arm][0]
            delta = sum(calls(r["id"], bb)-calls(r["id"], aa) for r in members)
            stat.update(extra_physical_sends=delta, ce_per_1000=round(1000*stat["net"]/delta, 1) if delta else None)
            result.setdefault(a+" -> "+b, {})[name] = stat
    return result


def zero_rows(core, items):
    paths = {k: {a: [] for a in ARMS} for k in ("Text2GQL", "MindTheQuery", "healthcare", "wwc", "bloom50")}
    mtq = core.records("feedback")
    seen = set()
    for r in mtq:
        a = r["arm"]
        if a not in ARMS:
            continue
        k = r["id"]
        check((a, k) not in seen, "duplicate MTQ trajectory")
        seen.add((a, k))
        check(items[k]["grades"][a] == r["grades"][-1], "MTQ terminal grade")
        if r["empty_trigger"]:
            for group in ("MindTheQuery", items[k]["graph"]):
                paths[group][a].append((r["grades"], bool(r["final_truncated"]), 0))
    check(len(seen) == 4820, "MTQ coverage")
    t2 = core.unique(records(core.ROOT/"text2gql"/"trajectories.jsonl.gz"))
    check(len(t2) == 3783, "Text2GQL coverage")
    fingerprints = {(r["id"],r["arm"],r["turn"]):r for r in records(core.ROOT/"text2gql"/"repair_fingerprints.jsonl.gz")}
    for k, r in t2.items():
        for a in ARMS:
            history = r[a]
            check(items[k]["grades"][a] == history["grades"][-1], "Text2GQL terminal grade")
            for j, turn in enumerate(history["repairs"]):
                if turn["trigger"] == "empty_result":
                    terminal = fingerprints[k,a,len(history["repairs"])]
                    no_query = terminal["after_query_sha"] is None
                    check(not no_query or terminal["attempts"][-1]["finish"] == "length", "undelivered Text2GQL repair")
                    paths["Text2GQL"][a].append((history["grades"][j:], no_query, j))
                    break
    result = {}
    for group, arms in paths.items():
        result[group] = {}
        for a, cases in arms.items():
            count = Counter()
            trajectories = Counter()
            for gr, truncated, first in cases:
                check(gr[0] in ("W","C") and len(gr) in (2,3), "invalid zero-row decision")
                last_exec = next(v for v in reversed(gr) if v in ("W","C"))
                # A delivered query that scored M is not a terminal cutoff.
                apply = truncated and gr[-1] == "M"
                fallback_grade = last_exec if apply else gr[-1]
                count["fallback_applied"] += apply
                check(not (gr[0]=="C" and gr[-1]=="M") or truncated, "unattributed missing loss")
                trajectories[">".join(gr)] += 1
                count["valid"] += gr[0] == "C"
                count["gain"] += gr[0] == "W" and gr[-1] == "C"
                count["rewrite_loss"] += gr[0] == "C" and gr[-1] == "W"
                count["cutoff_loss"] += gr[0] == "C" and gr[-1] == "M"
                count["fallback_gain"] += gr[0] == "W" and fallback_grade == "C"
                count["fallback_loss"] += gr[0] == "C" and fallback_grade != "C"
                count["turns"] += len(gr)-1
                count["first_empty_after_turn0"] += first > 0
            n = len(cases)
            net = count["gain"]-count["rewrite_loss"]-count["cutoff_loss"]
            fb = count["fallback_gain"]-count["fallback_loss"]
            valid = count["valid"]
            result[group][a] = dict(K=n, **count, net=net, fallback_net=fb,
                rho=valid/n, r=count["gain"]/(n-valid) if n>valid else None,
                h_t=count["cutoff_loss"]/valid if valid else None,
                h_s=count["rewrite_loss"]/valid if valid else None,
                ce_turn=1000*net/count["turns"], fallback_ce_turn=1000*fb/count["turns"],
                trajectories=dict(sorted(trajectories.items())))
    return result


def reference_summary(core, items):
    data = json.loads((core.DATA/"reference_empty_ids.json").read_bytes())
    empty = set(data["empty_ids"])
    check(len(empty)==len(data["empty_ids"]) and empty <= items.keys(), "empty-reference ID coverage")
    groups = dict(core.by_group(items.values(), "benchmark"))
    groups.update(core.by_group(groups["MindTheQuery"], "graph"))
    return {g: {"n": len(rows), "empty_references": sum(r["id"] in empty for r in rows)} for g, rows in groups.items()}


def example_check(core, items):
    cases = json.loads((core.DATA/"fig1_receipt_index.json").read_bytes())
    source = core.unique(records(core.ROOT/"text2gql"/"trajectories.jsonl.gz"))
    fingerprints = {(r["id"],r["arm"],r["turn"]):r for r in records(core.ROOT/"text2gql"/"repair_fingerprints.jsonl.gz")}
    mtq = {(r["id"], r["arm"]):r for r in core.records("feedback")}
    ans = {}
    for case in cases["examples"]:
        k = case["id"]
        check(items[k]["snapshot"] == case["snapshot"], "figure 1 snapshot")
        ans[k] = {}
        for a in ARMS:
            turns = case["arms"][a]["turns"]
            gr = [r["grade"] for r in turns]
            if k in source:
                check(gr == source[k][a]["grades"] and source[k][a]["repairs"][0]["trigger"] == "empty_result", "figure 1 T2 history")
                f = fingerprints[k,a,1]
                check(turns[0]["query_sha256"] == f["before_query_sha"] and turns[1]["query_sha256"] == f["after_query_sha"], "figure 1 T2 prediction fingerprints")
                check(f["attempts"][0]["response_sha"] == case["arms"][a]["repair_attempts"][0]["response_sha"], "figure 1 T2 receipt")
            else:
                row = mtq[k,a]
                check(row["grades"] == gr and row["empty_trigger"] and row["final_truncated"], "figure 1 MTQ history")
                check(turns[0]["reference_rows"] == 0 and all(t["finish"] == "length" for t in turns[1]["attempts"]), "figure 1 MTQ receipts")
            check(turns[0]["observed_rows"] == 0 and items[k]["grades"][a] == gr[-1], "figure 1 endpoints")
            ans[k][a] = {"grades":gr,"observed_rows":[r.get("observed_rows") for r in turns]}
    return ans


def load_report(core):
    items = core.unique(core.records("items"))
    repairs = core.attach_note_feedback(items)
    groups = dict(core.by_group(items.values(), "benchmark"))
    cost = core.unique(core.records("cost"))
    ext = [r for r in items.values() if r["benchmark"] != OSDB]
    aggregate = {"Ext-4":ext, OSDB:groups[OSDB], "All-5":list(items.values())}
    call_stats = core.cost_results(items, json.loads((core.DATA/"published_checks.json").read_bytes())["cost"], repairs)
    frame = Counter(r["band"] for r in core.records("sampling_frame"))
    osdb = core.by_group(groups[OSDB], "band")
    scoreboard = {}
    panel = {}
    for arm in ("ri","filter","direct","enhanced_direct","no_notes","ours","dynamic","ours_five","direct_fb","no_notes_fb","ours_fb","adaptive","ours_adaptive"):
        row = {g: dict(correct=core.score(rs,arm), n=len(rs)) for g,rs in {**groups,**aggregate}.items()}
        row["OSDB-Rw_pct"] = 100*sum(frame[b]*core.score(rs,arm)/len(rs) for b,rs in osdb.items())/sum(frame.values())
        scoreboard[arm] = row
    for f in ("qwen", "qwen38_27b", "glm_flash", "thinking_off"):
        rs = core.records(f)
        check(len(core.unique(rs))==500, "secondary panel coverage")
        panel[f] = {k: core.score(rs, k) for k in rs[0]["grades"]}
    return dict(setup_calls=json.loads((core.DATA/"published_checks.json").read_bytes())["one_time_schema_calls"],
        reference_counts=reference_summary(core,items), rerun_cohort=reruns(core,items), accuracy=scoreboard,
        isolated_interventions=effects(core,aggregate,cost,repairs), graph_cluster_intervals=graph_intervals(core,groups),
        zero_row_policies=zero_rows(core,items), receipt_examples=example_check(core,items), secondary_panels=panel,
        cost_points={k:{field:v[field] for field in ("correct","n","observed_tokens","missing","calls")} for k,v in call_stats.items()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path)
    p.add_argument("--figures",type=Path,help="Render Figures 3–6 as PDFs (Matplotlib).")
    args = p.parse_args()
    spec = importlib.util.spec_from_file_location("frozen_replay",ROOT/"reproduce.py")
    core = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(core)
    result = load_report(core)
    expected = ROOT/"results"/"submission_replay.json"
    check(result == json.loads(expected.read_bytes()), "published replay differs")
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf8")
    if args.figures:
        spec = importlib.util.spec_from_file_location("figures",Path(__file__).with_name("plot_submission.py"))
        plot = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(plot)
        plot.render(result,args.figures)
    print("Verified cohort, seven clustered contrasts, five zero-row groups, receipt examples and figure values.")

if __name__ == "__main__":
    main()
