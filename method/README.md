# Offline method example

From the reproducibility package root, run the following command with Python 3.9 or later. It uses the standard library.

```sh
python -B method/smoke.py --show
```

The example prints the two request bodies, a synthetic note, a draft with a reversed arrow and the checked query. Its assertions also exercise an incompatible relationship with a unique replacement, a tie between two possible replacements, a signed same-type relationship, a TuGraph clause boundary, a projection alias, a quoted literal and rejection of a write. All questions, drafts and results in the example are synthetic. The frozen relationship-card configuration supplies the schema descriptions for the signed example.

## Interface

- `pipeline.intent_request(public, model)` constructs the primary zero-shot intent request, including selected public facts, the graph dictionary and the complete schema. Both system templates are read from `../data/prompt_templates.json`.
- `pipeline.decode_note(choice)` reads an object-valued note from a completed response. A missing or invalid note stops dual-layer generation. `pipeline.query_request(public, notes, model)` constructs the second request. NoNotes uses an empty object at this stage.
- `pipeline.decode_query(choice)` extracts the dual-layer draft. `pipeline.finish(public, bench, raw, notes, arm)` accepts an extracted draft and returns its final query, rejection reason and changed stages. Use `dual` for the full checker, `enhanced_direct` for the common checks and `pure` for the read guard. For NoNotes or Enhanced Direct, omit the notes argument or pass `None` so that the question supplies the checking context. The benchmark string `Text2GQL` enables the TuGraph boundary rule.

## Source and coverage

`frozen/` contains inference-time functions recovered from the archived controller source. The endpoint and direction rules, note-conditioned rewrites, dialect handling, identity binding and read guard use their original function bodies. The five stored relationship judgments include their two votes. `provenance.json` gives source and distributed file hashes and lists extracted definitions. For experiment drivers with offline analysis or transport side effects, the package includes only the required definitions and imports. The two system texts match the frozen prompt configuration. The `pipeline.py` entry points reproduce the archived zero-feedback call order using these local modules.

The package constructs requests and checks supplied drafts offline. It includes no model service, benchmark databases or reference executor. The final read guard is the application's lexical check. Database-side read validation and answer comparison belong to execution. Five-shot retrieval, repair loops, native Direct response parsing and the second-generator parser adjustment fall outside this example. Use the package-level commands to recompute the reported aggregates from saved outcomes.
