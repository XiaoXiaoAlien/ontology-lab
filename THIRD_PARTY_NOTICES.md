# Third-party notices

Original project contributions: MIT. Applicable upstream terms remain in force for reference-derived portions.

| Source | Reference-derived scope | License |
|---|---|---|
| OLLM | EXP001 graph metrics; EXP002 aggregation | [Apache 2.0](LICENSES/OLLM-Apache-2.0.txt) |
| EDC | EXP002 normalization/lifecycle controls | [MIT](LICENSES/EDC-MIT.txt) |
| AutoSchemaKG | EXP002 export controls | [MIT](LICENSES/AutoSchemaKG-MIT.txt) |

These are targeted behavior reproductions and project variants, not full upstream distributions. Modified/reimplemented behavior is identified in the experiment manifests. License texts are copied from supplied snapshots. Full source-level attribution review remains pending. No upstream source archives, textbooks, screenshots or gold claims are distributed. See REFERENCES.md and PROVENANCE.md.

## File-level scope (preliminary)

- OLLM: EXP001 `src/graph.py`; EXP002 `src/aggregation.py`.
- EDC: EXP002 `src/lifecycle.py`.
- AutoSchemaKG: EXP002 `src/export.py`.

These paths identify reference-derived behavior for further review, not a determination of copied expression. Preserve applicable upstream notices and identify modifications before public distribution.

## Static review findings (2026-12-15)

OLLM `graph.py`: fixed-vector reproduction of literal, fuzzy and continuous metrics from `ollm/eval/graph_metrics.py`. `aggregation.py`: adapted path regex and per-record voting from `ollm/experiments/ollm/export_graph.py`, plus pruning from `ollm/experiments/post_processing.py`. EDC `lifecycle.py`: fixed-response canonicalization control from `edc/schema_canonicalization.py`. AutoSchemaKG `export.py`: adapted export conventions from `atlas_rag/kg_construction/utils/json_processing/json_to_csv.py`, `json_processing/json_to_graphml.py` and `csv_processing/csv_to_graphml.py` under that utils directory. File headers identify modifications and applicable upstream licenses. The original AutoSchemaKG archive and remote commit identities remain unverified; this is a targeted review, not an exhaustive originality determination.

Original AutoSchemaKG archive hash and embedded commit identifier subsequently matched the manifest. All three license texts match the original archives after newline normalization. Remote commit identities remain unverified.
