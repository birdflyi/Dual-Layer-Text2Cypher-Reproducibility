# Manuscript and frozen evidence for Version 2.0.4

The mapping is keyed to the source snapshot identified in README. Table and figure labels below come from the active LaTeX input chain. Comments and disabled blocks were excluded. See `results/manuscript_cells.json` for extracted values and their ledger counterparts. The optional `scripts/compare_manuscript.py` accepts the matching source ZIP separately.

| Active object | Evidence and replay |
|---|---|
| Table 1, rules, tab:interface_rules | Frozen method, prompt contracts, setup-call counts, sampled physical sends in data/wire_samples.json; method/ implements the zero-feedback path. |
| Table 2, benchmarks, tab:benchmarks | Nine columns, including Domain, schema medians, multi-MATCH, aggregation and empty references. [Profile definitions and sensitivity](TABLE2.md), `scripts/replay_table2.py`, `data/table2_queries.jsonl.gz`, `data/table2_schemas.jsonl.gz`, `data/reference_empty_ids.json` and `results/table2.json`. The numeric comparison follows clause-level pattern openings (`pattern_match_pct`), with raw word occurrences reported in TABLE2.md. |
| Table 3, end-to-end protocols, tab:overall | accuracy and submission.accuracy, including the four external benchmarks, pooled five benchmarks, and OSDB reweighted to the candidate frame. |
| Table 4, interventions, tab:components | submission.isolated_interventions and submission.graph_cluster_intervals; seven paired interventions, 10,000 graph draws per applicable benchmark. A one-graph dataset has no between-graph interval. |
| Table 5, related systems, tab:systems | The verifier checks row count, citation keys against the bibliography and the revision limits in the study row. Entries describing prior systems are literature summaries. |
| Figure 1, fig:running | `fig1_dilemma_bars_v18.pdf`. The verifier reads six signed changes, checks the arm colors and verifies bar widths against the zero-row ledger. data/fig1_receipt_index.json additionally locates the two requested real examples, with query/observation fingerprints. |
| Figure 2, fig:architecture | `fig2_protocol_overview_v18.pdf`. The verifier checks the protocol labels, revision caps, loss accounting and efficiency identities in the vector PDF. Sampled wire records and frozen runner hashes document the request fields and control flow. |
| Figure 3, fig:paired | submission.isolated_interventions; scripts/make_fig3.py. |
| Figure 4, fig:cost | submission.cost_points; scripts/make_fig4.py. Missing usage is marked; each coordinate uses observed tokens. |
| Figure 5, tab:diagnosis | `fig5_zerorow_accounting_v18.pdf`. See `submission.zero_row_policies` and `scripts/make_fig5.py`. The PDF reader accounts for minimum widths on the wwc +3 and bloom50 −1 segments. Both arms, both full benchmarks, and the healthcare, wwc and bloom50 graphs, including original and fallback delivery. |
| Figure 6, tab:crossmodel | submission.secondary_panels; scripts/make_fig6.py; per-item Qwen, DeepSeek and GLM ledgers, including the GLM wrapper/fallback variants. |
| Equations 1–3 | Frozen input and checking stages in method/ and data/wire_samples.json; paired components and cost in the submission replay; zero-result policy and separate loss terms in submission.zero_row_policies. |
| Rerun variability (formerly planned Table 4) | data/cohort_2923_grades.jsonl.gz, submission.rerun_cohort. The rerun external baseline is Enhanced Direct. Released SG+Checks is a distinct contrast. |
| Cluster intervals (formerly planned Table 6) | submission.graph_cluster_intervals, including benchmark-specific points and interval availability. |
| Development and receipt reuse | data/development_exposure.jsonl.gz identifies formal and nonformal items; results/development_subsets.json distinguishes named panels from prior full-bank development analyses. data/development_receipt_lineage.json tracks receipt provenance. |
| Draft and sample lineage | data/no_note_check_receipts.jsonl.gz and data/items.jsonl.gz; results/rewrite_counts.json, results/cohort_lineage.json, results/panel_lineage.json and results/shared_source_hashes.json. data/reference_profile_flags.jsonl.gz preserves per-reference indicators; results/predicate_delta.json lists four IDs sensitive to quoted branch names. |
| MindTheQuery terminal cutoff and score audit | data/mtq_audit/ contains committed-source fallback evidence, reference profiles and comparator records. Archived replay code uses the frozen scores without modifying them. |

## Scope of the source comparison

The 374 checks include grouped values, metadata, equation forms and figure geometry. The verifier reads the three v18 PDFs with `scripts/check_v18.py` and the other three figures from the active TikZ. Figure 4 uses coordinate tolerances recorded per point. Rounded coordinates do not retain the full precision of measured token counts. The printed Table 2 values use the lexical pattern-opening counter (`pattern_match_pct`); raw token occurrences (`multiple_match_pct`) remain recorded under `table2_measurement`.

For the MindTheQuery zero-row counts use `submission.zero_row_policies.MindTheQuery` and subtract `valid` from `K`. The official-ID grouping and exclusion results appear in `development_exposure.zog_official_id_audit` in the computed report. The first-record rule sorts the frozen item IDs lexicographically before grouping.

Some documents inherited from 2.0.2 retain their release-era paper numbering. For that snapshot see the [2.0.2 release](https://github.com/birdflyi/Dual-Layer-Text2Cypher-Reproducibility/releases/tag/v2.0.2).
