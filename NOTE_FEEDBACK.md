# Does the intent note help when both methods can repair once?

This comparison crosses two choices on the same 15,371 questions. The generator receives a frozen intent note or uses the same query template without one. Each first draft is scored both on its own and after a policy that permits one repair on an eligible target-database error. A successful empty result is final. Error eligibility is evaluated on each arm's own first draft, so its repair pool can differ from the other arm's.

| Intent note | Correct before repair | Eligible questions | Correct after repair | Gained / lost to repair |
|---|---:|---:|---:|---:|
| Omitted | 8,703 (56.62%) | 174 | 8,766 (57.03%) | 63 / 0 |
| Included | 8,801 (57.26%) | 200 | 8,884 (57.80%) | 83 / 0 |

With the repair policy on both arms, the note-conditioned arm alone was correct on 674 questions and the arm without notes alone was correct on 556. That gives a net gain of 118 answers (+0.77 percentage points, two-sided exact McNemar *p* = 0.000843). OSDB-STKG contributed +126, with a combined −8 across the other four benchmarks.

The additional contribution of allowing repair is a separate comparison. Repair rescued a question only on the note-conditioned arm in 69 cases, only on the arm without notes in 49, and on both in 14 (paired *p* = 0.0798 for 69 versus 49). Among the 80 questions eligible on both sides, the corresponding counts are 6, 3 and 14 (*p* = 0.508 for 6 versus 3). The observed 20-answer difference in repair gains provides limited evidence for an interaction between notes and repair.

## Replay

From the repository root, with Python 3.9 or later:

```sh
python reproduce.py --output results.json
```

The report includes the following fields.

| Key | Meaning |
|---|---|
| `accuracy.no_notes_fb` | Five benchmark counts, micro and macro accuracy. The benchmark order is recorded in `benchmark_order`. |
| `paired_changes` | Per-benchmark and pooled correct/wrong/missing transitions, recoveries, losses and exact paired tests. The comparison `no_notes_fb -> ours_fb` holds feedback policy fixed. |
| `note_feedback` | Per-benchmark and pooled trigger counts, overlap, paired repair gains, source-node reuse counts and incremental repair token counts. |
| `cost.no_notes_fb` | Full cost of the no-note first drafts plus triggered repairs. |
| `cost.<method>.frontier_including_ablation` | Pareto membership across all 12 costed configurations using recorded tokens and final correct counts. Five-shot rows have incomplete token coverage, so their plotted costs are lower bounds. `main_frontier` retains its older ten-row scope. |

## What the public records contain

[`data/note_feedback.jsonl.gz`](data/note_feedback.jsonl.gz) contains one record for each of the 294 distinct public item IDs with a repair in either arm. The other questions keep their arm's original grade. The original draft grades and note-conditioned repair grades come from `data/items.jsonl.gz`. The baseline per-question usage comes from `data/cost.jsonl.gz`.

Each new record lists the physical repair send count for the note-conditioned arm. For the arm without notes it lists the final grade, whether the repair ran on the original draft's physical node, and the input, output, reasoning-token counts and finish reason for each physical repair send. Reasoning tokens are included in output tokens. The original draft's physical node was available for 90 of the 174 repairs. The other 84 used the same model image and decoding settings on a different node. Route assignment was based on availability.

The 174 no-note repairs required 182 physical sends, including eight second sends after a length limit. Four of the second sends also hit the limit. Final repair grades were 63 correct, 44 wrong with a comparable answer and 67 without a comparable answer. The additional sends consumed **3,294,846 tokens**, including 2,780,042 input and 514,804 output tokens. Across the entire arm, first drafts and repairs consumed **119,562,492 tokens in 16,392 physical sends**. Median usage was 3,673 tokens per question and every physical send had a usage record.
