# EXP001 · Evaluator calibration

This experiment contains 21 synthetic control arms across nine fixture IDs. It calibrates directed graph metrics, a synthetic symmetry policy, and evidence location and acceptance. The [historical results](../../../docs/results/EXP001.md) record the frozen expectations, observed outcomes, scoring denominators, and run fingerprints. The [manifest](manifest.json) identifies the inputs and the [source register](../../../REFERENCES.md#research-methods) identifies the research methods.

| Unit | Frozen input and expected behavior |
| --- | --- |
| A (11 arms) | Fixed ordered edges and endpoint vectors cover identical graphs, empty graphs and isolated nodes, duplicate labels, shared heads, similar wrong parents, exact thresholds, negative similarity, and reversed edges. Edges are ordered parent to child. |
| B (2 arms) | The synthetic relation vocabulary treats `disjointWith` as symmetric and `precedes` as directed. The runner compares exact direction, symmetric expansion, and symmetric-group deduplication. |
| C (8 arms) | One candidate per arm tests source pointer availability and offset accuracy, frozen source and domain labels, closed-gold membership, and the offline decision. Spans use half-open Unicode character offsets `[start, end)`. |

## Run the controls

Run from the repository root with Python 3.9 or later and the standard library.

```sh
python -B experiments/phase1/exp001_evaluator_calibration/tests/run.py --unit all
```

Use `--unit A`, `--unit B`, or `--unit C` to select a unit. The runner checks the fixture hashes, records expected and observed outcomes, and writes each run under `results/`. The default run ID is a UTC timestamp. Use `--run-id` to group unit files. A unit output cannot be overwritten within the same run. Unmatched assertions cause a nonzero exit.

The evidence module checks document, page, location, and cited text. Offline human labels supply judgments of source support and domain validity. The public runner produces a fresh result record. See [provenance](../../../PROVENANCE.md#experimental-evidence-release-1) for the earlier public aggregate verification and the historical archive identifiers. Raw historical logs are retained privately.
