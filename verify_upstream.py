"""Verify published question locators against locally acquired upstream files."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path


PACKAGE = Path(__file__).resolve().parent
DATA = PACKAGE / "data"
ZOG_SPLIT_FILES = {
    "IID": ("data/ids_iid_test.txt", "2176d38f02ea682538aeaca5d0f25903c20f47379abe1d6ef078b7dae742fbaf"),
    "COMP": ("data/ids_compositional_test.txt", "eadfaa7bedb21e178bcb17cce693abf522204ea3a90320df7daac5bdd45eddf9"),
}


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read_rows(name):
    with gzip.open(DATA / name, "rt", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def checked_bytes(root, name, expected):
    path = (root / name).resolve()
    path.relative_to(root.resolve())
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"File digest differs: {name}. Check the revision and line endings.")
    return data


def verify(label, root, items, locators):
    expected = {key for key, item in items.items() if item["benchmark"] == label}
    grouped = defaultdict(list)
    seen = set()
    for loc in locators:
        key = loc["id"]
        if key not in expected:
            continue
        if key in seen:
            raise ValueError(f"Duplicate locator: {key}")
        seen.add(key)
        grouped[loc["source_file"]].append(loc)
    if seen != expected:
        raise ValueError(f"Incomplete locator coverage for {label}")

    splits = {}
    if label == "ZOGRASCOPE":
        for split, (name, sha) in ZOG_SPLIT_FILES.items():
            splits[split] = set(checked_bytes(root, name, sha).decode("utf-8").split())

    for name, group in sorted(grouped.items()):
        hashes = {row["source_sha256"] for row in group}
        if len(hashes) != 1:
            raise ValueError(f"Inconsistent file hashes: {name}")
        data = checked_bytes(root, name, hashes.pop())
        if label == "MindTheQuery":
            rows = json.loads(data)
        else:
            rows = {}
            for row in csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")):
                if row["id"] in rows:
                    raise ValueError(f"Duplicate official ID in {name}: {row['id']}")
                rows[row["id"]] = row
        for loc in group:
            item = items[loc["id"]]
            if label == "MindTheQuery":
                index = loc["json_index_0based"]
                if not 0 <= index < len(rows):
                    raise ValueError(f"Invalid row index: {loc['id']}")
                question = rows[index]["NL Question"]
            else:
                official_id = loc["official_id"]
                row = rows[official_id]
                if name.endswith("length_test_v1.csv"):
                    split = "LEN"
                else:
                    memberships = [key for key, ids in splits.items() if official_id in ids]
                    if len(memberships) != 1:
                        raise ValueError(f"Ambiguous split: {loc['id']}")
                    split = memberships[0]
                if (official_id, row["template_id"], split) != (
                    item["official_id"], item["template_id"], item["split"]
                ):
                    raise ValueError(f"Official metadata differs: {loc['id']}")
                question = row["nl"]
            if digest(question.encode("utf-8")) != item["question_sha256"]:
                raise ValueError(f"Question digest differs: {loc['id']}")
    print(f"{label}: verified {len(seen):,} frozen questions across {len(grouped)} question files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mindthequery", type=Path, help="Mind-the-Query repository root")
    parser.add_argument("--zograscope", type=Path, help="ZOGRASCOPE repository root")
    args = parser.parse_args()
    if not (args.mindthequery or args.zograscope):
        parser.error("supply at least one local upstream repository")
    locators = list(read_rows("upstream_locations.jsonl.gz"))
    items = {item["id"]: item for item in read_rows("items.jsonl.gz")}
    if any(loc["id"] not in items for loc in locators):
        raise ValueError("Locator refers to an item outside the frozen ledger")
    for label, root in (("MindTheQuery", args.mindthequery), ("ZOGRASCOPE", args.zograscope)):
        if root:
            verify(label, root, items, locators)


if __name__ == "__main__":
    main()
