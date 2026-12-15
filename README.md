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
| EXP001 | Evaluator calibration: graph metrics, relations and evidence validation | 21 synthetic test arms implemented in local research workspace |
| EXP002 | Aggregation, normalization, lifecycle, export and representation | 43 synthetic test arms implemented in local research workspace |
| EXP003 | Natural-language versus structured local LLM extraction | Protocol and provisional reference data; inference pending |

These experiments are targeted controls, not proof of general ontology construction performance. The complete builder is not yet implemented. This repository is being prepared for release; experiment code and datasets are not included in this initial documentation snapshot.

## References and provenance

See [REFERENCES.md](REFERENCES.md), [PROVENANCE.md](PROVENANCE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

Pending rights and third-party license review. No open-source license has been granted yet.
