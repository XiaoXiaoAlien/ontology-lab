# Reference-derived export controls: AutoSchemaKG, MIT.
# Copyright (c) 2025 HKUST-KnowComp; see LICENSES/AutoSchemaKG-MIT.txt.
# Sources: atlas_rag/kg_construction/utils/{json_processing/json_to_csv.py,
# json_processing/json_to_graphml.py,csv_processing/csv_to_graphml.py}.
# Modified for in-memory fixtures, explicit event identity and evidence diagnostics.
import csv
import hashlib
import io
import json
import re
from collections import Counter
from xml.etree import ElementTree as ET


GRAPHML = "http://graphml.graphdrawing.org/xmlns"
ET.register_namespace("", GRAPHML)


def hash_name(text, suffix):
    return hashlib.sha256((text + suffix).encode("utf-8")).hexdigest()


def cleaned(text):
    return re.sub(r"\s+", " ", text.replace(";", ",").replace("\x00", "")).strip()


def csv_write(rows):
    handle = io.StringIO(newline="")
    writer = csv.DictWriter(handle, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return handle.getvalue()


def get_csv_rows(document):
    return list(csv.DictReader(io.StringIO(document)))


def triples(record):
    for track, kind in (("entity_relation_dict", "entity"), ("event_relation_dict", "event")):
        for triple in record[track]:
            yield (triple["Head"], triple["Relation"], triple["Tail"]), kind
        if kind == "event":
            for participation in record["event_entity_dict"]:
                for entity in participation["Entity"]:
                    yield (participation["Event"], "is participated by", entity), "participation"


def to_csv(records, projected, candidate):
    nodes, passages, mentions = {}, {}, {}
    facts = []
    for record in records:
        annotations = record["frozen_annotations"]
        metadata = record["metadata"]
        source = record["id"]
        text = record["original_text"]
        passage = hash_name(f"{source}@{metadata['version']}", "_passage") if projected else hash_name(text, "_text")
        passages.setdefault(passage, {"text_id:ID": passage, "original_text": text, ":LABEL": "Text"})
        if projected:
            passages[passage].update(source=source, version=metadata["version"], date=metadata["date"],
                                      family=metadata["source_family"])
        role_by_entity = {value: key for key, value in annotations["roles"].items()}
        for (head, relation, tail), track in triples(record):
            node_keys = []
            for index, label in enumerate((head, tail)):
                label = cleaned(label)
                is_event = track == "event" or (track == "participation" and not index)
                identity = annotations["event_ids"][label] if projected and is_event else label
                if identity not in nodes:
                    nodes[identity] = {"name:ID": identity, "type": "event" if is_event else "entity",
                                       "concepts": "[]", "synsets": "[]", ":LABEL": "Node"}
                    if projected:
                        nodes[identity].update(date=metadata["date"] if is_event else "", aliases="[]")
                if projected:
                    aliases = set(json.loads(nodes[identity]["aliases"])) | {label}
                    nodes[identity]["aliases"] = json.dumps(sorted(aliases), ensure_ascii=False)
                association = (identity, passage) if projected else identity
                mentions.setdefault(association, {":START_ID": identity, ":END_ID": passage, ":TYPE": "Source"})
                node_keys.append(identity)
            fact = {":START_ID": node_keys[0], ":END_ID": node_keys[1], "relation": cleaned(relation),
                    "concepts": "[]", "synsets": "[]", ":TYPE": "Relation"}
            if projected:
                support = [annotations["evidence"][relation]] if track == "event" else [annotations["evidence"]["transfer"]]
                if track == "participation":
                    support.append(metadata["date_span"])
                status = "SUPPORTED"
                if candidate and (source, relation) == (candidate["record"], candidate["predicate"]):
                    status = candidate["support"]
                fact.update(track=track, role=role_by_entity[tail] if track == "participation" else "",
                            evidence=json.dumps(support, ensure_ascii=False), status=status)
            facts.append(fact)
    return {"nodes": csv_write(list(nodes.values())), "facts": csv_write(facts),
            "passages": csv_write(list(passages.values())), "mentions": csv_write(list(mentions.values()))}


def add_fields(parent, domain, values):
    for key, value in sorted(values.items()):
        ET.SubElement(parent, f"{{{GRAPHML}}}data", {"key": f"{domain}:{key}"}).text = json.dumps(
            value, ensure_ascii=False)


def serialize_graph(nodes, edges):
    root = ET.Element(f"{{{GRAPHML}}}graphml")
    for domain, items in (("node", nodes), ("edge", edges)):
        for key in sorted({key for attrs in items.values() for key in attrs}):
            ET.SubElement(root, f"{{{GRAPHML}}}key", {"id": f"{domain}:{key}", "for": domain,
                                                      "attr.name": key, "attr.type": "string"})
    graph = ET.SubElement(root, f"{{{GRAPHML}}}graph", edgedefault="directed")
    for key, attrs in sorted(nodes.items()):
        add_fields(ET.SubElement(graph, f"{{{GRAPHML}}}node", id=key), "node", attrs)
    for index, ((head, tail, _), attrs) in enumerate(sorted(edges.items())):
        add_fields(ET.SubElement(graph, f"{{{GRAPHML}}}edge", id=f"e{index}", source=head, target=tail), "edge", attrs)
    return ET.tostring(root, encoding="unicode")


def project_node_key(identity):
    return hash_name(identity, "_explicit_node")


def csv_to_graphml(tables, concept_csv, projected):
    nodes, edges, candidates = {}, {}, []
    if not projected:
        def node_key(name):
            return hash_name(name, "_entity")
    else:
        node_key = project_node_key
    for row in get_csv_rows(tables["nodes"]):
        identity = row["name:ID"]
        attrs = {"label": identity, "type": row["type"]}
        if projected:
            attrs.update(identity=identity, date=row["date"], aliases=json.loads(row["aliases"]))
        nodes[node_key(identity)] = attrs
    for row in get_csv_rows(tables["passages"]):
        key = row["text_id:ID"]
        attrs = {"label": row["original_text"], "type": "passage", "file_id": key}
        if projected:
            attrs.update(source=row["source"], version=int(row["version"]), date=row["date"], family=row["family"])
        nodes[key] = attrs
    lost_edges = []
    for row in get_csv_rows(tables["facts"]):
        head, tail = node_key(row[":START_ID"]), node_key(row[":END_ID"])
        attrs = {"relation": row["relation"], "type": row[":TYPE"]}
        if projected:
            attrs.update(role=row["role"], track=row["track"], evidence=json.loads(row["evidence"]))
            if row["status"] != "SUPPORTED":
                candidates.append({"source": head, "target": tail, "status": row["status"], **attrs})
                continue
        edge_key = (head, tail, attrs["relation"] + "|" + attrs.get("role", "") if projected else "")
        if edge_key not in edges:
            edges[edge_key] = attrs
        elif projected:
            pointers = {tuple((entry[key] for key in ("source", "version", "span"))): entry
                        for entry in edges[edge_key]["evidence"] + attrs["evidence"]}
            edges[edge_key]["evidence"] = [value for _, value in sorted(pointers.items())]
        elif edges[edge_key]["relation"] != attrs["relation"]:
            lost_edges.append({"source": head, "target": tail,
                               "kept_predicate": edges[edge_key]["relation"], "discarded_predicate": attrs["relation"]})
    for row in get_csv_rows(tables["mentions"]):
        head, tail = node_key(row[":START_ID"]), row[":END_ID"]
        edges[(head, tail, "mention in" if projected else "")] = {"relation": "mention in", "type": "Source"}
        if not projected:
            nodes[head]["file_id"] = tail
    for row in get_csv_rows(concept_csv):
        head, tail = node_key(row[":START_ID"]), row[":END_ID"]
        nodes[tail] = {"label": tail, "type": "concept"}
        edges[(head, tail, row["relation"] if projected else "")] = {"relation": row["relation"], "type": row[":TYPE"]}
    return serialize_graph(nodes, edges), candidates, lost_edges


def read_graphml(document):
    graph = ET.fromstring(document).find(f"{{{GRAPHML}}}graph")
    if graph.attrib["edgedefault"] != "directed":
        raise ValueError("Directed preservation requires a directed graph")
    def values(parent):
        return {data.attrib["key"].split(":", 1)[1]: json.loads(data.text) for data in parent}
    nodes = {node.attrib["id"]: values(node) for node in graph.findall(f"{{{GRAPHML}}}node")}
    edges = [{"source": edge.attrib["source"], "target": edge.attrib["target"],
              **values(edge)} for edge in graph.findall(f"{{{GRAPHML}}}edge")]
    return nodes, edges


def pointer_key(entry):
    return tuple(entry[name] for name in ("source", "version", "span"))


def is_event_edge(row, nodes):
    return row["type"] == "Relation" and all(nodes[row[k]]["type"] == "event" for k in ("source", "target"))


def transfer_labels(records, projected):
    return {rec["id"]: (project_node_key(rec["frozen_annotations"]["event_ids"][rec["event_entity_dict"][0]["Event"]])
                        if projected else hash_name(cleaned(rec["event_entity_dict"][0]["Event"]), "_entity"))
            for rec in records}


def measure(records, tables, nodes, edges, projected, oracle):
    event_edges = [row for row in edges if is_event_edge(row, nodes)]
    parties = [row for row in edges if row["relation"] == "is participated by"]
    evidence = {pointer_key(pointer) for edge in edges for pointer in edge.get("evidence", [])}
    csv_evidence = {pointer_key(pointer) for row in get_csv_rows(tables["facts"])
                    for pointer in json.loads(row.get("evidence", "[]"))}
    expected_evidence = {pointer_key(ptr) for row in records
                         for ptr in [row["metadata"]["date_span"], *row["frozen_annotations"]["evidence"].values()]}
    expected_roles = {(row["metadata"]["date"], role, entity) for row in records
                      for role, entity in row["frozen_annotations"]["roles"].items()}
    observed_roles = {(nodes[row["source"]].get("date"), row.get("role"), nodes[row["target"]]["label"])
                      for row in parties if row.get("role")}
    labels = transfer_labels(records, projected)
    same, different = (oracle[key] for key in ("same_occurrence", "different_occurrence"))
    fm = sum(labels[a] == labels[b] for a, b in different)
    mm = sum(labels[a] != labels[b] for a, b in same)
    expected_dated_keys = {(record["frozen_annotations"]["event_ids"][triple["Head"]], triple["Head"],
                           triple["Relation"], triple["Tail"], record["frozen_annotations"]["event_ids"][triple["Tail"]])
                           for record in records for triple in record["event_relation_dict"]}
    retained = Counter((row["source"], row["relation"], row["target"]) for row in event_edges)
    expected_keys = Counter()
    for head_id, head, relation, tail, tail_id in expected_dated_keys:
        start = project_node_key(head_id) if projected else hash_name(head, "_entity")
        end = project_node_key(tail_id) if projected else hash_name(tail, "_entity")
        expected_keys[(start, relation, end)] += 1
    csv_nodes = get_csv_rows(tables["nodes"])
    csv_types = {row["name:ID"]: row["type"] for row in csv_nodes}
    fact_rows = get_csv_rows(tables["facts"])
    families = {node["source"]: node["family"] for node in nodes.values() if "family" in node}
    summary = {"records": len(records),
               "csv_event_edge_rows": sum(csv_types[row[":START_ID"]] == csv_types[row[":END_ID"]] == "event" for row in fact_rows),
               "csv_participation_rows": sum(row["relation"] == "is participated by" for row in fact_rows),
               "csv_event_nodes": sum(row["type"] == "event" for row in csv_nodes),
               "csv_passages": len(get_csv_rows(tables["passages"])),
               "csv_fact_evidence": len(csv_evidence),
               "graph_event_nodes": sum(row["type"] == "event" for row in nodes.values()),
               "graph_event_edges": len(event_edges), "graph_participant_edges": len(parties),
               "structured_roles": [len(expected_roles & observed_roles), len(expected_roles)],
               "event_identity_pairs": [len(same) + len(different) - fm - mm, len(same) + len(different)],
               "false_merge": [fm, len(different)], "missed_merge": [mm, len(same)],
               "typed_direction": [sum((retained & expected_keys).values()), sum(expected_keys.values())],
               "predicate_kinds": sorted({row["relation"] for row in event_edges}),
               "evidence": [len(evidence & expected_evidence), len(expected_evidence)],
               "unique_evidence": len(evidence), "independent_sources": len({families[key[0]] for key in evidence}),
               "occurrence_date_nodes": sum(bool(row.get("date")) and row["type"] == "event" for row in nodes.values()),
               "concept_links": sum(row["type"] == "Concept" for row in edges)}
    if not projected:
        # A and B have indistinguishable text hashes; only the C passage is distinguishable here.
        actor = records[0]["frozen_annotations"]["roles"]["actor"]
        attached = nodes[hash_name(actor, "_entity")]["file_id"]
        summary["first_mention_source"] = "C" if attached == hash_name(
            next(row["original_text"] for row in records if row["id"] == "C"), "_text") else "A_or_B"
    differences = {"gold_typed_direction": [list(key) + [value] for key, value in sorted(expected_keys.items())],
                   "lost_typed_direction": [list(key) + [value] for key, value in sorted((expected_keys-retained).items())],
                   "missing_roles": sorted(expected_roles - observed_roles),
                   "missing_evidence": sorted(expected_evidence - evidence),
                   "event_identity_by_mention": labels, "source_fields_in_graph": sorted(evidence)}
    return summary, differences


def evaluate(arm, base, concepts, oracle, variants):
    projected = arm["method"] == "PROJECT_VARIANT"
    _, variant = arm["arm"].split("_", 1)
    if variant in ("reversed", "predicate_order"):
        records = [{**rec, "event_relation_dict": list(reversed(rec["event_relation_dict"]))}
                   for rec in (reversed(base) if variant == "reversed" else base)]
    elif variant == "record_order":
        records = list(reversed(base))
    elif variant == "duplicate":
        records = base + base[:1]
    else:
        records = base
    candidate = variants["unconfirmed_cause"] if variant == "unsupported_cause" else None
    # This injected upstream verdict is operational input, never inferred by the export.
    tables = to_csv(records, projected, candidate)
    graphml, pending, overwritten = csv_to_graphml(tables, concepts, projected)
    nodes, edges = read_graphml(graphml)
    if candidate:
        candidates = [row for row in pending if row["relation"] == candidate["predicate"]]
        causal = [row for row in edges if row["relation"] == candidate["predicate"]]
        temporal = [row for row in edges if row["relation"] == "先於"]
        causal_pointers = {pointer_key(ptr) for edge in causal for ptr in edge["evidence"]}
        candidate_pointers = {pointer_key(ptr) for edge in candidates for ptr in edge["evidence"]}
        summary = {"unconfirmed": len(candidates), "accepted_causal_pointers": len(causal_pointers),
                   "unconfirmed_in_accepted": bool(candidate_pointers & causal_pointers),
                   "temporal_pointers": len({pointer_key(ptr) for edge in temporal for ptr in edge["evidence"]}),
                   "accepted_causal_edges": len(causal)}
        differences = {"candidate_evidence": sorted(candidate_pointers), "accepted_causal_evidence": sorted(causal_pointers)}
    else:
        summary, differences = measure(records, tables, nodes, edges, projected, oracle)
        baseline, _, _ = csv_to_graphml(to_csv(base, projected, None), concepts, projected)
        summary["changed_from_forward"] = read_graphml(baseline) != (nodes, edges)
    files = {"input.jsonl": "\n".join(json.dumps(row, ensure_ascii=False) for row in records) + "\n",
             "concepts.csv": concepts, "export.graphml": graphml,
             **{name + ".csv": content for name, content in tables.items()}}
    raw = {"readback_nodes": nodes, "readback_edges": edges, "pending_candidates": pending,
           "competing_predicate_rows_discarded": overwritten, "field_differences": differences}
    loss = {key: value for key, value in differences.items() if key.startswith(("lost_", "missing_")) and value}
    return summary, raw, loss, files
