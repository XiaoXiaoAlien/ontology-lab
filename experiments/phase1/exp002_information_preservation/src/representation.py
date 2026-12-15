from copy import deepcopy
import json


CORE = ("subject", "predicate", "object", "direction")
EVENT_FIELDS = ("roles", "time", "instance", "event_relations", "event_mentions")
EVIDENCE_FIELDS = ("evidence", "source_versions")
MUTATION_KEYS = {"dropped_negative_sign": "negative_sign",
                 "incorrect_variable_binding": "wrong_variable",
                 "universal_preheat_mapping": "universal_preheat"}


def text_clause(key, value):
    # One human-readable description shared in all arms. The decoder does not parse it as fields.
    return key + ": " + json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n"


def encode(fact, form):
    core = {key: fact[key] for key in CORE}
    payload = {"kind": fact["kind"], "description": "".join(
        text_clause(key, value) for key, value in fact.items() if key != "kind")}
    if form == "spo":
        payload["triple"] = [core["subject"], core["predicate"], core["object"]]
    elif form == "event":
        payload["event"] = {"arguments": {"actor": core["subject"], "theme": core["object"]},
                            "action": core["predicate"], "direction": core["direction"]}
        if fact["kind"] == "event":
            payload["event"]["slots"] = {field: fact[field] for field in EVENT_FIELDS if field in fact}
    elif form == "qualified":
        payload["claim"] = {"assertion": core, "qualifiers": {
            key: value for key, value in fact.items() if key not in (*CORE, *EVIDENCE_FIELDS, "kind")},
            "provenance": {key: fact[key] for key in EVIDENCE_FIELDS if key in fact}}
    elif form == "nary":
        payload["relation_instance"] = {"type": core["predicate"], "arguments": [
            {"role": "subject", "value": core["subject"]}, {"role": "object", "value": core["object"]}],
            "direction": core["direction"],
            "slots": [{"role": key, "value": value} for key, value in fact.items() if key not in (*CORE, "kind")]}
    else:
        raise ValueError(form)
    return payload


def decode(payload, form):
    if form == "spo":
        head, relation, tail = payload["triple"]
        info = {"subject": head, "predicate": relation, "object": tail, "direction": "subject_to_object"}
    elif form == "event":
        event = payload["event"]
        info = {"subject": event["arguments"]["actor"], "predicate": event["action"],
                "object": event["arguments"]["theme"], "direction": event["direction"], **event.get("slots", {})}
    elif form == "qualified":
        claim = payload["claim"]
        info = {**claim["assertion"], **claim["qualifiers"], **claim["provenance"]}
    elif form == "nary":
        relation = payload["relation_instance"]
        info = {**{x["role"]: x["value"] for x in relation["arguments"]},
                "predicate": relation["type"], "direction": relation["direction"],
                **{x["role"]: x["value"] for x in relation["slots"]}}
    else:
        raise ValueError(form)
    return info, payload["description"]


def round_trip(fact, form):
    serialized = json.dumps(encode(fact, form), ensure_ascii=False)
    decoded, text = decode(json.loads(serialized), form)
    return serialized, decoded, text


def matches(expected, observed):
    return {key: observed.get(key) == value for key, value in expected.items() if key != "kind"}


def observable_expression(node, samples):
    op, *operands = node
    if op == "var":
        return samples[operands[0]]
    if op == "grad":
        return samples["gradient_" + operands[0][1]]
    if op == "neg":
        return -observable_expression(operands[0], samples)
    if op == "mul":
        return observable_expression(operands[0], samples) * observable_expression(operands[1], samples)
    raise ValueError(op)


def symbols(node):
    if node[0] == "var":
        return {node[1]}
    return set().union(*(symbols(child) for child in node[1:]))


def evaluate(arm, data, oracle):
    name, identity = arm["arm"], arm["id"]
    fact = data["facts"][identity]
    if name not in MUTATION_KEYS:
        wire, decoded, text = round_trip(fact, name)
        recovered = matches(fact, decoded)
        readable = {key: text_clause(key, fact[key]) in text for key in recovered}
        evidence_count = sum(ptr in decoded.get("evidence", []) for ptr in fact.get("evidence", []))
        fields = sorted(key for key, value in recovered.items() if value)
        loss = {key: {"expected": fact[key], "decoded": decoded.get(key),
                      "recoverable_from_embedded_text": readable[key], "external_source_required": not readable[key]}
                for key in recovered if not recovered[key]}
        summary = {"text": [sum(readable.values()), len(readable)],
                   "structured": [len(fields), len(recovered)], "exact_fields": fields,
                   "source_pointer_recovery": [evidence_count, len(fact.get("evidence", []))],
                   "external_sidecar": any(not value for value in readable.values())}
        return summary, {"frozen_fields": fact, "wire": wire, "decoded_native_fields": decoded,
                         "structured_matches": recovered, "text_matches": readable}, loss
    mutation = data["mutations"][MUTATION_KEYS[name]]
    if mutation["id"] != identity:
        raise ValueError("Mutation does not belong to this input")
    semantic_reference = oracle[identity.replace("-", "_")]
    changed = deepcopy(fact)
    changed.update(mutation["set"])
    wire, decoded, _ = round_trip(changed, "qualified")
    mismatch = {key: {"expected": fact[key], "decoded": decoded.get(key)} for key, ok in matches(fact, decoded).items() if not ok}
    summary = {"detected": sorted(mismatch)}
    if "samples" in mutation:
        samples = mutation["samples"]
        q = observable_expression(fact["equation"][2], samples)
        observed_q = observable_expression(decoded["equation"][2], samples)
        summary.update(expected_q=q, observed_q=observed_q, direction_reversed=q * observed_q < 0,
                       cited_text_mismatch="−" in decoded["evidence"][0]["quote"] and
                       decoded["equation"][2][0] != fact["equation"][2][0],
                       source_pointer_preserved=decoded["evidence"] == fact["evidence"])
    elif "equation" in mismatch:
        spans = semantic_reference["joint_evidence"]
        summary.update(joint_evidence=[sum(any(pointer["span"] == span for pointer in decoded["evidence"]) for span in spans),
                                       len(spans)],
                       input_variables_preserved=symbols(decoded["equation"][2]) == symbols(fact["equation"][2]))
    else:
        lost_scope = "conditions" in mismatch and "exceptions" in mismatch
        summary.update(universal_rejected=lost_scope and semantic_reference["universal"] == "REJECT",
                       two_clauses_still_cited=any("一般不需預熱" in ptr["quote"] and "低溫時需預熱" in ptr["quote"]
                                                 for ptr in decoded["evidence"]))
    return summary, {"comparison": mismatch, "wire": wire, "decoded_native_fields": decoded,
                     "frozen_semantic_oracle": semantic_reference}, mismatch
