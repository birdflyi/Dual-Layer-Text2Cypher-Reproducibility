# Related-work comparison (historical v3.4 Table 10)

This is the authors' qualitative coding of ten representative papers and the present study, transcribed from the v3.3 manuscript. Each linked paper is the source to consult when reviewing a code. The table documents coverage of evaluation questions; it contains no model predictions, ranks, measured effect sizes or claims of acceptance for the present manuscript.

| Study and primary source | Domain | Graph | Tiers | Denom | Draft | Turns | Cost | Transfer |
|---|---|---|---|---|---|---|---|---|
| [DAIL-SQL](https://doi.org/10.14778/3641204.3641221) | SQL | — | P | P | — | — | S | P |
| [NL2SQL360](https://doi.org/10.14778/3681954.3682003) | SQL | — | P | P | — | — | S | P |
| [NL2SQLBench](https://doi.org/10.14778/3796195.3796211) | SQL | — | S | P | — | S | S | P |
| [Schema Subsetting](https://doi.org/10.14778/3819518.3819531) | SQL | — | S | P | — | — | S | P |
| [LDBC SNB BI](https://doi.org/10.14778/3574245.3574270) | Graph engine | S | — | — | — | — | — | — |
| [CypherBench](https://aclanthology.org/2025.acl-long.438/) | Text2Cypher | P (Neo4j) | — | P | — | — | — | P |
| [Mind the Query](https://aclanthology.org/2025.emnlp-industry.133/) | Text2Cypher | P (Neo4j) | — | S | — | — | — | P |
| [ZOGRASCOPE](https://aclanthology.org/2025.findings-emnlp.227/) | Text2Cypher | P (Neo4j) | P | P | — | — | — | P |
| [Text2GQL-Bench](https://arxiv.org/abs/2602.11745v1) | Text2GQL | S | — | P | — | — | — | P |
| [Adaptive Text2GQL](https://aclanthology.org/2026.acl-long.804/) | Text2GQL | P | — | P | — | P | — | — |
| [This study](EVIDENCE_MAP.md) | Text2Cypher | S | S | S | S | S | S | S |

**Legend.** S corresponds to the manuscript's check mark for systematic quantitative coverage. P corresponds to its open circle for partial or single-axis coverage. A dash means that the authors credited no coverage on this axis in the cited work. The three qualifiers “Neo4j” carry over from the printed table. These judgments depend on the scope of the papers and the definitions below. There is no row total.

| Column | Question asked when reading a paper |
|---|---|
| Graph | Does it study graph querying across graph engines or query dialects? For the engine benchmark this concerns the graph workload itself. |
| Tiers | Does it compare methods under matched external resources, such as examples, schema hints or feedback opportunities? |
| Denom | Do undelivered answers stay in the denominator, and are legitimate empty answers handled explicitly? |
| Draft | Does it isolate pre-execution checks by measuring how the outcome changes for the **same generated draft**? |
| Turns | Does it report what repair changes across turns, including correct drafts lost? |
| Cost | How systematically does it evaluate token expenditure against answer accuracy or the cost–accuracy frontier? |
| Transfer | Does it test model-family transfer and stage-specific interface or reasoning-budget effects? A cross-model comparison alone can support partial coverage. |

The corpus scores and this matrix have separate provenance. Updating a score changes no literature code. To revise a cell, document the relevant passage in the cited version and record the axis and rationale for the editorial change.
