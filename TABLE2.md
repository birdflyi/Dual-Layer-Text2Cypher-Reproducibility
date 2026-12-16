# Benchmark profiles for Table 2

Run `python scripts/replay_table2.py` from the package root. The script joins 15,371 reference profiles and 713 graph profiles to the frozen cohort, computes the benchmark and pooled statistics, and checks [the saved counts](results/table2.json). It requires only the Python standard library.

## Reading the MATCH column

An earlier draft of Table 2 counted case-insensitive occurrences of the word `MATCH` after masking comments, quoted strings and backtick identifiers (`OPTIONAL MATCH` included). **That word count overstates the share of queries with multiple clauses in MindTheQuery**, because an unquoted `:Match` label or `match` variable can contribute another occurrence (all 451 affected queries belong to the WWC graph). The manuscript therefore prints `pattern_match` (`At least two pattern openings`: 12.6% on MindTheQuery, 21.1% pooled).

The replay reports both measurements. `multiple_match` uses the original word count. `pattern_match` counts an occurrence only if the next non-space text begins a parenthesized pattern or a path variable followed by `=`. This second test covers the clause openings observed in this cohort. It is a lexical check with limited scope and should be revalidated on other Cypher corpora.

| Cohort | Questions | At least two word occurrences | At least two pattern openings |
|---|---:|---:|---:|
| CypherBench | 2,328 | 572 (24.6%) | 572 (24.6%) |
| Text2GQL | 3,783 | 306 (8.1%) | 306 (8.1%) |
| MindTheQuery | 2,410 | 754 (31.3%) | 303 (12.6%) |
| ZOGRASCOPE | 3,350 | 993 (29.6%) | 993 (29.6%) |
| OSDB-STKG | 3,500 | 1,067 (30.5%) | 1,067 (30.5%) |
| Pooled | 15,371 | 3,692 (24.0%) | 3,241 (21.1%) |

The difference affects a descriptive statistic. Both calculations use the same question IDs, grades, answers, graph snapshots and denominators.

## Evidence and definitions

- [Query profiles](data/table2_queries.jsonl.gz) give each item's ID, the SHA-256 of the exact UTF-8 reference query, both occurrence counts and the distinct aggregate names observed. A query contributes once to the aggregate numerator if it calls any of `COUNT`, `SUM`, `AVG`, `MIN` or `MAX`. A call to `COLLECT` alone does not qualify. The pooled numerator is 6,673 (43.4%).
- [Graph profiles](data/table2_schemas.jsonl.gz) give each benchmark, graph and snapshot with distinct SHA-256 digests of the case-sensitive UTF-8 names of public node labels and relationship types. Count distinct names within each graph and take the median separately for labels and types, weighting each graph once. The fields `labels` and `relationship_types` report the medians. The supplementary `union_*` fields count distinct names across the benchmark. Only names declared in the public schema enter these statistics.
- [Empty-reference IDs](data/reference_empty_ids.json) give 203 empty answers, including one in Text2GQL and 202 in MindTheQuery. Every pooled percentage divides the summed numerator by 15,371. The script also cross-checks OSDB-STKG word counts against [the existing flags](data/reference_profile_flags.jsonl.gz) and MindTheQuery digests and empty answers against [the independent reference index](data/mtq_audit/mtq_reference_profile.jsonl.gz).

## Optional source checks

The offline replay uses derived measurements. To repeat extraction from independently obtained inputs, supply either or both of these options. Each accepts UTF-8 JSON Lines, optionally gzip-compressed with a `.gz` suffix.

- `--references` expects one record per item with `id` and `reference_query`. Preserve the exact query text, including whitespace. The script recomputes its fingerprint and features.
- `--schemas` expects one record per graph with `benchmark`, `graph`, `snapshot` and the frozen public `schema` object. The script re-extracts names from the `classes` and `relations` keys for ZOGRASCOPE, the `node_props` keys and `relationships[].type` for MindTheQuery, and `entities[].label` and `relations[].label` for the other three benchmarks.

The 11,871 external queries were checked against their frozen scoring-policy digests. The OSDB-STKG scoring file matched the Challenge-3500 v1.0.0 references byte for byte. Every public input matched its item ID, benchmark, graph, snapshot and question digest. The following SHA-256 values identify the source files used for extraction. Their raw contents are outside this package.

| Source | SHA-256 |
|---|---|
| Public input ledger (gzip bytes) | `a314c2b63e46c18e866566bc85eb2c10e815cd148881156b05231646ec8cbc46` |
| External scoring records and policy pins | `8b62f7f0c86bfaaf60ecbfe558479591e0461a595384fd66ab8f46e11204377d` |
| Text2GQL reference source | `97f5e3ba2d9286ad595d9f5de562eb49cdd7e129b22567b4e5b5fda9b4891e13` |
| OSDB-STKG reference records | `337563fbca7cf58e5474f376c0996a63c21d219768dee1cf121ec6fa78ec9921` |
