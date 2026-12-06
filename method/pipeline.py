"""Offline entry points for the zero-feedback dual-layer method."""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "frozen"))

import graph_rules as core
from literal_serialization_trial import serialize
from measurement_guard import ReadOnlyViolation, read_query
from operator_flow_alias_trial import rewrite
from operator_terminal_place_v1 import repair
from public_identity_binding_v2 import bind
from query_transfer_v21 import finalize_generation
from tugraph_match_boundary_v1 import lower

TEMPLATES = json.loads((HERE.parent / "data" / "prompt_templates.json").read_bytes())
CARDS = json.loads((HERE / "frozen" / "cards.json").read_bytes())


def compact(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def schema_signature(schema):
    signature = {"edges": core.build(schema)["edges"], "cards": {}}
    relations = schema.get("relations", {})
    if isinstance(relations, dict):
        for key, entry in CARDS.items():
            card = entry["card"]
            relation = relations.get(card["relation"], {})
            observed = tuple(relation.get(k) for k in ("domain", "range", "description", "reverse_description"))
            expected = tuple(card[k] for k in ("start", "end", "forward", "reverse"))
            if observed == expected:
                signature["cards"][card["relation"]] = key
    return signature


def intent_request(public, model):
    """Construct the zero-shot intent request using the public question and complete schema."""
    question, schema = public["question"], public["schema"]
    facts = [item["facts"] for item in core.select(question, core.catalog(schema))]
    text = json.dumps(question, ensure_ascii=False)
    if facts:
        text += "\n\nOptional public building blocks:\n" + compact(facts)
    text += "\nPublic graph dictionary:\n" + compact(core.build(schema))
    text += "\nComplete public database schema:\n" + compact(schema)
    return {
        "messages": [{"role": "system", "content": TEMPLATES["intent"]}, {"role": "user", "content": text}],
        "temperature": 0, "max_tokens": 1100, "chat_template_kwargs": {"thinking": False},
        "model": model, "top_p": 1,
    }


def decode_note(choice):
    """The primary run expects an object-valued note and a normally completed response."""
    note = core.decode({"choice": choice}, False).get("notes")
    return note if isinstance(note, dict) else None


def query_request(public, notes, model):
    """Pass {} for the NoNotes generation arm."""
    return {
        "messages": [
            {"role": "system", "content": TEMPLATES["dual_query"]},
            {"role": "user", "content": json.dumps({"public": public, "notes": notes}, ensure_ascii=False)},
        ],
        "temperature": 0, "max_tokens": 8192, "model": model, "top_p": 1,
    }


def decode_query(choice):
    """Read the query from the dual-layer JSON response before postprocessing."""
    return core.safe_query(core.decode({"choice": choice}).get("query"))


def finish(public, bench, raw, notes=None, arm="dual"):
    """Return (delivered query, rejection reason, changed stages) for an extracted draft.

    dual also covers NoNotes. Omit notes for NoNotes and Enhanced Direct.
    pure applies only the final read guard to the same extracted draft.
    """
    if arm not in ("dual", "enhanced_direct", "pure"):
        raise ValueError("Unknown checking arm")
    if not raw:
        return None, "NO_QUERY", []
    if notes is None:
        notes = {"intent": {"question": public["question"]}}
    draft, changes = raw, []
    if arm == "dual":
        signature = schema_signature(public["schema"])
        _, conflicts, _ = core.inspect(draft, signature)
        if len(conflicts) == 1:
            conflict = conflicts[0]
            options = core.options(draft, conflict, signature)
            if options and sum(candidate["cost"] == options[0]["cost"] for candidate in options) == 1:
                draft = draft[:conflict["start"]] + options[0]["bridge"] + draft[conflict["end"]:]
                changes.append("endpoint")
        directed = core.transform(draft, signature, CARDS)[2]
        if directed != draft:
            draft = directed
            changes.append("direction")
    if arm != "pure":
        initial = {"query": draft, "response_sha": hashlib.sha256(draft.encode()).hexdigest()}
        checked = finalize_generation(public, notes, initial)["query"]
        checked = repair(rewrite(checked))
        if bench == "Text2GQL":
            checked = lower(checked)
        checked = serialize(public["question"], checked)
        checked = bind(checked, public["question"], public.get("entity_candidates") or [])
        if checked != draft:
            draft = checked
            changes.append("public_checks")
    if not draft:
        return None, "NO_QUERY", changes
    try:
        return read_query(draft), None, changes
    except ReadOnlyViolation:
        return None, "READ_ONLY_GUARD_REJECTED", changes
