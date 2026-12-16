# EXP002 · Information preservation

This experiment contains 43 synthetic control arms across nine distinct fixture IDs. It holds upstream extraction outputs fixed while testing which fields survive aggregation, normalization, retraction, export, and representation. The [historical results](../../../docs/results/EXP002.md) document the per-arm outcomes, including losses, mutation controls, and the unit D correction history. See the [manifest](manifest.json) for the frozen fixtures and [References](../../../REFERENCES.md#research-methods) for the underlying methods.

| Unit | Frozen input and comparison |
| --- | --- |
| A (11 arms) | Controlled path weights and duplicates expose counting, pruning, and citation-identity effects. The paper control uses linear interpolation for the global quantile. |
| B (4 arms) | A homonym and fixed verifier responses isolate predicate scope. A given retraction and source revision are compared with a clean rebuild. |
| C (9 arms) | Synthetic event records are exported and read back through JSONL, CSV, and GraphML. The project arms use the supplied event identities, roles, source versions and fact-level pointers. |
| D (19 arms) | Four representations carry the same readable text. The decoder checks exact native fields and pointers. Three additional arms deliberately change a sign, variable, or scoped exception. |

## Run the controls

Run from the repository root with Python 3.9 or later and the standard library.

```sh
python -B experiments/phase1/exp002_information_preservation/tests/run.py --unit all
```

Use `--unit A`, `--unit B`, `--unit C`, or `--unit D` to select a unit. The runner verifies fixture hashes and writes its results under `results/`. The default run ID is a UTC timestamp. Use `--run-id` to group unit files. A unit output cannot be overwritten within the same run. Unit C writes intermediate JSONL, CSV, and GraphML. Unit D records the serialized representations in its result JSON.

The public runner produces a fresh result record. See [provenance](../../../PROVENANCE.md#experimental-evidence-release-1) for the earlier public aggregate verification and the historical archive identifiers. Raw historical logs are retained privately.
