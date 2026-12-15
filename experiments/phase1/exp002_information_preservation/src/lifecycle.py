# Reference-derived canonicalization control: EDC, MIT.
# Copyright (c) 2024 CLeAR; see LICENSES/EDC-MIT.txt.
# Source: edc/schema_canonicalization.py, canonicalize and llm_verify.
# Modified to use frozen responses; lifecycle and revalidation are project controls.
import json


def canonical_candidate(claim, schema, ranked, reply, name_shortcut):
    triple = claim["triple"]
    if name_shortcut and triple[1] in schema:
        return {"triple": triple, "mapping": triple[1], "candidates": {},
                "verifier_calls": 0, "shortcut": True}
    mapped = ranked[ord(reply) - ord("A")] if reply is not None else None
    return {"triple": [triple[0], mapped or triple[1], triple[2]], "mapping": mapped,
            "candidates": {key: rank for rank, key in enumerate(ranked, 1)},
            "verifier_calls": 1, "shortcut": False}


def compare_senses(data, oracle, shortcut):
    rows = []
    for item in data["claims"]:
        result = canonical_candidate(item, data["schema"], data["ranked"],
                                     data["fixed_responses"][item["id"]], shortcut)
        if not shortcut:
            result["original"] = item
        rows.append(result)
    rows = json.loads(json.dumps(rows, ensure_ascii=False))
    expected = oracle["equivalent"]
    false_merge = missed_merge = preserved = recovered = 0
    for original, result in zip(data["claims"], rows):
        equivalent = expected[original["id"]]
        mapped = result["mapping"] == data["target"]
        false_merge += mapped and not equivalent
        missed_merge += equivalent and not mapped
        preserved += (original["triple"][0], original["triple"][2]) == (result["triple"][0], result["triple"][2])
        recovered += result.get("original") == original
    return {"false_merge": [false_merge, sum(not value for value in expected.values())],
            "missed_merge": [missed_merge, sum(expected.values())],
            "shortcut_calls": sum(row["shortcut"] for row in rows),
            "verifier_calls": sum(row["verifier_calls"] for row in rows),
            "empty_candidates": sum(not row["candidates"] for row in rows),
            "source_claims_read_back": recovered, "ordered_arguments": [preserved, len(rows)]}, rows


def downstream(changed, rows):
    impacted = set()
    while True:
        layer = {row["id"] for row in rows if set(row["dependencies"]) & (changed | impacted)}
        if layer <= impacted:
            return impacted
        impacted.update(layer)


def initial_state(claims, initial_ids, mapping, derived):
    return {"claims": {key: {"original": claims[key], "status": "active"} for key in initial_ids},
            "mappings": {mapping["id"]: {"original": mapping, "status": "active"}},
            "derived": {row["id"]: {"original": row, "status": "active"} for row in derived},
            "verdict_history": [{"id": key, "status": "active"} for key in initial_ids] +
            [{"id": mapping["id"], "status": "active"}] +
            [{"id": row["id"], "status": "active"} for row in derived]}


def apply_correction(state, claims, correction):
    retired, updated, revoked = (correction[key] for key in ("supersede", "replacement", "retract_mapping"))
    state["claims"][retired]["status"] = "superseded"
    state["claims"][updated] = {"original": claims[updated], "status": "active"}
    state["mappings"][revoked]["status"] = "revoked"
    state["verdict_history"].extend([{"id": retired, "status": "superseded"},
                                     {"id": updated, "status": "active"},
                                     {"id": revoked, "status": "revoked"}])
    impacted = downstream({retired, revoked}, [entry["original"] for entry in state["derived"].values()])
    for derived in sorted(impacted):
        state["derived"][derived]["status"] = "pending_revalidation"
        state["verdict_history"].append({"id": derived, "status": "pending_revalidation"})
    return sorted(impacted | {updated})


def active_view(state):
    return {entry["original"]["mode"]: entry["original"]["mpa"] for entry in state["claims"].values()
            if entry["status"] == "active"}


def projected(state):
    return {"claims": active_view(state),
            "mappings": sorted(key for key, shared in state["mappings"].items() if shared["status"] == "active"),
            "derived": sorted(key for key, row in state["derived"].items() if row["status"] == "active")}


def rebuild(claim_rows, correction, mapping, derived):
    # Clean reference rebuild: exclude obsolete premises before evaluating prerequisites.
    claims = {row["mode"]: row["mpa"] for row in claim_rows if row["id"] != correction["supersede"]}
    keys = {row["id"] for row in claim_rows} - {correction["supersede"]}
    mappings = {mapping["id"]} - {correction["retract_mapping"]}
    visible = set()
    while True:
        ready = {row["id"] for row in derived if set(row["dependencies"]) <= (keys | mappings | visible)}
        if ready <= visible:
            break
        visible |= ready
    return {"claims": claims, "mappings": sorted(mappings), "derived": sorted(visible)}


def evaluate(arm, data, oracle):
    if arm["id"] == "ED-S04":
        summary, rows = compare_senses(data["canonicalization"], oracle["ED_S04"],
                                       arm["arm"] == "edc_name_shortcut")
        loss = {"claims_without_context_sense_or_evidence": len(rows) - summary["source_claims_read_back"]}
        return summary, {"outputs_after_json_read_back": rows,
                         "fixed_inputs": data["canonicalization"], "offline_semantic_oracle": oracle["ED_S04"]}, loss
    flow = data["lifecycle"]
    claims = {row["id"]: row for row in flow["claims"]}
    mapping, derived, correction = (flow[key] for key in ("mapping", "derived", "correction"))
    states = [initial_state(claims, order[:-1], mapping, derived) for order in flow["orders"]]
    state = states[0]
    if arm["arm"] == "injected_merge":
        incompatible = claims[mapping["from"]]["mode"] != claims[mapping["to"]]["mode"]
        return {"false_scope_merges": [int(incompatible), 1], "active_map_count": len(projected(state)["mappings"]),
                "visible_derived": len(projected(state)["derived"]), "historical_claims": len(state["claims"])}, {
                    "injected_order_states": states}, {"scope_separation_violated": int(incompatible)}
    initial = json.loads(json.dumps(state, ensure_ascii=False))
    queue = [apply_correction(entry, claims, correction) for entry in states]
    states = json.loads(json.dumps(states, ensure_ascii=False))
    state = states[0]
    views = [projected(entry) for entry in states]
    expected_rebuild = rebuild(flow["claims"], correction, mapping, derived)
    checks = [state["claims"][correction["supersede"]]["status"] == "superseded",
              state["mappings"][correction["retract_mapping"]]["status"] == "revoked"]
    unaffected = set(initial["claims"]) - {correction["supersede"]}
    history = state["verdict_history"]
    history_expected = [*initial["verdict_history"], {"id": correction["retract_mapping"], "status": "revoked"},
                        {"id": correction["supersede"], "status": "superseded"},
                        {"id": correction["replacement"], "status": "active"}] + [
                            {"id": row["id"], "status": "pending_revalidation"} for row in derived]
    return {"active": views[0]["claims"], "retraction_correct": [sum(checks), len(checks)],
            "stale_derived": [len(views[0]["derived"]), len(derived)],
            "pending_derived": sorted(key for key, value in state["derived"].items()
                                      if value["status"] == "pending_revalidation"),
            "unaffected": [sum(initial["claims"][key] == state["claims"][key] for key in unaffected), len(unaffected)],
            "history_claims": [sum(state["claims"][key]["original"] == row for key, row in claims.items()), len(claims)],
            "history_mappings": [int(state["mappings"][mapping["id"]]["original"] == mapping), 1],
            "history_verdicts": [sum(item in history for item in history_expected), len(history_expected)],
            "revalidate": queue[0], "rebuild_equal": views[0] == expected_rebuild,
            "order_invariant": views[0] == views[1] and queue[0] == queue[1]}, {
                "correction_supplied": correction, "initial_state": initial, "queryable_history": states,
                "active_views": views, "independent_clean_rebuild": expected_rebuild,
                "revalidation_queue": queue, "offline_expectation": oracle["ED_L05"]}, {}
