"""Recompute benchmark profiles and optionally audit locally supplied source rows."""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path
from statistics import median


BANKS = ("CypherBench", "Text2GQL", "MindTheQuery", "ZOGRASCOPE", "OSDB-STKG")
FUNCTIONS = ("COUNT", "SUM", "AVG", "MIN", "MAX")
MASK = re.compile(
    r"""//[^\n]*|/\*.*?\*/|'(?:\\.|''|[^'\\])*'|"(?:\\.|""|[^"\\])*"|\x60(?:\\.|\x60\x60|[^\x60\\])*\x60""",
    re.DOTALL,
)
WORD = re.compile(r"\bMATCH\b", re.IGNORECASE)
PATTERN = re.compile(r"\bMATCH\b(?=\s*(?:\(|\w+\s*=))", re.IGNORECASE)
AGGREGATE = re.compile(r"\b(" + "|".join(FUNCTIONS) + r")\s*\(", re.IGNORECASE)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def query_row(item_id, query):
    """Project a frozen reference to query features without retaining its text."""
    clean = MASK.sub(" ", query)
    return {
        "id": item_id,
        "reference_query_sha256": digest(query),
        "match_tokens": len(WORD.findall(clean)),
        "pattern_matches": len(PATTERN.findall(clean)),
        "aggregates": sorted({name.upper() for name in AGGREGATE.findall(clean)}),
    }


def schema_row(benchmark, graph, snapshot, schema):
    """Keep only the distinct public name identities in each graph snapshot."""
    if benchmark == "ZOGRASCOPE":
        labels = schema["classes"]
        types = schema["relations"]
    elif benchmark == "MindTheQuery":
        labels = schema["node_props"]
        types = (row["type"] for row in schema["relationships"])
    else:
        labels = (row["label"] for row in schema["entities"])
        types = (row["label"] for row in schema["relations"])
    return {
        "benchmark": benchmark,
        "graph": graph,
        "snapshot": snapshot,
        "labels": sorted({digest(name) for name in labels}),
        "relationship_types": sorted({digest(name) for name in types}),
    }


def index(path, key="id"):
    opener = gzip.open if path.suffix == ".gz" else open
    rows = {}
    with opener(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            k = row[key] if isinstance(key, str) else key(row)
            require(k not in rows, "Duplicate key in " + path.name)
            rows[k] = row
    return rows


def graph_key(row):
    return row["benchmark"], row["graph"], row["snapshot"]


def run(root, references=None, schemas=None):
    data = Path(root) / "data"
    items = index(data / "items.jsonl.gz")
    queries = index(data / "table2_queries.jsonl.gz")
    graphs = index(data / "table2_schemas.jsonl.gz", graph_key)
    empty = json.loads((data / "reference_empty_ids.json").read_bytes())
    empty_ids = set(empty["empty_ids"])
    require(len(empty_ids) == len(empty["empty_ids"]) and empty_ids <= items.keys(), "Empty reference IDs")
    require(queries.keys() == items.keys(), "Reference profile coverage")
    require(graphs.keys() == {graph_key(row) for row in items.values()}, "Schema profile coverage")
    require({r["benchmark"] for r in items.values()} == set(BANKS), "Benchmark coverage")
    require(len({key[:2] for key in graphs}) == len(graphs), "Multiple snapshots per graph")
    for row in graphs.values():
        for name in ("labels", "relationship_types"):
            values = row[name]
            require(values == sorted(set(values)) and all(re.fullmatch("[0-9a-f]{64}", v) for v in values),
                    "Invalid schema name fingerprints")
    for row in queries.values():
        names = row["aggregates"]
        require(names == sorted(set(names)) and set(names) <= set(FUNCTIONS), "Invalid aggregates")
        require(re.fullmatch("[0-9a-f]{64}", row["reference_query_sha256"]), "Invalid reference fingerprint")
        require(0 <= row["pattern_matches"] <= row["match_tokens"], "Inconsistent MATCH counts")
    osdb = index(data / "reference_profile_flags.jsonl.gz")
    mtq = index(data / "mtq_audit" / "mtq_reference_profile.jsonl.gz")
    for bank, rows in (("OSDB-STKG", osdb), ("MindTheQuery", mtq)):
        require(rows.keys() == {k for k, r in items.items() if r["benchmark"] == bank}, bank + " profile IDs")
    for k, row in osdb.items():
        require(row["multiple_match"] == (queries[k]["match_tokens"] >= 2), "OSDB MATCH flag")
    for k, row in mtq.items():
        require(row["ref_query_sha256"] == queries[k]["reference_query_sha256"], "MTQ reference digest")
        require((row["reference_rows"] == 0) == (k in empty_ids), "MTQ empty reference")
    if references is not None:
        raw = index(Path(references))
        require(raw.keys() == queries.keys(), "Input reference IDs")
        for k, row in raw.items():
            require(query_row(k, row["reference_query"]) == queries[k], "Reference differs for " + k)
    if schemas is not None:
        raw = index(Path(schemas), graph_key)
        require(raw.keys() == graphs.keys(), "Input schema keys")
        for key, row in raw.items():
            require(schema_row(*key, row["schema"]) == graphs[key], "Schema differs for " + key[1])

    report = {}
    for bank in (*BANKS, "Total"):
        ids = {k for k, row in items.items() if bank == "Total" or row["benchmark"] == bank}
        keys = {graph_key(items[k]) for k in ids}
        n = len(ids)
        rows = [queries[k] for k in ids]
        raw = sum(r["match_tokens"] >= 2 for r in rows)
        patterns = sum(r["pattern_matches"] >= 2 for r in rows)
        agg = sum(bool(r["aggregates"]) for r in rows)
        zeros = len(ids & empty_ids)
        profile = {
            "graphs": len(keys), "questions": n,
            "multiple_match": raw, "multiple_match_pct": round(100 * raw / n, 1),
            "pattern_match": patterns, "pattern_match_pct": round(100 * patterns / n, 1),
            "identifier_sensitive_items": raw - patterns,
            "aggregation": agg, "aggregation_pct": round(100 * agg / n, 1),
            "empty": zeros, "empty_pct": round(100 * zeros / n, 2 if bank in {"Text2GQL", "Total"} else 1),
        }
        if bank != "Total":
            require(n == empty["coverage"][bank], "Reference denominator for " + bank)
            for field in ("labels", "relationship_types"):
                profile[field] = median(len(graphs[g][field]) for g in keys)
                profile["union_" + field] = len({value for graph in keys for value in graphs[graph][field]})
        report[bank] = profile
    require((len(items), len(graphs)) == (15371, 713), "Table 2 cohort")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--references", type=Path, help="Local JSONL with id and reference_query")
    parser.add_argument("--schemas", type=Path, help="Local JSONL with benchmark, graph, snapshot and schema")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    result = run(root, args.references, args.schemas)
    require(result == json.loads((root / "results" / "table2.json").read_bytes()), "Table 2 replay mismatch")
    print(json.dumps(result, indent=2))
