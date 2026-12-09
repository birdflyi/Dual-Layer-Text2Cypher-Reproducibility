# Reproducing the five-benchmark results without the original servers

## Start with the result you want to check

| Goal | What you need | What you can verify |
|---|---|---|
| Recompute the paper's results | The extracted five-benchmark analysis package and Python 3.9 or later | Counts, micro and macro accuracy, paired gains and losses, cost summaries and graph-bootstrap intervals from frozen per-item observations |
| Check the OSDB column against an independent public record | The v1.0.0 question and scoring ZIPs and the separately versioned results repository | The published grade for each question and each of 13 configurations, including failures to deliver |
| Inspect the two-stage method | The method example, where supplied with the package, and Python | The request fields and how checks change a supplied synthetic draft |
| Generate new queries and score them on the original graphs | Upstream questions and graph snapshots, compatible model services, the database engines, and the corresponding execution and comparison procedures | An independent repeat run. The model service builds, complete raw replies, reference executors and database images are outside the offline analysis package. |

For the first check, run the following from the directory containing `reproduce.py`. All inputs for this command are local. The script checks its input manifest before computing the results.

```sh
python -I -S -B reproduce.py --output results.json
```

In `results.json`, `accuracy.ours.total_correct` should be **8,801** and `accuracy.ours_adaptive.total_correct` should be **9,013**. Both use 15,371 questions. The first is zero-shot and zero-feedback. The second receives shared schema hints and up to two eligible repairs. The analysis starts from terminal outcomes. For a fresh grade you also need the query, reference, graph and comparison policy that produced that outcome. [Report fields](DATA.md)

For the OSDB check, place the two v1.0.0 ZIPs at the top level of the results repository at revision `02fe5ba59764fcaad5d6b2ab15bb18028bab01d8`. Run `python -I -S -B evaluation/star-2026-12-05/verify.py` there. The historical seven-method votes assigned the difficulty bands before the matched-protocol evaluation. Use the published 3,500 IDs and those original bands. [Benchmark v1.0.0](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/releases/tag/v1.0.0) · [Frozen OSDB scorecard and verifier](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/tree/02fe5ba59764fcaad5d6b2ab15bb18028bab01d8/evaluation/star-2026-12-05)

## Recover the evaluated question cohort

For fresh execution, upstream projects provide a second set of checkpoints. CypherBench separates downloading data, checking that a graph is loaded, generating queries and running its evaluator. Mind the Query lists its graph sources separately from the scripts that generate and validate questions. Text2GQL separates the generated benchmark download from the evaluation driver. Use the published questions for this study and verify the question hashes before generating predictions. ZOGRASCOPE publishes separate files for its regular and length tests; IDs must be read in the context of the corresponding file. [CypherBench quick start](https://github.com/megagonlabs/cypherbench#quick-start-using-the-original-cypherbench-repo) · [Mind the Query data sources](https://github.com/endeavorXx/Mind-the-Query#-datasets) · [Text2GQL data and driver](https://github.com/ldbc/Text2GraphQuery-DataGen#generated-benchmark-dataset) · [ZOGRASCOPE splits](https://github.com/interact-erc/ZOGRASCOPE/tree/b2f91718b1324fdf8c759131d0d7c47c0eb33373)

See the [CypherBench and Text2GQL source rows](CB_T2GQL_LOCATORS.md), the [Mind the Query and ZOGRASCOPE source rows](UPSTREAM_LOCATORS.md) and the OSDB verifier above for checks against the released inputs.

## Check what the model server actually did

On our DeepSeek-V4.1-Flash-1017 deployment, **reasoning was active when the query request omitted the thinking setting**. In a preflight audit of 600 matched questions, both methods omitted the switch and all 600 first drafts per method reported positive reasoning-token counts. All 600 explicitly non-thinking intent calls reported zero reasoning tokens. The query requests specified no numeric reasoning effort. This observation concerns the serving configuration we tested. A different gateway or the method authors' original deployment may have different defaults.

| Stage in the main DeepSeek comparison | Request settings | How to check a new installation |
|---|---|---|
| Dual-layer intent note | `temperature=0`, `top_p=1`, `max_tokens=1100`, `chat_template_kwargs={"thinking":false}` | Verify that the server honors the switch and the reader accepts a completed object-valued note. |
| Cypher draft and eligible repairs | `temperature=0`, `top_p=1`, `max_tokens=8192`; reasoning enabled by the tested service default | Use the same settings on both arms. Inspect the returned model identifier, finish reason, visible-content length, completion tokens and reported reasoning tokens on a few synthetic requests before the batch. |

Read `choices[0].finish_reason` and `usage.completion_tokens_details.reasoning_tokens` independently. A successful HTTP status can accompany a length cutoff and an empty answer. In the 200-question Text2GQL part of the preflight, 19 first-generation attempts across the two methods exhausted the 8,192-token budget on reasoning and returned no visible query. A missing reasoning counter means **unknown**. Reported reasoning tokens form part of completion usage; adding them again inflates cost. Numeric usage fields and content length suffice for this check without sharing reasoning text.

The zero-feedback method example can be exercised with `python -B method/smoke.py --show` from a package that contains `method/`. It constructs both request bodies and runs the checker on supplied synthetic responses. To test a live service, inspect its actual response metadata as well. The separate Qwen panel stripped one outer Markdown fence from note responses after the strict reader accepted 0/500. That yielded 493 admissible notes. Seven had already truncated. Three of the 493 second-stage calls truncated under that panel's single-send limit. Keep these conditions specific to the secondary panel.

## Keep the same opportunities and scoring rules

1. **Separate a resend from a repair.** A length cutoff permits one identical resend in that stage. Eligible transport recovery draws on the same budget of two physical sends. Preserve messages, model instance and decoding settings. A database-triggered repair is a new algorithmic turn with the method's own previous query and observation. A recovered executable first draft still enters the normal database and repair path. Score the prescribed terminal answer.
2. **Use the trigger for the comparison being reproduced.** The zero-feedback configurations stop after the first delivered query. The single-feedback pair can repair an eligible target-database error once. The Adaptive pair shares public schema hints and allows up to two repairs after an eligible error or a completed empty result, with its evolving example pool disabled. A valid empty answer can already be correct. In the five-shot pair, pass the same five examples in the same order only to query generation. Preserve the target-graph exclusion. Keep scoring references, difficulty votes and published outcomes outside every generation request.
3. **Keep the intended variable fixed.** To measure a deterministic check, fork the *same extracted draft*. To measure the note path, retain the question, public schema, second-stage template and decoding settings, and pass an empty notes object in the NoNotes arm. This comparison includes an extra call and fresh query generation. Match the physical query service per item across each paired comparison. Even at temperature zero, a serving revision or changed routing can change the outputs.
4. **Compare against the right graph and result shape.** Match the question ID, graph snapshot and schema before executing. Use the target engine and dialect (TuGraph 4.5.2 for Text2GQL in this study). Follow the frozen column, multiplicity and ordering policy. For entity-valued outputs in MindTheQuery and ZOGRASCOPE, compare predicted and reference results within the same database session. Turning nodes into display names or deduplicating every result can change a grade. Count every eligible question once, including comparable wrong answers and cases with no comparable answer. Cypher-RI uses its author-specified checkpoint and 4,192-token context under a separate protocol. [Acquisition routes and method settings](README.md)

## Repeat a transfer comparison

Use the frozen panel IDs for every arm. Create the question, schema and retrieval inputs from the public sources. In the zero-feedback experiment, a note-free query uses the same second-stage template with an empty notes object. Apply the same available checks, comparison policy and fixed denominator. See the [source-to-result index](EVIDENCE_MAP.md) for the three paired secondary backbones.

| Backbone and arm | Note request | Query request |
| --- | --- | --- |
| DeepSeek primary | Explicitly disable thinking, limit 1,100 | Leave provider reasoning enabled at the verified default, limit 8,192 |
| Qwen3.8-27B transfer | Send `chat_template_kwargs.enable_thinking=false`, limit 1,100 | Use the provider default, limit 8,192. Omit `reasoning_effort` on both stages |
| GLM-5.3-Flash A | Set `thinking.type=enabled` and `reasoning_effort=low`, limit 1,100 | Omit thinking and effort settings, limit 8,192 |
| GLM-5.3-Flash B | Omit thinking and effort settings, limit 8,192 | Same query settings as A |

Use temperature 0 and top-p 1 for these comparisons. Provider defaults can change between builds. Record the exact request fields, stage, finish reason and returned usage. Preserve the original content before decoding. Count completion tokens once, including any reasoning tokens already reported inside them. A missing reasoning breakdown is unknown.

Compare strict admission with the single supported wrapper adaptation on the same responses. Where specified, the fail-open policy uses the saved note-free answer for that item when no admissible note is available. That answer still receives its actual evaluation grade. For the GLM B comparison, reasoning effort and the output limit changed together. The historical v3.4 Figure 6 replays thresholds on observed lengths and saved answers. A prospective early-stop policy would require separate measurements.

## Make a fresh run recoverable

Before sending a request, write a durable record keyed by item, arm, stage, turn and physical attempt. Record the graph/snapshot, model and serving revision if known, request digest and paired route. Save the reply and its finish/usage metadata before queuing the extracted query for CPU execution. Save the query as generated and as actually issued, the execution status and the comparison outcome. Use paths relative to a persistent project directory so a replacement worker can resume at the first missing step. An attempt recorded as sent without a confirmed response still draws on the frozen send budget. This preserves the distinction between a model cutoff, a valid zero-row result and an interrupted job when the original machine is gone.
