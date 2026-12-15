# Reference-derived portions: OLLM, Apache-2.0 (LICENSES/OLLM-Apache-2.0.txt).
# Source: ollm/eval/graph_metrics.py, safe_f1 and literal/fuzzy/continuous metrics.
# Modified for fixed vectors, standard-library assignment and diagnostic zero guards.
"""EXP001's independent, fixed-vector OLLM matching reproduction."""

import math
from functools import lru_cache


def scores(pred_count, ref_count, pred_matches, ref_matches=None):
    if ref_matches is None:
        ref_matches = pred_matches
    precision = pred_matches / pred_count if pred_count else None
    recall = ref_matches / ref_count if ref_count else None
    if precision is None or recall is None:
        f1 = None
    else:
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    return {
        "denominator": {"pred": pred_count, "ref": ref_count},
        "numerator": {"pred": pred_matches, "ref": ref_matches},
        "prf": [precision, recall, f1],
        "status": "NOT_APPLICABLE" if f1 is None else "SCORED",
    }


def zero_guard(result):
    return {**result, "prf": [0, 0, 0], "status": "ZERO_GUARD"}


def read_graph(graph):
    if not graph["directed"] or graph["multigraph"]:
        raise ValueError("Expected a simple directed graph")
    labels = {node["id"]: node["title"] for node in graph["nodes"]}
    edges = [(edge["source"], edge["target"]) for edge in graph["links"]]
    if len(labels) != len(graph["nodes"]) or len(set(edges)) != len(edges):
        raise ValueError("Duplicate node ID or parallel edge")
    if any(endpoint not in labels for edge in edges for endpoint in edge):
        raise ValueError("Edge endpoint is missing from graph.nodes")
    return labels, edges


def literal(pred, ref, snapshot=False):
    pred_labels, pred_edges = pred
    ref_labels, ref_edges = ref
    predicted = {(pred_labels[u], pred_labels[v]) for u, v in pred_edges}
    reference = {(ref_labels[u], ref_labels[v]) for u, v in ref_edges}
    common = predicted & reference
    result = scores(len(predicted), len(reference), len(common))
    result.update(predicted=sorted(predicted), reference=sorted(reference), intersection=sorted(common))
    if snapshot:
        if not pred_labels or not ref_labels:
            return zero_guard(result)
        try:
            # The archived path tests node counts, then divides by label-edge counts.
            precision = len(common) / len(predicted)
            recall = len(common) / len(reference)
        except ZeroDivisionError as exc:
            return {**result, "prf": [None, None, None], "status": "ERROR",
                    "error": type(exc).__name__, "message": str(exc)}
        f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0
        result["prf"] = [precision, recall, f1]
    return result


def endpoint_matrices(pred, ref, vectors, override=None):
    pred_labels, pred_edges = pred
    ref_labels, ref_edges = ref

    def dot(left, right):
        return math.fsum(x * y for x, y in zip(vectors[left], vectors[right]))

    head = [[dot(pred_labels[u], ref_labels[a]) for a, b in ref_edges] for u, v in pred_edges]
    tail = [[dot(pred_labels[v], ref_labels[b]) for a, b in ref_edges] for u, v in pred_edges]
    override = override or {}
    # Force the exact boundary test at the matcher interface, rather than round a cosine.
    head = override.get("head", head)
    tail = override.get("tail", tail)
    for matrix in (head, tail):
        if len(matrix) != len(pred_edges) or any(len(row) != len(ref_edges) for row in matrix):
            raise ValueError("Endpoint matrix shape does not match directed edges")
    weights = [[min(x, y) for x, y in zip(h, t)] for h, t in zip(head, tail)]
    return {"shape": [len(pred_edges), len(ref_edges)], "head": head, "tail": tail, "weights": weights}


def fuzzy(matrices, threshold, inclusive=False):
    def above(value):
        return value >= threshold if inclusive else value > threshold

    pred_count, ref_count = matrices["shape"]
    pairs = [
        (pred_index, ref_index)
        for pred_index, (heads, tails) in enumerate(zip(matrices["head"], matrices["tail"]))
        for ref_index, (head, tail) in enumerate(zip(heads, tails))
        if above(head) and above(tail)
    ]
    result = scores(pred_count, ref_count, len({i for i, _ in pairs}), len({j for _, j in pairs}))
    result.update(matched_pairs=pairs, threshold=threshold, comparator=">=" if inclusive else ">")
    if inclusive and (not pred_count or not ref_count):
        return zero_guard(result)
    return result


def maximum_assignment(weights):
    """Solve the rectangular assignment by DP on a used-column mask."""
    if not weights or not weights[0]:
        return []
    transpose = len(weights) > len(weights[0])
    matrix = list(zip(*weights)) if transpose else weights

    @lru_cache(maxsize=None)
    def best(row, used_columns):
        if row == len(matrix):
            return 0, ()
        best_score, best_pairs = -math.inf, ()
        for col, weight in enumerate(matrix[row]):
            bit = 1 << col
            if used_columns & bit:
                continue
            tail_score, tail_pairs = best(row + 1, used_columns | bit)
            index = (col, row) if transpose else (row, col)
            pairs = tuple(sorted((index, *tail_pairs)))
            total = weight + tail_score
            if total > best_score or (total == best_score and pairs < best_pairs):
                best_score, best_pairs = total, pairs
        return best_score, best_pairs

    return list(best(0, 0)[1])


def continuous(matrices, pred_edges, ref_edges):
    weights = matrices["weights"]
    pairs = maximum_assignment(weights)
    assignments = [
        {"indices": [i, j], "score": weights[i][j]} for i, j in pairs
    ]
    total = math.fsum(match["score"] for match in assignments)
    node_pairs = {(p, r) for i, j in pairs for p, r in zip(pred_edges[i], ref_edges[j])}
    # Check consistency of the selected edge assignment at the node level.
    globally_consistent = (
        len(node_pairs) == len({p for p, _ in node_pairs}) == len({r for _, r in node_pairs})
    )
    return {
        **scores(*matrices["shape"], total),
        "score": total,
        "assignment": assignments,
        "pairs_of_node_ids": sorted(node_pairs),
        "consistent_one_to_one_node_mapping": globally_consistent,
    }


def evaluate(inputs, arm, tolerance):
    pred = read_graph(inputs["graphs"][arm["pred"]])
    ref = read_graph(inputs["graphs"][arm["ref"]])
    vectors = inputs["vector_banks"][arm["vectors"]]
    if len({len(v) for v in vectors.values()}) != 1:
        raise ValueError("Vector dimensions do not match")
    for vector in vectors.values():
        if not math.isclose(math.fsum(x*x for x in vector), 1, abs_tol=tolerance, rel_tol=0):
            raise ValueError("Vectors must have nonzero unit norm")
    matrices = endpoint_matrices(pred, ref, vectors, arm.get("endpoint_override"))
    edge_score = continuous(matrices, pred[1], ref[1])
    snapshot_edge_score = edge_score if all(matrices["shape"]) else zero_guard(edge_score)
    label_score = literal(pred, ref)
    threshold = inputs["threshold"]
    return {
        "edge_order": {"pred": pred[1], "ref": ref[1]},
        "matrices": matrices,
        "versions": {
            "PAPER_SPEC": {
                "literal": label_score, "fuzzy": fuzzy(matrices, threshold),
                "continuous": edge_score,
            },
            "SNAPSHOT_BEHAVIOR": {
                "literal": literal(pred, ref, snapshot=True),
                "fuzzy": fuzzy(matrices, threshold, inclusive=True),
                "continuous": snapshot_edge_score,
                "standalone_fuzzy": fuzzy(matrices, inputs["standalone_snapshot_threshold"], inclusive=True),
            },
            "PROJECT_VARIANT": {"literal": label_score},
        },
    }
