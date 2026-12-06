# Recovering the selected MindTheQuery and ZOGRASCOPE questions

The public repositories below contain every question used from these two benchmarks. A reader can recover the exact published row, including its evaluator-side reference, before setting up a model or database. The five-benchmark score replay works offline without these downloads.

| Repository revision | Frozen selection | How to identify the published row |
|---|---:|---|
| [Mind-the-Query, ec4054a](https://github.com/endeavorXx/Mind-the-Query/tree/ec4054a1b7df7e6310efa95c56bb6e7cebc4d161) | 2,410 across bloom50, healthcare and wwc | Read the named JSON array and take the zero-based index. `NL Question` is the original wording and `Cypher` is the reference query. |
| [ZOGRASCOPE, b2f9171](https://github.com/interact-erc/ZOGRASCOPE/tree/b2f91718b1324fdf8c759131d0d7c47c0eb33373) | 3,350 on the POLE graph | Use the pair of CSV filename and string-valued official `id`. The experiment uses `nl` as input. Keep `mr`, `nl_gold_linked` and the gold entity annotations on the evaluator side. |

Join `data/upstream_locations.jsonl.gz` to `data/items.jsonl.gz` on `id`. Each locator gives a path relative to the repository root and the SHA-256 of the original file bytes. For MindTheQuery it supplies `json_index_0based`. For ZOGRASCOPE it supplies `official_id`. The item ledger supplies the UTF-8 question digest. The locator file contains 5,760 rows and no question or query text.

**Why the source position matters.** For 587 eligible MindTheQuery items, the same graph and exact question occur in both the automated and manual test files. Both matches have the same Cypher in this selection. The index preserves which annotation record was used. The frozen selection has 1,528 automated records and 882 manual records across 18 files. In ZOGRASCOPE, 1,396 eligible items also have an exact ID and question match in the other test CSV. Keeping the filename preserves split membership. The official IID and COMP lists apply to `zograscope_test_v1.csv`; `zograscope_length_test_v1.csv` supplies LEN.

## Verify against the public files

Run these commands from the extracted artifact directory. Sparse checkout fetches the question files without the graph dumps. Disabling automatic newline conversion preserves the published file hashes on Windows.

```sh
git clone --config core.autocrlf=false --filter=blob:none --no-checkout https://github.com/endeavorXx/Mind-the-Query.git mtq-source
git -C mtq-source sparse-checkout set Train_Test_Splits
git -C mtq-source -c core.autocrlf=false checkout --detach ec4054a1b7df7e6310efa95c56bb6e7cebc4d161
git clone --config core.autocrlf=false --filter=blob:none --no-checkout https://github.com/interact-erc/ZOGRASCOPE.git zog-source
git -C zog-source sparse-checkout set data schema
git -C zog-source -c core.autocrlf=false checkout --detach b2f91718b1324fdf8c759131d0d7c47c0eb33373
python -I -S -B verify_upstream.py --mindthequery mtq-source --zograscope zog-source
```

The verifier reads 18 MindTheQuery JSON files, two ZOGRASCOPE test CSVs and two official split lists. It checks the file digests and then every selected question. It also checks ZOGRASCOPE's official split and template ID. The clean-input check downloaded those 22 files from the pinned public revisions and recovered **2,410 / 2,410** and **3,350 / 3,350** exact question matches. This establishes question and source-record identity. Model inference, database setup and comparing answers are separate steps. Reference text and validation annotations must stay out of generation prompts.

## Source attribution and graph access

**ZOGRASCOPE.** Francesco Cazzaro, Justin Kleindienst, Sofia Márquez Gomez and Ariadna Quattoni published the benchmark under CC BY 4.0. The artifact carries selected official IDs, template IDs and split assignments. In `method/frozen/cards.json`, five subsets of the published schema retain endpoint types, relation names and the authors' forward and reverse descriptions. This study rekeyed those fields and added model judgments, evidence quotations and the decision used by its checker. The source graph is available separately from the authors and the upstream Neo4j example project. This archive contains no copy of the POLE dump. [Authors' license statement](https://github.com/interact-erc/ZOGRASCOPE/blob/b2f91718b1324fdf8c759131d0d7c47c0eb33373/README.md) · [Original schema](https://github.com/interact-erc/ZOGRASCOPE/blob/b2f91718b1324fdf8c759131d0d7c47c0eb33373/schema/graph_schema.json) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Benchmark graph files](https://github.com/interact-erc/ZOGRASCOPE/tree/b2f91718b1324fdf8c759131d0d7c47c0eb33373/graph) · [POLE upstream](https://github.com/neo4j-graph-examples/pole/tree/179b33ceb4884aa02aba932cd5efc06648a7d0fd)

**Mind the Query.** Vashu Chauhan, Shobhit Raj, Shashank Mujumdar, Avirup Saha and Anannay Jain published the benchmark. The authors' repository and dataset card identify Apache 2.0. This archive supplies selectors, hashes and the study's own outcomes. The authors host the questions, Cypher references and the graph downloads separately. The three graph files relevant here are `bloom-50.dump`, `healthcare-analytics-50.dump` and `wwc2019-50.dump`. The benchmark incorporates graph data from separate sources. Consult applicable graph terms when acquiring or redistributing a dump. [Author repository license](https://github.com/endeavorXx/Mind-the-Query/blob/ec4054a1b7df7e6310efa95c56bb6e7cebc4d161/LICENSE) · [Dataset card](https://huggingface.co/datasets/endeavorXx/Mind-the-Query) · [Graph downloads](https://github.com/endeavorXx/Mind-the-Query/tree/ec4054a1b7df7e6310efa95c56bb6e7cebc4d161/Datasets) · [Authors' description of the source graphs](https://aclanthology.org/2025.emnlp-industry.133/)
