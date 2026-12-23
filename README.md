# Text-to-Cypher execution and replay — Version 2.0.4

This release replays frozen outcomes for 15,371 questions on 713 graphs across five benchmarks. It includes the per-question grades, model costs, revision trajectories, graph-cluster intervals and the reference profiles used in the manuscript. Replay is offline and requires only Python's standard library. It makes no model calls and starts no database.

## Reproduce the results

From the extracted folder run the following commands.

```sh
python -I -S -B reproduce.py --output report.json
python -I -S -B scripts/replay_transfer.py --output transfer.json
python -I -S -B text2gql/replay.py --output repair.json
```

The first command verifies `MANIFEST.json`, joins the five ledgers, replays the submission analyses and checks the [Table 2 profiles](TABLE2.md). The second checks the secondary model panels. The third replays the Text2GQL revision outcomes for 3,783 paired questions.

The MindTheQuery zero-row pools include 79 false empties for Adaptive (251 minus 172) and 43 with notes and checks (209 minus 166). For ZOGRASCOPE, checks produce zero observed harms under the first, any and all rules across 2,652 distinct official IDs. Removing every ID represented in the eight development panels or the additional 280-item panel leaves 2,094 IDs and 2,585 records. On these records the checks recover 117 answers without notes and 126 with notes, with zero observed harms in each comparison.

## Verify the manuscript snapshot

The [evidence map](EVIDENCE_MAP.md) covers five tables, six figures and three equations. The [comparison record](results/manuscript_cells.json) preserves the extracted cells, checks on the vector graphics and the corresponding ledger values. In Table 2 the printed multi-MATCH statistic counts clause-level pattern openings (`MATCH` or `OPTIONAL MATCH` followed by a pattern or path assignment). The [separate sensitivity check](TABLE2.md) compares those counts with raw word occurrences in MindTheQuery.

The manuscript source is not distributed here. With a separate copy of the exact audited ZIP, reproduce the comparison from the computed report as follows.

```sh
python -I -S -B scripts/compare_manuscript.py --source-zip manuscript.zip --replay report.json --output cells.json
```

Replace `manuscript.zip` with the original export. The verifier requires its SHA-256, `efbc1d704175fb5fa7c7f631d221472b8c0063441b6b7517e8175b4f20e95a52`. Repacking the project or changing its citation metadata produces a different archive. The plot commands in [Figure replay](FIGURE_REPLAY.md) are optional and require Matplotlib.

The preceding [2.0.3 release](https://github.com/birdflyi/Dual-Layer-Text2Cypher-Reproducibility/releases/tag/v2.0.3) has ZIP SHA-256 `6a472b238211c5b949c295435ee55b342425f308d45182eff5c16404f49605e4` (and [2.0.2](https://github.com/birdflyi/Dual-Layer-Text2Cypher-Reproducibility/releases/tag/v2.0.2) has `d1abcb9237dbef9d98c04a2fba658e4914987d741db3c7ccaff20cdc61bb0fe4`). All data, method and Text2GQL files are preserved byte for byte.

[Release fields](DATA.md) · [One-error repair](NOTE_FEEDBACK.md) · [Upstream question locators](UPSTREAM_LOCATORS.md) · [CypherBench and Text2GQL locators](CB_T2GQL_LOCATORS.md) · [Third-party credits](THIRD_PARTY_NOTICES.md)
