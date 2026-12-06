# Execution accuracy and resource use for Text-to-Cypher

**Artifact version 1.0.0.** [Permanent record at Software Heritage](https://archive.softwareheritage.org/swh:1:rev:9748ebafdf568d52be67a061a9ca92b8da35f2a6/) · [Download the immutable GitHub release](https://github.com/birdflyi/Dual-Layer-Text2Cypher-Reproducibility/releases/tag/v1.0.0). The files under the release tag are the archived study artifact. This landing page adds the permanent identifier assigned after deposit.

This artifact reproduces the numerical results for 15,371 questions across five benchmarks. It contains item-level outcomes, graph and split keys, historical difficulty votes, recorded inference usage, coded audit observations, and locators into the public inputs. It also includes the study's zero-feedback system prompts and an executable method example. The offline analysis needs only Python 3.9 or later and its standard library.

Start with the [reproduction notes](REPRODUCTION_NOTES.md) for the expected output and the settings most likely to change a fresh run. The [source and licensing inventory](THIRD_PARTY_NOTICES.md) identifies the origin of the included materials and the external inputs to acquire separately. To recover the same questions from upstream distributions, follow the [CypherBench and Text2GQL locator guide](CB_T2GQL_LOCATORS.md) and the [Mind the Query and ZOGRASCOPE locator guide](UPSTREAM_LOCATORS.md).

## Run from the extracted folder

The offline report retains the five-table numbering of the full study. In the main paper, Table 1 compares accuracy, Table 2 gives the six configurations, Table 3 shows MindTheQuery repair trajectories, and Table 4 gives selected split and transfer results. Figures 1, 2 and 3 show the architecture, paired changes and recorded costs. Supplement Tables S1 through S4 give the detailed ablation, diagnosis, cost and transfer results. Figure S1 repeats the paired changes.

```sh
python -I -S -B reproduce.py --output results.json
```

Expect a printed accuracy table and a JSON report. The program checks SHA-256 file digests, joins datasets by item ID, verifies the published integer numerators, recovers the sampled panels, and checks the rounded graph-bootstrap interval endpoints. A complete run needs neither network access, model weights, nor a running database. The output path can be outside the extracted folder. See [the field and result index](DATA.md) for the JSON keys corresponding to each table.

Run the method example separately to inspect its requests and observe a query correction on a synthetic graph. Details and its supported checks are in [the method guide](method/README.md).

```sh
python -B method/smoke.py --show
```

## What a result means

A correct delivered answer is C, a comparable wrong answer is W, and an item that ended without a comparable answer is M. Every eligible item contributes once to its denominator. A complete empty result can be correct. For Cypher-RI on OSDB, the locked historical ledger records one correctness bit per item. The export uses C or N there, with N meaning incorrect or undelivered. Combining W, M, and N as failures reproduces execution accuracy. The other four Cypher-RI benchmark columns preserve the three-way terminal grade.

The analysis distinguishes a change of generator or prompt from a replay of deterministic checks on the same draft. Rescue means that only the second member of an ordered pair is correct. Loss means that only the first is correct. Exact two-sided McNemar tests use only discordant items. The intervals in Table 5 resample graph IDs with replacement and pool the chosen graphs' questions. One graph supplies all three ZOGRASCOPE splits. No between-graph interval is available for that benchmark.

## Obtaining upstream inputs

| Resource | Version or acquisition route |
| --- | --- |
| CypherBench | Use the test questions and graph download instructions in the [benchmark repository](https://github.com/megagonlabs/cypherbench). The five-shot retrieval pool uses its training split. |
| Text2GQL-Bench | Use the Cypher evaluation data and native TuGraph graph preparation described in [Text2GraphQuery-DataGen](https://github.com/ldbc/Text2GraphQuery-DataGen). The evaluation used TuGraph 4.5.2 for this benchmark. |
| Mind the Query | Use the authors' released questions, references and graph preparation instructions. [Benchmark dataset](https://huggingface.co/datasets/endeavorXx/Mind-the-Query) and [project repository](https://github.com/endeavorXx/Mind-the-Query). |
| ZOGRASCOPE | Use the [pinned data repository](https://github.com/interact-erc/ZOGRASCOPE/tree/b2f91718b1324fdf8c759131d0d7c47c0eb33373). Match IID/COMP items to the official test file and LEN items to the official length-test file. |
| OSDB-STKG Challenge-3500 v1.0.0 | Download the question, scoring and reference-layer archives from the tagged release. Verify their SHA-256 digests against DATA.md. To rebuild a graph, use the graph construction scripts from the same tag and the 2023 source records. [Challenge-3500 v1.0.0 release](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/releases/tag/v1.0.0) · [2023 source data, v1.0](https://doi.org/10.5281/zenodo.18817348) |
| Cypher-RI | The weight manifest specifies the authors' [cypher-model revision](https://huggingface.co/Anonymous234/cypher-model/tree/9cddff46203737c647302081145a9dccfc35cd03). Use the 4,192-token setting for the main table. Weight-file checksums are in DATA.md. |
| Retrieval and Adaptive | The fixed retriever uses [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2). The Adaptive protocol follows the [pinned batch implementation](https://github.com/nf202/Text2Graph/tree/90bad253a40594777015fd49ab2214ededefa1b9) with the evolving example pool disabled. |
| Main and secondary generators | The main runs used the served DeepSeek-V4.1-Flash-1017 build. The secondary endpoint reported Qwen/Qwen4-35B-A3B. The frozen run records identify served models but supply no portable weight digest for either service. |

## Verifying the OSDB column

The v1.0.0 release fixes the 3,500 questions, graphs, references and difficulty labels. Seven historical configurations supplied the votes used to select 1,378 hard, 1,072 middle and 1,050 easy questions. The later ★ evaluation kept those labels and measured the same questions under the shared DeepSeek protocol. It publishes 13 distinct configurations across the accuracy and ablation tables, totaling 45,500 item grades. [Frozen benchmark assets](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/releases/tag/v1.0.0) · [★ results, per-question grades and verifier at commit `02fe5ba59764fcaad5d6b2ab15bb18028bab01d8`](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/tree/02fe5ba59764fcaad5d6b2ab15bb18028bab01d8/evaluation/star-2026-12-05)

For an independent check of the OSDB column, obtain the repository at that commit and put the v1.0.0 questions and scoring ZIPs in its root. Run this command from the repository root with the files already on disk.

```sh
python -I -S -B evaluation/star-2026-12-05/verify.py
```

The public verifier recomputes C/W/M counts and percentages overall and within each frozen difficulty band. For the complete five-benchmark tables, run this archive's `reproduce.py` as described above. These are separate versioned artifacts.

## Repeating generation and database evaluation

1. Reconstruct the upstream graphs under their applicable redistribution and access terms. Match the item, graph and snapshot identifiers in the item ledger. Match the verbatim question's UTF-8 digest when upstream question identifiers differ. For OSDB, import each graph separately, using that question's schema. Reserve expected outputs, reference queries, historical votes, difficulty labels and published item grades for evaluation after generation.
2. Apply the five benchmark-specific Direct system prompts or the dual-layer prompts in the prompt file. The note stage receives the public question, optional public building blocks, the dictionary and complete schema. The query stage receives the public input and a notes object. Use an empty object for the NoNotes arms. The pure and checked arms share the same query draft when evaluating deterministic changes. Keep the read-only guard active in all configurations.
3. For the main generator, use temperature 0, top-p 1, query reasoning enabled and an 8,192-token query/repair output cap. The separate note call disables reasoning and uses 1,100 tokens. Allow one identical-parameter resend at length truncation per stage. Pin both arms of each comparison to the same model service instance. A repeat run on another service or serving revision can yield different text.
4. For five-shot evaluation, retrieve the same five ordered examples from the training pool for both arms, exclude the target graph, and resolve ties by item ID. Only query generation sees the examples. The one-feedback arm repairs an eligible execution error once. The Adaptive arms share public schema hints and may repair an eligible error or a complete empty result at most twice. Give each arm its own prior query and observation. Score the protocol's final answer.
5. Execute read-only queries on the target graph using the benchmark's native engine. Apply the frozen per-item order, column and multiplicity policy. Compare entity-valued predicted and reference results in the same session for Mind the Query and ZOGRASCOPE. Include stopped, rejected and unscorable items. Retain the final observations and attach measured tokens and actual attempts to each configuration.
6. For the secondary panel, select 100 items per benchmark in proportion to graph membership as implemented in the replay. Apply the same checks. One standard outer Markdown fence was removed after the original reader accepted zero of 500 notes. The follow-up issued 493 second-stage requests and did not resend the three truncations. Seven notes truncated before admission. This is a format-adapted panel.

Table replay starts at the frozen observations. The full database images, licensed texts, row-valued execution receipts, complete model inputs and service builds are outside this package. Recomputing a grade from a newly generated query requires those upstream dependencies and benchmark-specific comparison rules. Diagnoses and audit labels are observations assigned during review; summing them does not independently re-adjudicate the underlying queries. Prompt or rule development had included at least 71 IID, 95 COMP and 114 LEN ZOGRASCOPE items. The split and difficulty analyses describe the observed cohort.
