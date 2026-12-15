"""Independent DR02 score policies."""

from src.graph import scores


def relation_sets(triples, symmetric):
    directed = {tuple(triple) for triple in triples}
    counterparts = {(tail, relation, head) for head, relation, tail in directed if relation in symmetric}
    canonical = {
        (tail, relation, head) if relation in symmetric and tail < head else (head, relation, tail)
        for head, relation, tail in directed
    }
    return {
        "exact_directed": directed,
        "symmetric_expansion": directed | counterparts,
        "symmetric_group_deduplication": canonical,
    }


def evaluate(inputs, arm):
    symmetric = set(inputs["symmetric_predicates"])
    if symmetric & set(inputs["asymmetric_predicates"]):
        raise ValueError("A predicate cannot be both symmetric and asymmetric")
    pred = relation_sets(arm["pred"], symmetric)
    ref = relation_sets(inputs["gold"], symmetric)
    result = {}
    for mode in pred:
        hit = pred[mode] & ref[mode]
        result[mode] = {
            **scores(len(pred[mode]), len(ref[mode]), len(hit)),
            "predicted": sorted(pred[mode]),
            "reference": sorted(ref[mode]),
            "intersection": sorted(hit),
        }
    return result
