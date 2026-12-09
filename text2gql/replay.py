"""Recompute the Text2GQL paired two-turn analysis using the Python standard library."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import hashlib
import re

HERE = Path(__file__).resolve().parent
ARMS = ("ours_adaptive", "adaptive")
TRIGGERS = ("EXPLAIN_ERROR", "QUERY_ERROR", "empty_result")


PINS = {
    "repair_fingerprints.jsonl.gz": "d885704760b9ca06d4181edd20ede3b5772b7942d611aaff4799919fc08f502d",
    "trajectories.jsonl.gz": "ddc6227442f987c8f5f01f7a16e04c2d2023001db5c38c603c4201846a1d1af8",
}


def score(arm, turn):
    grades = arm["grades"]
    return grades[min(turn, len(grades) - 1)]


def groups(rows, arm):
    result = {}
    for trigger in TRIGGERS:
        subset = [r[arm] for r in rows if r[arm]["repairs"] and r[arm]["repairs"][0]["trigger"] == trigger]
        result[trigger] = {
            "first_triggered": len(subset),
            "rescued_by_final": sum(score(a, 0) != "C" and score(a, 2) == "C" for a in subset),
            "lost_by_final": sum(score(a, 0) == "C" and score(a, 2) != "C" for a in subset),
        }
    return result


def arm_counts(rows, name, other):
    arms = [r[name] for r in rows]
    repairs = [t for a in arms for t in a["repairs"]]
    changes = []
    for start, end in [(0, 1), (1, 2), (0, 2)]:
        changes.append({
            "from": start, "to": end,
            "gained": sum(score(a, start) != "C" and score(a, end) == "C" for a in arms),
            "lost": sum(score(a, start) == "C" and score(a, end) != "C" for a in arms),
        })
    return {
        "scores_by_turn": [dict(sorted(Counter(score(a, t) for a in arms).items())) for t in range(3)],
        "flips": changes, "first_repair_origins": sum(bool(a["repairs"]) for a in arms),
        "correct_drafts_sent_to_repair": sum(bool(a["repairs"]) and score(a, 0) == "C" for a in arms),
        "logical_repairs": len(repairs), "physical_send_references": sum(t["sends"] for t in repairs),
        "all_repair_triggers": dict(sorted(Counter(t["trigger"] for t in repairs).items())),
        "by_first_trigger": groups(rows, name),
        "final_rescues_already_correct_in_other_draft": sum(score(r[name], 0) != "C" and score(r[name], 2) == "C"
                                                             and score(r[other], 0) == "C" for r in rows),
    }


def load_data(path):
    with gzip.open(path, "rt", encoding="utf8") as stream:
        rows = [json.loads(line) for line in stream]
    keys = {r["id"] for r in rows}
    if len(keys) != len(rows) or len(keys) != 3783:
        raise ValueError("Expected 3,783 unique Text2GQL items")
    for r in rows:
        if not r["id"].startswith("text2gql:"):
            raise ValueError("Unexpected benchmark")
        for name in ARMS:
            a = r[name]
            if len(a["grades"]) != len(a["repairs"]) + 1 or len(a["grades"]) not in (1, 2, 3):
                raise ValueError("Invalid number of turns for " + r["id"])
            if not all(x in {"C", "W", "M"} for x in a["grades"]):
                raise ValueError("Unknown grade")
            if any(t["trigger"] not in TRIGGERS or t["sends"] not in (1, 2) for t in a["repairs"]):
                raise ValueError("Invalid observed trigger or attempt count")
    return rows


def summarize(rows):
    by_arm = {a: arm_counts(rows, a, b) for a, b in (ARMS, ARMS[::-1])}
    by_first_trigger = {}
    for name, first, second in (("both", True, True), ("adaptive_only", False, True),
                                ("ours_only", True, False), ("neither", False, False)):
        subset = [r for r in rows if (bool(r[ARMS[0]]["repairs"]), bool(r[ARMS[1]]["repairs"])) == (first, second)]
        by_first_trigger[name] = {"n": len(subset)}
        for a, b in (ARMS, ARMS[::-1]):
            gains = [r for r in subset if score(r[a], 0) != "C" and score(r[a], 1) == "C"]
            by_first_trigger[name][a] = {"turn1_gains": len(gains),
                                         "already_correct_in_other_draft": sum(score(r[b], 0) == "C" for r in gains)}
    margins = []
    for t in range(3):
        unique = {a: sum(score(r[a], t) == "C" and score(r[b], t) != "C" for r in rows)
                  for a, b in (ARMS, ARMS[::-1])}
        margins.append({"budget": t, "only_correct": unique, "ours_minus_adaptive": unique["ours_adaptive"] - unique["adaptive"]})
    diff_by_trigger = {k: by_arm["adaptive"]["by_first_trigger"][k]["rescued_by_final"] -
                          by_arm["ours_adaptive"]["by_first_trigger"][k]["rescued_by_final"] for k in TRIGGERS}
    return {"n": len(rows), "protocol": "same", "arms": by_arm, "paired_margins": margins,
            "first_repair_opportunity": by_first_trigger,
            "distinct_items_entering_repair": sum(any(r[a]["repairs"] for a in ARMS) for r in rows),
            "adaptive_minus_ours_rescues_by_first_trigger": diff_by_trigger,
            "total_logical_repairs": sum(x["logical_repairs"] for x in by_arm.values()),
            "total_physical_send_references": sum(x["physical_send_references"] for x in by_arm.values())}


def check(ok, label):
    if not ok:
        raise ValueError(label)


def key(record):
    return record['id'], record['arm'], record['turn']


def verify_fingerprints(rows, traj, cohort):
    check(len(traj) == len({r['id'] for r in traj}) == 3783, 'trajectory cohort')
    ix = {key(r): r for r in rows}
    check(len(ix) == len(rows) == 1063, 'repair key uniqueness')
    seen = set()
    totals = Counter()
    hex64 = re.compile('[0-9a-f]{64}')
    for item in traj:
        for arm in ARMS:
            previous = None
            for n, repair in enumerate(item[arm]['repairs'], start=1):
                k = (item['id'], arm, n)
                row = ix[k]
                check(row['snapshot_sha'] == cohort[item['id']]['snapshot'], f'snapshot {k}')
                seen.add(k)
                attempts = row['attempts']
                digests = [v for field, v in row.items() if field.endswith('_sha') and field != 'after_query_sha']
                if row['after_query_sha'] is not None:
                    digests.append(row['after_query_sha'])
                if n == 2:
                    check(previous is not None and previous == row['before_query_sha'], f'query chain {k}')
                    totals['adjacent_repairs_verified'] += 1
                check(row['trigger_class'] == ('legal_empty' if repair['trigger'] == 'empty_result' else 'target_error'), f'trigger {k}')
                check(repair['sends'] == len(attempts) and 1 <= len(attempts) <= 2, f'attempt count {k}')
                for i, a in enumerate(attempts, start=1):
                    check(a['attempt'] == i and a['logical_request_sha'] == row['request_file_sha'], f'logical request {k}')
                    check(a['http'] == 200 and a['finish'] in ('stop', 'length'), f'physical outcome {k}')
                    if i == 2:
                        check(attempts[0]['finish'] == 'length', f'resend eligibility {k}')
                    digests.extend([a['logical_request_sha'], a['response_sha']])
                    if a['wire_request_sha'] is not None:
                        totals['wire_digests'] += 1
                        digests.append(a['wire_request_sha'])
                    totals['physical_send_refs'] += 1
                check(all(isinstance(d, str) and hex64.fullmatch(d) for d in digests), f'hash syntax {k}')
                check((row['after_query_sha'] is None) == (attempts[-1]['finish'] == 'length'), f'query delivery {k}')
                if row['after_query_sha'] is None:
                    check(item[arm]['grades'][n] == 'M', f'missing delivery grade {k}')
                    totals['undelivered_after_length'] += 1
                previous = row['after_query_sha']
                totals[arm + '_repairs'] += 1
    check(seen == set(ix), 'unjoined repair records')
    return dict(sorted(totals.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write the verified report to this JSON file.")
    opts = parser.parse_args()
    for name, expected in PINS.items():
        check(hashlib.sha256((HERE / name).read_bytes()).hexdigest() == expected, "file digest " + name)

    rows = load_data(HERE / "trajectories.jsonl.gz")
    with gzip.open(HERE.parent / "data/items.jsonl.gz", "rt", encoding="utf-8") as stream:
        subset = [r for r in map(json.loads, stream) if r["benchmark"] == "Text2GQL"]
    cohort = {r["id"]: r for r in subset}
    check(len(cohort) == len(subset) == len(rows), "public cohort size")
    check(set(cohort) == {r["id"] for r in rows}, "public cohort identities")
    for row in rows:
        item = cohort[row["id"]]
        check(item["graph"] == row["graph"], "graph for " + row["id"])
        for arm in ARMS:
            check(item["grades"][arm] == score(row[arm], 2), "terminal " + arm + " " + row["id"])
    report = summarize(rows)
    check(report == json.loads((HERE / "expected.json").read_text(encoding="utf-8")), "expected summary")

    with gzip.open(HERE / "repair_fingerprints.jsonl.gz", "rt", encoding="utf-8") as stream:
        joined = verify_fingerprints(list(map(json.loads, stream)), rows, cohort)
    check(joined["physical_send_refs"] == report["total_physical_send_references"], "physical send references")
    report["verified_terminal_grades"] = len(rows) * len(ARMS)
    report["repair_fingerprints"] = joined
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if opts.output:
        with opts.output.open("w", encoding="utf-8", newline="\n") as output:
            output.write(payload)
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
