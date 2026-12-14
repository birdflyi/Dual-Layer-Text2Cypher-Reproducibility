# Data and result index

The identifiers and report keys in this index retain the original release schema. For the current paper's numbering and commands, use the [current evidence map](EVIDENCE_MAP.md).

| Additional v2 file | Contents |
| --- | --- |
| `data/qwen38_27b.jsonl.gz` | Paired Qwen3.8-27B outcomes and note-admission observations on the 500 frozen panel IDs. |
| `data/glm_flash.jsonl.gz` | GLM outcomes and stage-level measurements on those same IDs. The transfer script reports observed token usage, truncation and retrospective routing separately. |
| `data/fig1_osdb_case.json` | Attributed OSDB example with a question paraphrase, entity-role and query excerpts, checksums and result counts. |
| `TABLE10_SOURCES.md` | Source and coding guide for the qualitative comparison in the paper. |

Every compressed JSON Lines file in data/ has one JSON object per line. Cross-file joins use the stable item identifier id. All identifiers below refer to datasets, graphs, benchmark questions or experimental configurations.

| File | Unit and fields |
| --- | --- |
| items.jsonl.gz | One item per row. benchmark, graph, snapshot, task_id and question_sha256 bind its origin. Native task identifiers are Unicode NFKC-normalized for portable spelling. The digest covers the unmodified question as UTF-8. grades contains the final states. rules lists query-changing rules observed on the note-conditioned draft. OSDB adds band. ZOGRASCOPE adds split, official_id and template_id. |
| cb_text2gql_locations.jsonl.gz | Public file and zero-based row for each of the 6,111 CypherBench and Text2GQL items. Join by study item ID. [Source hashes and runnable verification](CB_T2GQL_LOCATORS.md) |
| upstream_locations.jsonl.gz | Public file and original file digest for each of the 5,760 MindTheQuery and ZOGRASCOPE items. MindTheQuery uses the zero-based JSON row. ZOGRASCOPE uses the official ID within the named CSV. [Pinned sources and verification](UPSTREAM_LOCATORS.md) |
| historical_votes.jsonl.gz | One OSDB item, with seven original binary votes, including the historical pure dual-layer arm. The codes ours, adaptive-public, exact-fig3 and dynamic-icl denote the historical method, Adaptive, exact-match filtering and retrieved examples, respectively. The Direct-family historical prompts and configurations may differ from the final study. |
| sampling_frame.jsonl.gz | Each candidate's original band and SHA-256 rank computed from the UTF-8 concatenation of the fixed seed, a vertical bar and the original ID. The seed is OSDB-STKG/20261130/stratified-v1. Within each stratum, take the smallest ranks up to the quota. The frame contains 6,647 candidate ranks. |
| cost.jsonl.gz | One item. Each usage vector gives physical calls, prompt tokens, completion tokens and calls missing usage, in that order. Reasoning tokens count within reported completion usage. A missing report contributes zero observed tokens. |
| feedback.jsonl.gz | Three trajectories per Mind the Query item. The two Adaptive arms contain actual turn grades. For the one-feedback arm the two entries are draft and final checkpoints, including inherited outcomes. empty_trigger records only successful zero-row drafts sent for repair. final_truncated is unavailable for that arm. |
| errors.jsonl.gz | One sampled error, with its terminal category, earliest supported localization, and coded observable discrepancies for executed wrong answers. The audit drew 40 errors per benchmark using SHA-256 ordering with seed ch7-stage-diag-200-v1. |
| qwen.jsonl.gz | One secondary-panel item with five final grades, original strict-reader and fence-reader admission, note finish reason and note-conditioned last-stage status. A null terminal reason means the frozen pipeline issued the query. Database correctness is recorded separately. |
| thinking_off.jsonl.gz | One item in the matched 500-item DeepSeek sensitivity panel, with five grades. Both reasoning mode and the query output cap (2,048) changed together. |
| note_flips.jsonl.gz | One OSDB discordance between checked note and note-free arms. direction, category and subtype identify the primary coding. outcome and wrong_arm_only_reference_literal are overlapping views. |
| cypherbench_panel_review.jsonl.gz | One CB panel discordance with its coded query difference. Used for the output-column observation in the component discussion. |
| zog_development.jsonl.gz | Items with documented exposure in the two earlier development records. The per-split counts are lower bounds. |
| prompt_templates.json | The common intent and query system messages and five benchmark-specific Direct system templates. OSDB uses the final version with the decline instruction removed. |
| published_checks.json | Frozen numerical checkpoints for independent comparison. Also contains the separately reported one-time schema cost. |
| source_digests.json | SHA-256 identifiers of the input ledgers used to extract the anonymous projections. Archive integrity is checked independently with MANIFEST.json at the package root. |

## Method codes

| Code | Configuration |
| --- | --- |
| ri | Cypher-RI, author weights and 4,192-token context |
| filter | Schema Filtering |
| direct | Benchmark-specific original prompt, native parsing and read-only guard. |
| enhanced_direct | Same Direct draft with public checks and read-only guard. |
| ours | Enhanced Dual-Layer, with generated note and full checks |
| dynamic / ours_five | Dynamic ICL / dual-layer with the same five retrieved examples |
| direct_fb / ours_fb | Direct / dual-layer with one error-triggered repair |
| adaptive / ours_adaptive | Adaptive Text2GQL / dual-layer with Adaptive hints and up to two repairs |
| no_notes_pure / no_notes | Dual-layer generation contract with an empty notes object, before / after full checks |
| pure | Dual-layer generation with notes, before full checks |

## Numerical report keys

These names identify stable outputs of the replay. For manuscript sections and table panels, see the [v4.4 paper-to-evidence map](EVIDENCE_MAP.md).

| Result | Report keys and evidence |
| --- | --- |
| Matched-resource accuracy | accuracy gives correct counts in benchmark_order, micro and macro percentages. Divide each count by its benchmark denominator to recover the five displayed columns. paired_changes gives matrices, rescues, losses and exact unadjusted p-values per benchmark and pooled. |
| Component comparisons | accuracy and paired_changes give the six configurations and five component comparisons. For no_notes to ours, use the W>C and C>W cells of transitions to count gains and losses between comparable answers, and M>C and C>M for nondelivery. Add C>C, all gains and all losses to recover the coverage of the union of the two recorded outputs. |
| Per-rule checks | rule_attribution counts applications and correctness changes per rule, benchmark and the union of affected items. A rescued draft can appear under more than one rule. |
| Error localization (Table 6A) | error_sample groups terminal causes, earliest supported divergences and overlapping query-level flags. syntax_execution_other_missing combines two recorded terminal categories. Layer-1 denotes intent; Layer-2 denotes the final query. mixed_or_review denotes unresolved cases. |
| MindTheQuery trajectories (Table 6B) | feedback pools the per-item initial, first-feedback and final results and counts valid empty drafts among those triggering repair. The single-feedback arm inherits its draft when no eligible error occurs. |
| Inference cost and token Pareto frontier (Table 5) | cost gives all eleven item-level cost series, medians, complete-usage medians, missing usage and both definitions of the observed frontier. The additional NoNotes + 1-FB series is derived from its frozen base and the new sparse repair ledger. Only the one-time ten schema judgments and their 2,131 tokens are reported from a separate total. Per-call records for that setup are outside this package. |
| OSDB strata and ZOGRASCOPE splits | subsets groups counts and paired changes by the three official ZOGRASCOPE splits and three OSDB strata. historical_strata checks the original selection ranks and final seven historical votes against the frozen labels. |
| Graph-bootstrap intervals | graph_bootstrap gives the four 95% intervals in bootstrap_pair_order. Draw 10,000 graph samples with replacement for each benchmark, pool the selected questions, and take linear 2.5% and 97.5% quantiles. The RNG uses the recorded PCG64 initial state for seed 20261205 and NumPy-compatible bounded integer draws. |
| Cross-model and decoding sensitivity panels | qwen and thinking_off give per-benchmark counts, aggregate totals and same-item comparisons. Both use the frozen panel drawn by proportional graph allocation and a SHA-256 tie-break with seed ch7-causal-note-500-v1. |
| OSDB note-flip audit | osdb_note_flips reproduces the 397 coded cases and their 252/145 directions. The primary categories partition the cases. Counts of empty results and the literal indicator can overlap those categories. |
| Architecture diagram and case narratives | These describe the algorithm or selected examples. Outcome labels and counts are available for quantitative checks; visual layout, prose and individual raw database rows are outside numeric replay. |

The five benchmark denominators, in order, are 2,328 / 3,783 / 2,410 / 3,350 / 3,500. Macro averages the unrounded per-benchmark accuracies. The observed cost frontier uses the ten main-table configurations with DeepSeek. The NoNotes ablation can be included separately. Historical OSDB strata use 0-2, 3-5, and 6-7 correct votes for hard, middle, and easy. The ZOGRASCOPE subset sizes are 761 / 1,342 / 1,247 for IID / COMP / LEN.

## Joining the public OSDB grades to this package

Select the 3,500 rows with `benchmark == "OSDB-STKG"` from `data/items.jsonl.gz`. Join their `id` to the public question ID in v1.0.0 and to `id` in the ★ grade file. Compare the public method columns to the corresponding entries in the review ledger’s `grades` object. All 45,500 grades agree. The question text’s UTF-8 SHA-256, graph ID and frozen difficulty band can also be checked against the question and scoring ZIPs. The seven historical votes remain available separately in `data/historical_votes.jsonl.gz`. [v1.0.0 question and scoring assets](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/releases/tag/v1.0.0) · [Public ★ grade file at the fixed revision](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/blob/02fe5ba59764fcaad5d6b2ab15bb18028bab01d8/evaluation/star-2026-12-05/per_question_grades.jsonl)

| Public ★ grade column | Review ledger key |
| --- | --- |
| `schema_filtering` | `filter` |
| `dynamic_icl` | `dynamic` |
| `direct_feedback` | `direct_fb` |

The other ten ★ keys have identical names in the two files. Cypher-RI used the author weights and its own protocol. Its OSDB correctness bits are available under `ri` in the review ledger. [Public ★ grade definitions and counts by band](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/blob/02fe5ba59764fcaad5d6b2ab15bb18028bab01d8/evaluation/star-2026-12-05/grade_summary.json)

## External material fingerprints

| Challenge-3500 v1.0.0 release asset | SHA-256 |
| --- | --- |
| OSDB_STKG_3500_QUESTIONS.zip | 742e5b843bc837d45aa7e5715dc6de7df9581512c4f2b535934592df88b0d6df |
| OSDB_STKG_3500_SCORING.zip | 6093b3fd3e7e03c16ca6d8cf74892bce01afe4205f6a28184bf7a2f5f9d84d27 |
| OSDB_STKG_REFERENCE_LAYER.zip | 6f9b760b665406490bb49099dd3fbc9d3860579ab757617a991bf393ef38d944 |

The Cypher-RI weight revision is 9cddff46203737c647302081145a9dccfc35cd03. The four model shards, in order, have SHA-256 digests:

```text
4ec2a880ccb8706ef4667ce962a0b9df96332565b2e06c72f6b550cbe72a1da4
6c36f5b4407d02c3ac9f09104d420a8f76e3893cdd2830201f98fedd14e87d5b
fce05243da2acb264de08edfaa1e68b992371c8b380f7bbf8582909f7f621a35
8a8245e86c4b8f61efbcce3664156324086a7a186c3a28850e3ebae01dc83aad
```

The separate OSDB score commit documents its original columns. The new NoNotes + 1-FB result (2,277/3,500 on OSDB) is derived from the five-benchmark release ledger, described in [the repair guide](NOTE_FEEDBACK.md).
