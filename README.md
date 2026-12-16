# ontology-lab

An experimental research project for automated, evidence-grounded ontology construction and evaluation.

## Research question

How can we construct knowledge automatically without losing, distorting, or inventing information?

## Research principles

- Evidence grounding: preserve traceable source evidence and distinguish source support from domain validity.
- Information preservation: retain conditions, exceptions, direction, mathematical structure and provenance across transformations.
- Automated construction: investigate LLM-in-the-loop extraction, review and validation. Human annotation is reserved for offline evaluation or optional review.
- Quality-first offline construction: prioritize knowledge quality and reproducible evaluation.

## Research roadmap

| Experiment | Scope | Status |
|---|---|---|
| EXP001 | Evaluator calibration: graph metrics, relations and evidence validation | 21 synthetic test arms included in this repository |
| EXP002 | Aggregation, normalization, lifecycle, export and representation | 43 synthetic test arms included in this repository |
| EXP003 | Natural-language versus structured local LLM extraction | Protocol included; reference data excluded; inference pending |

The [EXP001 evidence report](docs/results/EXP001.md) and the [EXP002 evidence report](docs/results/EXP002.md) document the historical synthetic controls arm by arm, including their limitations and run fingerprints. The complete builder is not yet implemented.

## References and provenance

See [REFERENCES.md](REFERENCES.md), [PROVENANCE.md](PROVENANCE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

Original project contributions are offered under MIT (see LICENSE). Third-party material remains subject to its applicable original terms; see LICENSES and THIRD_PARTY_NOTICES.md.

## Run the controls

Python 3.9+; standard library only. From the repository root:

```sh
python -B experiments/phase1/exp001_evaluator_calibration/tests/run.py --unit all
python -B experiments/phase1/exp002_information_preservation/tests/run.py --unit all
```

Expected limitations are intentional controls, not evidence of general model performance.

## Reproducibility

A previous public release-candidate verification on Windows (CPython 3.9.0) recorded exit code 0 for both runners. EXP001 recorded 3 PASS and 18 EXPECTED_LIMITATION. EXP002 recorded 21 PASS and 22 EXPECTED_LIMITATION. Those aggregate counts agree with the earlier private-workspace runs documented in the evidence reports. See [Experimental evidence provenance](PROVENANCE.md#experimental-evidence-release-1) for the separation between the execution records.

See [CITATION.cff](CITATION.cff) for citation metadata.
