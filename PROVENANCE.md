# Provenance

## Method categories

- `PAPER_SPEC`: implementation of specified published equations under documented conventions.
- `SNAPSHOT_BEHAVIOR`: targeted port based on static source inspection, not verified execution of the authors' original runtime.
- `PROJECT_VARIANT`: project-specific contrast, diagnostic or metric control.

## Local reference snapshots

| Source | Recorded commit | SHA-256 |
|---|---|---|
| OLLM | `3904977dda7cbab894b090d6f8f54d1afdf972e9` | `275d5a766a50f6c510a98443205c47d8958b91b261d61bd5b7dc94fe390f0160` |
| EDC | `02aad17e2fc1e9845c84746b384e7fd3160edc1a` | `0f2a99f151b2579f5f1b08e93c4385e27a54ec3fe3060fb87f206bc3888d1339` |
| AutoSchemaKG | `d0a1666ae6621806faf814504c73678de4e809f2` | `0edf59467c41f66c144a6ce2cc979d06fd46a2217b6e8982d31382cfd30a4917` |

Identifiers are transcribed from experiment manifests, not independently verified against upstream repositories. EXP001 and EXP002 use synthetic fixtures and frozen offline annotations; semantic judgments are not automated in these controls. EXP003 reference claims remain provisional.

## Release gates

Confirm ownership and employment-related rights, compare reference-derived implementations with upstream code, verify licenses, review fixtures and documentation for sensitive or third-party content, and rerun the release candidate. Record AI-assisted development provenance where known. Do not publish company material or credentials.

## Candidate review
The owner confirmed personal research ownership and permission to publish; employment agreements were not independently reviewed. The owner selected MIT for original contributions. Upstream license texts are included; full source-level attribution and upstream commit verification remain pending.

## Earlier public release-candidate verification

The earlier public release-candidate review recorded successful Windows CPython 3.9.0 execution of both runners, with 24 PASS and 40 EXPECTED_LIMITATION across 64 arms. This is an aggregate record of that reproduction. Per-arm output files and exact execution-time code fingerprints for that run are absent from the public record. The owner confirmed publication rights. Development was AI-assisted, including Codex and ChatGPT. Full source-level attribution and upstream commit verification remain open.

## Static attribution review (2026-12-15)

OLLM and EDC supplied ZIP hashes and embedded commit identifiers match the manifest. The AutoSchemaKG review ZIP has SHA-256 `59d8a11f09c1f26dc77521f7c019786e42e45a7833ac809ddc6b0ba1901cdc4a` and no ZIP commit comment; its identity with the original snapshot is unverified. All three bundled license texts match the supplied review sources byte-for-byte. Four reference-derived modules were compared with relevant upstream functions and annotated. Upstream repository commit verification, exhaustive source/fixture provenance and original AutoSchemaKG archive verification remain open. No upstream runtime reproduction is claimed.

## Release archive verification (2026-12-15)

All three original supplied ZIP SHA-256 hashes and embedded commit identifiers match the recorded manifests. Bundled license text matches the original archives after newline normalization. The earlier byte-for-byte license claim applies only to the previously reviewed local copies, not the Git archive. Five EXP002 fixtures were restored to their original CRLF bytes after Git normalization caused a manifest mismatch; fixture paths are now exempt from text normalization. Original manifest hashes are unchanged. Remote commit verification and exhaustive provenance review remain open.

## Experimental evidence (Release 1)

The [EXP001 report](docs/results/EXP001.md) transcribes historical private-workspace run `task019`. The [EXP002 report](docs/results/EXP002.md) uses units A–C from `task020` and final unit D from `task020-d-verified`. It separately identifies the original and retry D failures. The reports preserve the historical JSON digests, UTC times, run IDs, manifest hashes, and code fingerprints. The source JSON files are retained privately.

The frozen manifests and all listed fixture files matched byte-for-byte between the private workspace and public snapshot `8455799ee891614c174baf4f108b03dd4bdff9b0`. Comparing the historical fingerprint sets for EXP001 and final EXP002 with the public files shows the four differences below. For these four modules, the public snapshot adds source attribution headers to the recorded historical versions. The code fingerprints for the earlier D attempts are kept separately in the EXP002 report.

| Experiment | File | Historical SHA-256 | Public snapshot SHA-256 |
| --- | --- | --- | --- |
| EXP001 | `src/graph.py` | `f8955f0f195115d832eca7ac6116921012679ba61a6016f35c229890eeafc33e` | `9f7918d5b8a92948d5028f42be7dffd51dcb1aa304b9c9a8d80d256ee29a73f6` |
| EXP002 | `src/aggregation.py` | `8636881a8377a52f04515ddd5a855ac71d74eee6427aa7159f86586698964171` | `360f80f1647ecaaf74b4712ad406374c3a753ab3fc59063fad7ed36a6fccbef7` |
| EXP002 | `src/export.py` | `bbc2a4abbfb135a20116399b38df0f4e83903a1172d37bd6cfb773f69e461d8d` | `64f0844dadb132c86f60f096f39fe0904178d8f13e076b793ea93dbcf70ab556` |
| EXP002 | `src/lifecycle.py` | `4a04f0473e2b849e18c88e1fc6654d955e50baec557859cc9c814d33d4c3e5c6` | `7eaf265c1964268c3c2e06a055325e8a056527d8b3c45516c0bd4ad33df48b31` |

The public hashes identify files in the pinned snapshot. The earlier public release-candidate result above records a separate aggregate reproduction. Release 1 checked archived results against frozen expectations and compared recorded fingerprints with files on disk. It did not execute either runner. Original report text and synthetic results are covered by the repository's project license. The [third-party notices](THIRD_PARTY_NOTICES.md) apply to the reference-derived implementations. The evidence reports contain summarized outputs and references, with no upstream source redistribution.
