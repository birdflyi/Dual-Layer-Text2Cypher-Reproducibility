# Recreating the four printed figures and Table 6 (manuscript v4.4)

Run these commands from the package directory. The four PDF renderers use Matplotlib (tested with 3.10.6). The numerical replays use only the Python standard library.

```sh
python scripts/make_fig1_running_example.py --output output/fig1_running_example.pdf
python scripts/make_fig2_architecture.py --output output/fig2_architecture.pdf
python scripts/make_fig3_gains.py --output output/fig3_gains.pdf
python scripts/make_fig4_cost.py --output output/fig4_cost.pdf
python scripts/replay_paired_findings.py --output output/table6_paired_findings.json
python -I -S -B text2gql/replay.py --output output/table6_text2gql.json
```

In a clean copy of this package, all four PDFs were rendered in an empty working directory. At 144 dpi their pixels matched the four v4.4 manuscript figure assets using Matplotlib 3.10.6. This checks the published graphics with this renderer. The per-figure evidence below explains which empirical claims can be recalculated. PDF creation timestamps and different plotting environments may change the bytes.

**Figure 1.** The two endpoints play different roles. In a reference record, the referenced pull request is the target. In a merge record, the merged pull request is the source. Both runs used the same question and graph. The displayed fragments identify the key used to group merge events before matching prior references. The two executions yielded 0 and 21 rows, respectively. Neither issued query received a deterministic edit.

The question paraphrase and two short role excerpts in `data/fig1_osdb_case.json` derive from OSDB-STKG Challenge-3500 v1.0.0, under CC BY 4.0. The Challenge authors credit Zehua Lou, Frank Zhao, Fenglin Bi and X-lab for the underlying reference network. The study shortened the question, selected the two role descriptions shared with the saved note, and excerpted its own two issued queries. Whitespace is normalized for display and ellipses indicate omitted clauses. The full question can be located by the included `id` in the release's `OSDB_STKG_3500_QUESTIONS.zip`. [Benchmark v1.0.0](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/releases/tag/v1.0.0) · [Attribution and licenses](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/blob/02fe5ba59764fcaad5d6b2ab15bb18028bab01d8/README.md#attribution-and-licenses) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Original reference-network record](https://doi.org/10.5281/zenodo.18817348)

To verify the public source, add `--questions-zip /path/to/OSDB_STKG_3500_QUESTIONS.zip` to the Figure 1 command. It checks the question's UTF-8 SHA-256, graph identifier and quoted roles. For each study arm the package retains the SHA-256 of the full issued query, six display fragments, the recorded grade, edit count, row count and a result digest. The result digest covers a UTF-8 JSON object with keys `columns` and `rows`, sorted object keys, no ASCII escaping, and compact separators. Column and row order are preserved. The with-note and reference digests agree. These are checks on the archived execution, with no raw result records included.

**Figure 2.** The diagram shows which public inputs reach each stage. The lower strip sums the recorded diagnostic classifications in `errors.jsonl.gz` for the 180 executed wrong answers. The audit first localized 4 to the note and 27 to the issued query, with 149 mixed or unresolved.

**Figure 3.** Five paired comparisons use the 15,371 common items in `items.jsonl.gz`. The +807 contrast changes the generation contract (prompt, format and parser). Adding the note under the same query template yields +105 before deterministic checks and +98 after them. On the same raw queries, the checks yield +186 for the no-note path and +179 for the note-conditioned path.

**Figure 4.** The renderer uses `load_cost_report()` in [reproduce.py](reproduce.py). The frozen [item grades](data/items.jsonl.gz) and [cost ledger](data/cost.jsonl.gz) supply the original observations. The [feedback supplement](data/note_feedback.jsonl.gz) supplies the eligible repairs. For NoNotes + 1-FB, the replay inherits the untriggered first drafts, applies the recorded repair outcomes, and adds repair usage to the underlying first-draft cost. This yields **8,766/15,371 correct (57.03%) at 119,562,492 recorded tokens**, with usage present for all 16,392 physical calls. The filled gold diamond marks this configuration. The open diamond marks NoNotes without feedback. The dashed line traces the ten baseline and note-enabled configurations. The solid line includes both NoNotes configurations, for twelve points in total. Each frontier uses observed totals. Right-pointing triangles mark token lower bounds, with the number of calls missing usage in brackets.

**Table 6.** The paired-results report reconstructs the diagnostic audit, the MindTheQuery per-graph rates and first-draft-to-final repair scores over 2,410 questions. It carries the last observed grade through later turns after repair stops. Table 6C's `all_missed` is defined over the historical eleven non-ablation configurations (268/2,410). The printed accuracy table has thirteen rows. The paired report also retains the original fourteen-configuration sensitivity analysis. The [Text2GQL replay](text2gql/README.md) reconstructs the separate Table 6B repair comparison, including the first stage that triggered repair and its outcome.

## Two figures retained from earlier manuscript versions

The current paper presents the strata and cross-family results in Tables 7 and 8. These two scripts remain available for readers comparing the earlier six-figure draft.

```sh
python scripts/make_fig5_strata_splits.py --output output/fig5_strata_splits.pdf --values output/fig5_values.json
python scripts/make_fig6_boundary.py --output output/fig6_boundary_thinking.pdf
```

**Figure 5.** Bar heights and annotations are calculated from question outcomes in `items.jsonl.gz`, grouped by the frozen OSDB vote strata and official ZOGRASCOPE splits. Its renderer reimplements the publication layout. All 24 plotted percentages agree with Table 7A and all seven percentage-point annotations match the paper figure. The optional `--values` argument exports numerators, denominators and unrounded differences for separate inspection.

**Figure 6.** The left panel counts paired changes in correctness on the same 500 question IDs. The right panel compares two offline policies on the recorded GLM L1 outputs. For each threshold, it retains the saved two-stage outcome for outputs at or below the threshold. Above the threshold it either counts the question as undelivered or uses its saved NoNotes grade. The threshold uses total output tokens, including reasoning, on the final L1 attempt. Changing a live model's generation cap could produce a different output. The 2,048-token fallback point gives 281 correct out of 500 under this replay.
