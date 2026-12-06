"""Exercise the prompt and query path on synthetic inputs, entirely offline."""

import argparse
import json

from pipeline import decode_note, decode_query, finish, intent_request, query_request


def choice(content, reason="stop"):
    return {"finish_reason": reason, "message": {"content": content}}


def check(actual, expected):
    if actual != expected:
        raise AssertionError(f"Expected {expected!r}, received {actual!r}")


def main(show):
    schema = {
        "classes": ["Tool", "Room", "Author", "Manual"],
        "relations": {
            "STORED_IN": {"domain": "Tool", "range": "Room"},
            "WROTE": {"domain": "Author", "range": "Manual"},
        },
    }
    public = {"question": "Show the rooms where tools are stored.", "schema": schema}
    note = {"intent": {"unit": "one room holding a tool", "display": "room names"}}
    first = intent_request(public, "example-model")
    check(first["chat_template_kwargs"], {"thinking": False})
    check(first["max_tokens"], 1100)
    check(json.loads(first["messages"][1]["content"].split("Complete public database schema:\n")[1]), schema)
    check(decode_note(choice(json.dumps({"notes": note}))), note)
    check(decode_note(choice('{"notes":[]}')), None)
    check(decode_note(choice('{"notes":{}}', "length")), None)
    check(decode_note(choice('```json\n{"notes":{}}\n```')), None)
    second = query_request(public, note, "example-model")
    check(json.loads(second["messages"][1]["content"]), {"public": public, "notes": note})
    check(second["max_tokens"], 8192)
    check("chat_template_kwargs" in second, False)
    check(json.loads(query_request(public, {}, "example-model")["messages"][1]["content"])["notes"], {})

    correct = "MATCH (t:Tool)-[:STORED_IN]->(r:Room) RETURN r.name"
    reversed_draft = "MATCH (t:Tool)<-[:STORED_IN]-(r:Room) RETURN r.name"
    wrong_relation = "MATCH (t:Tool)-[:WROTE]->(r:Room) RETURN r.name"
    extracted = decode_query(choice(json.dumps({"query": reversed_draft})))
    check(extracted, reversed_draft)
    check(finish(public, "synthetic", extracted, note), (correct, None, ["direction"]))
    check(finish(public, "synthetic", wrong_relation, note), (correct, None, ["endpoint"]))
    check(finish(public, "synthetic", reversed_draft, arm="pure"), (reversed_draft, None, []))
    check(finish(public, "synthetic", reversed_draft, arm="enhanced_direct"), (correct, None, ["public_checks"]))
    check(finish(public, "synthetic", correct), (correct, None, []))
    ambiguous = {"STORED_AT": {"domain": "Tool", "range": "Room"}}
    tied = dict(public, schema=dict(schema, relations={**schema["relations"], **ambiguous}))
    check(finish(tied, "synthetic", wrong_relation, note), (wrong_relation, None, []))
    first_match = "MATCH (t:Tool) MATCH (t)-[:STORED_IN]->(r:Room) RETURN r.name"
    boundary = first_match.replace(" MATCH ", " WITH t MATCH ")
    check(finish(public, "Text2GQL", first_match, note), (boundary, None, ["public_checks"]))
    check(finish(public, "synthetic", first_match, note), (first_match, None, []))
    lost_alias = "MATCH (t:Tool) WITH t.name AS label RETURN t.name"
    check(finish(public, "synthetic", lost_alias, note),
          ("MATCH (t:Tool) WITH t.name AS label RETURN label", None, ["public_checks"]))
    named = dict(public, question="Show the room called Fisher's Bay.")
    literal = "MATCH (r:Room {name: 'Fisher's Bay'}) RETURN r.name"
    check(finish(named, "synthetic", literal, note),
          (literal.replace("Fisher's", "Fisher\\'s"), None, ["public_checks"]))
    family = {"classes": ["Person"], "relations": {"FAMILY_REL": {
        "domain": "Person", "range": "Person", "description": "that has a family relation with",
        "reverse_description": "that is in a family relation with",
    }}}
    arrow = "MATCH (p:Person)-[:FAMILY_REL]->(r:Person) RETURN r.name"
    signed = {"question": "Return family members.", "schema": family}
    check(finish(signed, "synthetic", arrow, note), (arrow.replace("->", "-"), None, ["direction"]))
    check(finish(public, "synthetic", None), (None, "NO_QUERY", []))
    check(finish(public, "synthetic", "MATCH (t:Tool) DELETE t RETURN t"), (None, "READ_ONLY_GUARD_REJECTED", []))
    if show:
        print(json.dumps({"intent_request": first, "synthetic_note": note, "query_request": second,
                          "synthetic_draft": reversed_draft, "checked_query": correct}, indent=2))
    print("PASS: synthetic prompts, JSON reading, schema/card direction, endpoint, ties, "
          "dialect, alias, quoted literal, and final guard")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true", help="print the prompt bodies and worked example")
    main(parser.parse_args().show)
