# Paper evidence and reproduction boundaries

Table and figure numbers follow the **printed v4.4 manuscript** (eight tables and four figures). The mapping below gives the public input and replay for each empirical finding. Installations of a model or graph engine are required only for fresh execution.

## Reproduce a finding

In the OSDB-STKG Cypher-RI ledger, N combines incorrect and undelivered answers because the historical record retained one correctness bit. This distinction is preserved in the exported data.

From the extracted archive root, run `python -I -S -B reproduce.py --output results.json`. A reference result is 8,801/15,371 for the zero-feedback checked dual layer and 9,013/15,371 with shared hints and up to two repairs. Micro accuracy pools eligible questions; macro accuracy averages five benchmark percentages equally. **C** is correct, **W** is a comparable wrong result, and **M** is an undelivered or uncomparable answer. Both W and M stay in the denominator. A successful empty result can be C or W. The separate [data dictionary](DATA.md) defines grade, cost and trajectory fields.

For the paired findings, cross-family panels and Text2GQL repair analysis, run the following commands from the same directory. They read the frozen per-item observations and write machine-readable summaries.

```sh
python -I -S -B scripts/replay_paired_findings.py --output paired.json
python -I -S -B scripts/replay_transfer.py --output transfer.json
python -I -S -B text2gql/replay.py --output text2gql.json
```

| Topic in the paper | Input or executable check | What the reader can establish |
|---|---|---|
| Layer interface and checks (Table 1) | [Frozen method and synthetic smoke test](method/README.md), [prompt templates](data/prompt_templates.json) | Inspect the optional semantic aspects, slot interpretation and deterministic operators. The guidance permits flexible JSON. The smoke test exercises operator behavior on supplied drafts. |
| Benchmark cohort (Table 2) | [Item identities and grades](data/items.jsonl.gz), [upstream acquisition](#recover-the-benchmark-inputs) | Count eligible items and distinct benchmark/graph pairs. The distribution is 15,371 items on 713 graphs or repository snapshots. Domain and query-challenge labels describe the workloads. |
| Accuracy under matched resources (Table 3) | `results.json → accuracy, paired_changes` | Reproduce thirteen rows across five benchmarks. Twelve use the shared DeepSeek build, including NoNotes with and without error-only feedback. Cypher-RI uses independent author weights and its 4,192-token protocol. Compare within example, hint and feedback tiers. The 19/20 count compares the note-enabled system with each tier’s designated external comparator. |
| Contribution of prompt, note and checks (Table 4) | `accuracy, paired_changes, rule_attribution`; [paired-results script](scripts/replay_paired_findings.py) | The single-stage generation contract gained 807 net correct answers. Adding a note to the checked contract gained 98 net (686 rescued, 588 lost). Checks on the identical note-free and note-conditioned drafts rescued 186 and 179 respectively, each with zero **observed** regressions. The two fixed-draft contrasts use different draft sets. A rule firing can overlap another rule. The error-only feedback arms add 63 correct with no losses for NoNotes and 83 with no losses for Ours, each relative to its own frozen first drafts. The [supplement](data/note_feedback.jsonl.gz) supplies the per-item repair evidence. |
| Inference cost and token Pareto frontier (Table 5, §5.3) | `cost, sealed_summary_only`; [per-item usage](data/cost.jsonl.gz) and [per-item repair increments](data/note_feedback.jsonl.gz) | Count physical calls, recorded tokens and median per-item tokens. Completion usage includes reported reasoning. Missing usage makes a token total a lower bound. Separately reported one-time schema preparation is an aggregate checkpoint. |
| Error localization, repair turns and results by graph (Table 6, §5.4) | `error_sample, feedback`; [coded failures](data/errors.jsonl.gz), [MindTheQuery turn grades](data/feedback.jsonl.gz), [paired-results script](scripts/replay_paired_findings.py), [Text2GQL turn replay](text2gql/README.md) | Reconstruct the stratified audit (40 per benchmark) and turn-to-turn outcomes. Stage labels are human judgments on sampled failures. On MindTheQuery, distinguish correct empty drafts from truncated repairs and actual repair turns from inherited final grades. Recover the Text2GQL score sequences (1,497 → 1,560 → 1,567 for Ours + Adaptive and 1,428 → 1,551 → 1,557 for Adaptive) and break down repairs by their observed trigger. |
| Strata, generalization splits and intervals (Table 7) | `historical_strata, subsets, graph_bootstrap, documented_zog_development`; [stratification votes](data/historical_votes.jsonl.gz) | Reproduce official ZOGRASCOPE splits and OSDB's frozen vote bands. Graph-cluster intervals resample graphs, which gives no cross-graph generalization estimate for single-graph ZOGRASCOPE. Documented development exposure is a lower bound. |
| Cross-family accuracy and stage costs (Table 8) | [Transfer replay](scripts/replay_transfer.py), [original Qwen4 panel IDs and grades](data/qwen.jsonl.gz) | Compare three additional backbones on the same 500 items. Separate original strict admission, wrapper normalization, fallback to the existing note-free answer, and a new measured generation policy. Admission and database correctness have different denominators. |

The [figure guide](FIGURE_REPLAY.md) gives the commands for all four printed figures. The table below identifies the observations behind each plot.

| Figure topic | Evidence and interpretation |
|---|---|
| Entity role across two record types (Figure 1) | [Running-example source](scripts/make_fig1_running_example.py). The selected OSDB case returns 21 expected rows with a note and zero without. The join must use the same PR in both events. The case illustrates a possible mechanism; the corpus-wide frequency is a separate estimate. |
| Stage architecture and diagnosis (Figure 2) | [Method contract](method/README.md) and `error_sample`. Both generation stages receive the original question and public schema. Frozen answers enter evaluation and retrospective diagnosis. Only the printed audit counts are empirical. |
| Paired gains and losses (Figure 3) | `paired_changes` for the component contrasts in Table 4. Count C-to-non-C and non-C-to-C on the same IDs. The 807 gain belongs to contract replacement. |
| Cost versus delivered accuracy (Figure 4) | `accuracy, cost`. Plot recorded prompt plus completion usage against pooled accuracy; flag rows with missing usage. The dashed staircase covers ten baseline/note configurations. The solid staircase also includes the two NoNotes configurations. NoNotes + 1-FB delivers 8,766 correct answers at 119,562,492 recorded tokens. |

The Figure 1 renderer checks the [released case record](data/fig1_osdb_case.json). It can also check the source question against the upstream v1.0.0 questions ZIP. Figure 2 combines a designed architecture diagram with the empirical counts in its diagnostic strip. Figure 3 redraws the five measured paired contrasts. Fonts, annotation geometry and diagrams are presentation choices. The [figure guide](FIGURE_REPLAY.md) distinguishes the archived observations behind each figure from the work needed for a fresh model or database execution.

## Evidence retained from earlier layouts

The following identifiers refer to tables and figures in older drafts. They remain useful as supporting analyses.

| Historical table | Input or executable check | What the reader can establish |
|---|---|---|
| Interface, budget and repair recommendations (Table 9) | [Transfer replay](scripts/replay_transfer.py), `results.json → feedback, cost`, [reproduction notes](REPRODUCTION_NOTES.md) | Regenerate measured counts and inspect which quantities were recorded. The GLM threshold comparison reuses saved grades and observed Layer-1 lengths; it estimates answer changes under routing. A threshold-replay point supplies no measured latency or cost for a deployed policy. The recommendations are the authors' synthesis. |
| Related-work positioning (Table 10) | [Coded matrix, legend and ten primary sources](TABLE10_SOURCES.md) | Inspect each editorial coverage judgment and the meaning of its axis. No model or database is involved. |

| Historical figure | Evidence and interpretation |
|---|---|
| OSDB bands and ZOGRASCOPE splits (Figure 5) | `historical_strata, subsets`. Incremental note gains on OSDB are 10, 22 and 75 in easy, middle and hard bands. On ZOGRASCOPE distinguish Ours vs. checked Direct from Ours vs. checked NoNotes. |
| Cross-family changes and threshold replay (Figure 6) | [Boundary-figure source](scripts/make_fig6_boundary.py) and [transfer replay](scripts/replay_transfer.py). The left panel compares observed outcomes; the right panel switches between two stored answers using the saved GLM first-stage output length. |

For the historical Figure 6, [Qwen3.8](data/qwen38_27b.jsonl.gz) and [GLM](data/glm_flash.jsonl.gz) supplement the Qwen4 ledger. The retained terminal Layer-1 lengths and grades permit offline threshold comparisons. They provide no deployment latency or cost for the hypothetical routing policy.

## Recover the benchmark inputs

Each source has its own distribution and terms. The released observations contain identifiers, hashes, grades, costs and selected study-coded descriptors. To find or validate the source record, follow the appropriate locator below. For licenses of upstream material and the five adapted direction-card pairs, see [third-party notices](THIRD_PARTY_NOTICES.md).

| Benchmark | Eligible / graphs | Acquisition and fresh execution |
|---|---:|---|
| CypherBench | 2,328 / 7 | Get the pinned author test set and the seven matching Neo4j graphs. Join by graph, native ID and question hash. The dataset card and code declare Apache-2.0; Wikidata credits its structured data under CC0. [Download and check](CB_T2GQL_LOCATORS.md) |
| Text2GQL | 3,783 / 6 | Use the specified six Cypher test arrays from the authors' zip and the corresponding native TuGraph databases/driver. The Apache-2.0 generator and the separately distributed benchmark archive have different redistribution evidence. [Download and check](CB_T2GQL_LOCATORS.md) |
| MindTheQuery | 2,410 / 3 | Obtain the three original Neo4j graph dumps and author questions. Check native file, zero-based row and question hash. Code and dataset card declare Apache-2.0; graph sources have separate terms. [Pinned locators and graph downloads](UPSTREAM_LOCATORS.md) |
| ZOGRASCOPE | 3,350 / 1 | Follow official test files, item ID, template and split on the POLE graph. The benchmark carries CC BY 4.0; obtain the graph from its own distribution. [Pinned locators and downloads](UPSTREAM_LOCATORS.md) |
| OSDB-STKG | 3,500 / 696 | Obtain the frozen v1.0.0 questions and scoring package (benchmark data CC BY 4.0), build the 2023 snapshots, and use the separately pinned matched-result verifier. Freeze the original difficulty votes during this check. [Dataset release](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/releases/tag/v1.0.0) · [Matched results](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/tree/02fe5ba59764fcaad5d6b2ab15bb18028bab01d8/evaluation/star-2026-12-05) |

**Three distinct checks.** (1) Offline aggregation starts with the publicly distributed C/W/M observations. It needs Python and the package, with no model service or database. (2) Source verification resolves public upstream IDs, question hashes and graph/split labels. This verifies the cohort used for scoring. (3) An independent end-to-end run needs the licensed upstream inputs, graph engines and matching snapshots, reference evaluator, the relevant model build or provider, the frozen settings, and model-serving resources or an authorized API. Database execution can run on CPU. The raw third-party query/answer traffic, complete reference executors for all five banks, and model-server images are outside this package. Exact regenerated model outputs can vary. For deployment details, comparator caveats, missing usage and the tested thinking defaults, see [the reproduction notes](REPRODUCTION_NOTES.md).
