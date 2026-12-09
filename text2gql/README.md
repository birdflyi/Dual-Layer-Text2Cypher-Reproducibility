# Text2GQL feedback trajectories

Replay the paper's per-turn comparison between the enhanced dual layer with Adaptive hints and two feedback opportunities (`ours_adaptive`) and the Adaptive public batch configuration (`adaptive`). Both arms use the same decoding budget and unchanged-parameter length resends.

## Reproduce the reported counts

Run from the root of this release using Python 3.9+ and its standard library. No API key, external ZIP, model service or database is required for this command.

```sh
python -I -S -B text2gql/replay.py --output text2gql-results.json
```

The command recomputes the summary, compares it with `expected.json`, joins all 3,783 IDs and both terminal grades to [the five-benchmark scorecard](../data/items.jsonl.gz), and validates each repair against the public fingerprint records. A failed check exits with an error. Omit `--output` to print the JSON.

| History | Correct after first draft | After ≤1 repair | After ≤2 repairs | Logical repairs | Physical send references |
|---|---:|---:|---:|---:|---:|
| Enhanced dual layer + Adaptive | 1,497 | 1,560 | 1,567 | 453 | 616 |
| Adaptive | 1,428 | 1,551 | 1,557 | 610 | 803 |

There are 7,566 terminal grades, 654 different questions with a repair, 1,063 logical repairs and 1,419 physical send references. Each of the 188 second repairs takes the preceding repair's output query as its input. A completed turn's grade carries forward after an arm stops. Thus the first row gains 70 questions, the second gains 129, and neither loses a previously correct first draft. The per-trigger and paired counts in the JSON describe each arm's **own** first-draft errors. For example, 92 of Adaptive's 97 first-repair gains among Adaptive-only first triggers were already correct in the other arm's first draft.

### What the files establish

- [trajectories.jsonl.gz](trajectories.jsonl.gz) records the graph and both arms' chronological grades for every public item. Each actual repair records its trigger (`EXPLAIN_ERROR`, `QUERY_ERROR`, or a completed empty result) and number of physical sends. A completed empty result is compared to the reference in the same manner as other completed results.
- [repair_fingerprints.jsonl.gz](repair_fingerprints.jsonl.gz) joins on public ID, arm and repair turn. It links the graph snapshot, incoming and produced Cypher, triggering database response, diagnostic, logical request and response for each attempt. Cypher and diagnostic digests use exact UTF-8. `request_file_sha` hashes the request file's bytes, while `request_object_sha` uses canonical JSON (sorted keys, UTF-8, compact separators). A null output query marks final length exhaustion and must carry grade `M` (205 rounds).
- Every attempt has a logical-request and response fingerprint. All 356 second sends follow a length-limited first send and share the same logical request. A separate wire-request body fingerprint exists for 529 of the 1,419 send references. A historical reference can be shared between histories; these counts describe references in the selected paths. SHA-256 identifies inputs a reviewer already has. It does not reveal original text or recreate a missing wire body.

## Regrade authorized predictions and observations

[rescore.py](rescore.py) provides two optional commands. The main count replay above remains self-contained.

**Recover original saved predictions.** With authorized access to the original receipt archives, select the matching arm's archive and supply your local paths. The tool checks the archive identity, item, graph, snapshot, turn and individual query hashes. For a trajectory with delivered queries at every turn, optionally export those queries to a new directory for native execution. Supplying the frozen score assets also regrades saved observations using the original reference and comparator.

```sh
python -I -S -B text2gql/rescore.py recover --arm ours_adaptive --archive /path/to/dual-receipts.tgz --score-assets /path/to/score-assets.zip --export-to /path/to/new-dual-predictions
python -I -S -B text2gql/rescore.py recover --arm adaptive --archive /path/to/adaptive-receipts.tgz --score-assets /path/to/score-assets.zip --export-to /path/to/new-adaptive-predictions
```

The default item `text2gql:e8c150257ffa69c0f790ff1e` exercises three delivered predictions per arm. Its saved observations independently score **W → M → C** and **M → M → W**, respectively. This item was deliberately chosen to exercise all three grade classes. It is an interface test. A different delivered repair history can be selected with `--item ID`. The original archives contain third-party content and are outside the public release.

**Grade a fresh observation.** Once a reviewer has generated or obtained a prediction and run it, the independent `score` command accepts ordinary JSON and the authors' evaluator file. The reference must be an independently obtained, completed execution of the authorized reference query. Supply a normalized target observation from the same checked graph snapshot and read-only executor. Place the public item `id`, `graph` and `snapshot` at the top level of both objects. The reference has an `answer` object. The observation additionally has the top-level value `"status": "REPLIED"` and its own `answer`. Completed answers contain `"status": "EXECUTED"`, `"complete": true`, a `columns` array and a `rows` array of positional arrays. An executed empty result has `"rows": []`; retain the actual column metadata. Resolve transport failures before supplying an observation.

```sh
python -I -S -B text2gql/rescore.py score --reference ref.json --observation observed.json --comparator /path/to/ea_cypher.py
```

The command verifies both item identities against the release, checks result width and applies the pinned original `ExecutionEvaluator.compare_results` to positional row sets (including nine-decimal float normalization). The evaluator file is matched by SHA-256 `f88f10991941002a9a2fd9f3b8bdb49a2751705331fe717ee9fe5f5e9d59ced8`. A complete comparison produces `C` or `W`. An uncomparable database outcome after an actual reply produces `M`. The score is for the supplied observation; its provenance depends on the inputs. Those inputs and evaluator-side reference data should be kept separate from inference.

### Prepare a fresh graph execution

1. Obtain the benchmark and graph files from [the upstream distribution](https://github.com/ldbc/Text2GraphQuery-DataGen/blob/7cd94dfa39102bf97753177e52ad6181a1f1e373/README.md#generated-benchmark-dataset). The [question locator instructions](../CB_T2GQL_LOCATORS.md) identify the six test arrays and give a check for each original question digest, file and offset. The source arrays contain 3,826 questions; the published paired denominator is the fixed subset of 3,783. The [license notes](../THIRD_PARTY_NOTICES.md) distinguish the generator's Apache-2.0 license from the separate data ZIP.
2. Restore the corresponding Linux TuGraph **4.5.2** graph from the authors' CSV and import configuration (native `lgraph_import`, `lgraph_server`). Match the engine build, input-file digests, graph name, vertex/edge counts, import configuration and study snapshot before treating an execution as a historical rerun. The public ID alone cannot attest to a re-import. Run a read-only Cypher v2 explain/execute on each delivered prediction; preserve the actual response, column order and rows, including empty results. Authorized reference queries are evaluated independently on the same graph.
3. Apply `rescore.py score` to the resulting JSON. Fresh executions and newly generated queries are measurements of that environment. This release provides the public cohort, scores, repair chains and executable comparison adapter. It includes neither historical prediction text nor a complete portable TuGraph server/import image and its private site configuration.
