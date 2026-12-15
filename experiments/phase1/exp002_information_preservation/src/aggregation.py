# Reference-derived portions: OLLM, Apache-2.0 (LICENSES/OLLM-Apache-2.0.txt).
# Sources: ollm/experiments/ollm/export_graph.py (path regex and votes),
# ollm/experiments/post_processing.py (pruning). Modified for configurable root,
# exact rational arithmetic, provenance and protected-edge contrasts.
import re
from collections import Counter, defaultdict
from fractions import Fraction


def lexical_path_rows(records, root):
    pattern = re.compile(re.escape(root) + r"( -> ((?!(\n|->)).)+)+")
    for index, record in enumerate(records):
        for line_number, raw in enumerate(record["hierarchy"].splitlines(), 1):
            if pattern.fullmatch(raw.strip()):
                nodes = raw.strip().split(" -> ")
                for edge in zip(nodes, nodes[1:]):
                    yield edge, {"record": index + 1, "document": record["id"],
                                 "path_line": line_number, "raw": raw}


def path_counts(records, root, mode):
    occurrences = defaultdict(list)
    for edge, provenance in lexical_path_rows(records, root):
        occurrences[edge].append(provenance)
    rows = []
    for edge, support in occurrences.items():
        record_votes = sorted({row["record"] for row in support})
        sources = sorted({row["document"] for row in support})
        rows.append({"edge": list(edge), "raw_occurrences": len(support),
                     "record_votes": len(record_votes),
                     "weight": len(sources if mode == "project" else record_votes),
                     "available_support_in_export": support if mode == "project" else []})
    return rows


def lower_linear_quantile(weights, alpha):
    ordered = sorted(weights)
    index = alpha * (len(ordered) - 1)
    low = int(index)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (index - low) * (ordered[high] - ordered[low])


def prune(edges, alpha, p, mode, root, protected):
    raw = {(head, tail): weight for head, tail, weight in edges}
    alpha, p = Fraction(str(alpha)), Fraction(str(p))
    outgoing = defaultdict(list)
    for head, tail in raw:
        outgoing[head].append((head, tail))
    if mode == "paper":
        quantile = lower_linear_quantile(raw.values(), alpha)
        absolute = {edge for edge, weight in raw.items() if weight < quantile}
    else:
        quantile = None
        lowest = sorted(raw, key=raw.get)
        # This fixture has no global tie. Sorting selects the same distinct bottom set as partition.
        absolute = set(lowest[:int(alpha * len(raw))])
    relative = set()
    boundary = []
    for group in outgoing.values():
        total = sum(raw[edge] for edge in group)
        cumulative = 0
        if mode == "paper":
            for edge in sorted(group, key=raw.get):
                cumulative += raw[edge]
                if Fraction(cumulative, total) <= 1 - p:
                    relative.add(edge)
        elif p < 1:
            for edge in sorted(group, key=raw.get, reverse=True):
                cumulative += raw[edge]
                if Fraction(cumulative, total) > p:
                    cut = raw[edge]
                    boundary.append({"crossing_edge": list(edge), "ratio": str(Fraction(cumulative, total)),
                                     "delete_at_or_below": cut})
                    relative.update(candidate for candidate in group if raw[candidate] <= cut)
                    break
    loops = {edge for edge in raw if edge[0] == edge[1]}
    inverses = {edge for edge, weight in raw.items() if raw.get(edge[::-1], 0) > weight}
    rejected = absolute | relative | loops | inverses
    removal = rejected - protected if mode == "project" else rejected
    kept = {edge: weight for edge, weight in raw.items() if edge not in removal}
    synthetic = {}
    if mode == "snapshot":
        incoming = {edge[1] for edge in kept}
        synthetic = {(root, node): 1 for edge in kept for node in edge
                     if node not in incoming and node != root}

    def rows(pairs):
        return [[head, tail, value] for (head, tail), value in sorted(pairs.items())]

    return {"before": rows(raw), "retained_input_edges": rows(kept),
            "removed": rows({edge: raw[edge] for edge in removal}),
            "after": rows({**kept, **synthetic}), "added_root_edges": rows(synthetic),
            "nodes_after": sorted({node for edge in kept for node in edge} |
                                  ({root} if mode == "snapshot" else set())),
            "global_quantile_assumption": str(quantile) if quantile is not None else None,
            "global_selected": sorted(absolute), "local_selected": sorted(relative),
            "inverse_selected": sorted(inverses), "loops_selected": sorted(loops),
            "crossings": boundary, "protection_overrides": sorted(rejected & protected)}


def evidence_identity(rows):
    keys = Counter((row["source"], row["version"], row["span"]) for row in rows)
    families = sorted({row["family"] for row in rows})
    return {"occurrences": len(rows), "unique_evidence": len(keys),
            "independent_sources": len(families), "source_families": families,
            "pointers": [{"identity": list(key), "multiplicity": count} for key, count in keys.items()],
            "original_records": rows}


def evaluate(arm, data):
    test_id, name = arm["id"], arm["arm"]
    if test_id == "OL-T03":
        records = data["paths"][:1] if name == "snapshot_one" else data["paths"]
        mode = name.split("_")[0]
        rows = path_counts(records, data["root"], mode)
        summary = {"weights": [row["weight"] for row in rows]}
        if mode == "paper":
            summary["per_record_votes"] = [row["record_votes"] for row in rows]
        else:
            summary.update(document_links=sum(bool(row["available_support_in_export"]) for row in rows),
                           records=len(records), paths=sum(len(rec["hierarchy"].splitlines()) for rec in records))
        if mode == "project":
            summary["edge_occurrences"] = [row["raw_occurrences"] for row in rows]
        explicit_graph = [{"edge": row["edge"], "weight": row["weight"]} for row in rows]
        lost = {"edge_to_document_identity": 2} if mode != "project" else {}
        return summary, {"records": records, "raw_graph": explicit_graph, "edge_support": rows}, lost
    if test_id == "OL-T04":
        variant, mode = name.split("_")
        fixture = data["pruning"][int(variant == "global")]
        rare = tuple(data["rare"]["edge"])
        frequent = tuple(data["frequent"]["edge"])
        details = prune(**fixture, mode=mode, root=data["root"], protected={rare})
        retained = details["retained_input_edges"]
        edges = {tuple(row[:2]) for row in retained}
        summary = {"retained": [row[1] for row in retained],
                   "deleted": [row[1] for row in details["removed"]],
                   "rare_recall": [int(rare in edges), 1],
                   "unsupported_retained": [int(frequent in edges), 1],
                   "synthetic_root_edges": len(details["added_root_edges"])}
        details["offline_support_oracle"] = [data["rare"], data["frequent"]]
        details["decision_scope"] = "frequency view; retention is not acceptance"
        return summary, details, {"removed_input_edges": details["removed"]} if details["removed"] else {}
    rows = data["evidence"]["occurrences"]
    single, duplicate = evidence_identity(rows[:1]), evidence_identity(rows)
    dimensions = ("occurrences", "unique_evidence", "independent_sources")
    summary = {"single": [single[key] for key in dimensions], "duplicate": [duplicate[key] for key in dimensions],
               "unique_invariant": single["pointers"][0]["identity"] == duplicate["pointers"][0]["identity"]
               and single["source_families"] == duplicate["source_families"]}
    return summary, {"single": single, "duplicate": duplicate, "triple": data["evidence"]["triple"]}, {}
