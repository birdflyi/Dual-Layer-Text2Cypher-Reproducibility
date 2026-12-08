# Recreating Figures 1–6 and the Table 5 paired counts

Run these commands from the package directory. They read the local ledgers. Python's standard library suffices for the Table 5 report. The six PDF commands also require Matplotlib (tested with 3.10.6).

```sh
python scripts/make_fig1_running_example.py --output output/fig1_running_example.pdf
python scripts/make_fig2_architecture.py --output output/fig2_architecture.pdf
python scripts/make_fig3_gains.py --output output/fig3_gains.pdf
python scripts/make_fig4_cost.py --output output/fig4_cost.pdf
python scripts/make_fig5_strata_splits.py --output output/fig5_strata_splits.pdf --values output/fig5_values.json
python scripts/make_fig6_boundary.py --output output/fig6_boundary_thinking.pdf
python scripts/replay_paired_findings.py --output output/table5_paired_findings.json
```

**Figure 1.** The two endpoints play different roles. In a reference record, the referenced pull request is the target. In a merge record, the merged pull request is the source. Both runs used the same question and graph. The displayed fragments identify the key used to group merge events before matching prior references. The two executions yielded 0 and 21 rows, respectively. Neither issued query received a deterministic edit.

The question paraphrase and two short role excerpts in `data/fig1_osdb_case.json` derive from OSDB-STKG Challenge-3500 v1.0.0, under CC BY 4.0. The Challenge authors credit Zehua Lou, Frank Zhao, Fenglin Bi and X-lab for the underlying reference network. The study shortened the question, selected the two role descriptions shared with the saved note, and excerpted its own two issued queries. Whitespace is normalized for display and ellipses indicate omitted clauses. The full question can be located by the included `id` in the release's `OSDB_STKG_3500_QUESTIONS.zip`. [Benchmark v1.0.0](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/releases/tag/v1.0.0) · [Attribution and licenses](https://github.com/birdflyi/OSDB-STKG-Challenge-3500/blob/02fe5ba59764fcaad5d6b2ab15bb18028bab01d8/README.md#attribution-and-licenses) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Original reference-network record](https://doi.org/10.5281/zenodo.18817348)

To verify the public source, add `--questions-zip /path/to/OSDB_STKG_3500_QUESTIONS.zip` to the Figure 1 command. It checks the question's UTF-8 SHA-256, graph identifier and quoted roles. For each study arm the package retains the SHA-256 of the full issued query, six display fragments, the recorded grade, edit count, row count and a result digest. The result digest covers a UTF-8 JSON object with keys `columns` and `rows`, sorted object keys, no ASCII escaping, and compact separators. Column and row order are preserved. The with-note and reference digests agree. These are checks on the archived execution, with no raw result records included.

**Figure 2.** The diagram shows which public inputs reach each stage. The lower strip sums the recorded diagnostic classifications in `errors.jsonl.gz` for the 180 executed wrong answers. The audit first localized 4 to the note and 27 to the issued query, with 149 mixed or unresolved.

**Figure 3.** Five paired comparisons use the 15,371 common items in `items.jsonl.gz`. The +807 contrast changes the generation contract (prompt, format and parser). Adding the note under the same query template yields +105 before deterministic checks and +98 after them. On the same raw queries, the checks yield +186 for the no-note path and +179 for the note-conditioned path.

**Figure 4.** `cost.jsonl.gz` supplies recorded input and output tokens and counts of physical calls missing usage. `items.jsonl.gz` supplies the accuracy numerator. Triangular markers and bracketed missing-call counts identify lower bounds. The dashed frontier is calculated across the ten main configurations using observed totals. The separate NoNotes point is outside that calculation.

**Figure 5.** Bar heights and annotations are calculated from question outcomes in `items.jsonl.gz`, grouped by the frozen OSDB vote strata and official ZOGRASCOPE splits. Its renderer reimplements the publication layout. All 24 plotted percentages agree with Table 7A and all seven percentage-point annotations match the paper figure. The optional `--values` argument exports numerators, denominators and unrounded differences for separate inspection.

**Figure 6.** The left panel counts paired changes in correctness on the same 500 question IDs. The right panel compares two offline policies on the recorded GLM L1 outputs. For each threshold, it retains the saved two-stage outcome for outputs at or below the threshold. Above the threshold it either counts the question as undelivered or uses its saved NoNotes grade. The threshold uses total output tokens, including reasoning, on the final L1 attempt. Changing a live model's generation cap could produce a different output. The 2,048-token fallback point gives 281 correct out of 500 under this replay.

**Table 5.** The JSON report gives the first supported divergence and overlapping query-difference counts among 180 executed wrong answers in the 200-question audit, MindTheQuery draft and repair scores over 2,410 questions, and per-graph rates. A question keeps its last observed grade in later turns. `all_missed` uses the eleven Table 1 configurations. The JSON separately shows the fourteen-configuration sensitivity check. It also returns the OSDB difficulty-band note flips and the paired component increments used in the text. Counts and exact denominators are retained alongside displayed graph percentages.
