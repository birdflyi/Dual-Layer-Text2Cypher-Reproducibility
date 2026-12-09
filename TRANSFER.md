# Cross-model transfer and routing replay

The table and figure numbers below follow the archived v3.4 layout. For paper v4.4 use [the evidence map](EVIDENCE_MAP.md), including the transfer results in Table 8.
Run from the repository root with Python 3 and its standard library.

```sh
python scripts/replay_transfer.py --output transfer_results.json
```

The program first checks all three panels against the same 500 item identifiers in the five-bank ledger (100 per benchmark). It reports every outcome as correct (C), comparable wrong (W), or undelivered (M). Accuracy uses all 500 questions. A gain changes W or M into C. A loss changes C into W or M. Paired tests use the two-sided exact McNemar test on the two discordant counts.

| Paper evidence | JSON output |
| --- | --- |
| Table 8A, accuracy by bank, raw/checked drafts, paired changes | `models`, `parser_admission` |
| Table 8B, stage totals, reasoning share, latency, recorded route costs, matched L2 | `glm_usage` |
| Table 8C, accuracy by observed final B L1 output length | `glm_length_buckets` |
| Table 9, wrapper eligibility and recovery, resource tradeoffs and execution-feedback evidence | `parser_admission`, `models.GLM.pairs`, `glm_usage`, `feedback_boundary` |
| Figure 6, cross-model checks and retrospective delivery policies | `models`, `retrospective_thresholds` |

### What the ledgers contain

- `data/qwen.jsonl.gz` covers Qwen4-35B-A3B. `data/qwen38_27b.jsonl.gz` covers Qwen3.8-27B. Both preserve the published item ID, final grades, two parser-admission flags, and categorical completion information. The fence-tolerant flag includes native successes. Qwen4 admitted 493 after stripping one fence, with seven length-limited cases. Qwen3.8 admitted 121 natively plus 379 after stripping one fence.
- `data/glm_flash.jsonl.gz` covers GLM-5.3-Flash on the same items. The fields are the public panel ID, benchmark name, A/B L1 admission categories, final grades, and a stage-keyed list of sends in chronological order. The only per-send fields are `finish` (a categorical status), `prompt`, `output`, `reason` (token counts) and `seconds` (elapsed HTTP time including queueing). Missing counters are JSON null.
- GLM's frozen reader admits a native `notes` object (`strict`) or the same object inside one Markdown code fence (`fence`). A1 adds the single-key, object-valued `intent` form (`bare`). A2 additionally routes the remaining eight syntax failures to the stored single-stage NoNotes result. B uses the default thinking/8,192 note budget and the same wrapper tolerance. All 500 B notes qualify, so B1 and B2 coincide. The five-bank default and the GLM low-effort note policy are documented separately in the package.
- Stage keys `intent` and `with_notes` cover the frozen GLM run. `a_extra_l2` holds the new query generation for the 63 newly admitted A notes. `b_l1` and `b_l2` cover the default-thinking intervention. Retries occupy distinct send records within a stage. Direct versus Enhanced Direct and Pure versus Ours use the same underlying generation for each respective pair.

### Accounting and interpretation

Table 8B totals include every recorded send, including length-limited first attempts. Output already includes reasoning. The reasoning-share denominator includes outputs with a reported reasoning count. P50 is the median; P95 is the nearest-rank 95th percentile of the final observed output per question. The observed GLM-B length buckets end at 1,100, 2,048, 4,096 and 8,192 inclusive. One L2 send in each of A and B lacks token usage. Route cost uses the study-time list rates CNY 0.8 and 2.8 per million input and output tokens, respectively. Route latency sums HTTP times over selected sequential stages per item before taking the median. Routes share calls and their totals overlap.

Figure 6 reuses the saved B outcome up to each threshold and the saved NoNotes grade (or M for fail-closed) above it. The 2,048 threshold gives 238 correct among 393 retained items plus 43 among 107 fallback items, or 281/500. Relative to measured B1 this is 12 gains and five losses. The trimmed-output fraction is a hypothetical reduction in final L1 output lengths. A fresh generation under a different cap can yield different text, grades, and costs.

For the MindTheQuery feedback boundary, `feedback_boundary` reports gross losses, gross gains and net changes separately. The enhanced adaptive arm lost 84 correct drafts and rescued 14. Adaptive lost 79 and rescued 37. Among the losses, 44 and 41 respectively followed C → C → M with a final truncation. Across five banks, the error-only one-turn enhancement rescued 83 with zero losses and used 215 additional calls. These quantities come from the original DeepSeek outcome, cost and trajectory ledgers.

The panel ledgers support offline replay of scores, admissions and the recorded GLM usage. They do not contain question text, model completions, raw database results, request bodies, provider error text or service addresses. Parser-admission categories in the public panel are frozen measurements. Inspecting the contents of an individual note requires regenerating it from the separately licensed inputs.
