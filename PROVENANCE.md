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

## Local verification

Windows Python 3.9.0: both runners exited successfully; 24 PASS and 40 EXPECTED_LIMITATION across 64 arms. The owner confirmed publication rights. Development was AI-assisted, including Codex and ChatGPT. Full source-level attribution and upstream commit verification remain open.

## Static attribution review (2026-12-15)

OLLM and EDC supplied ZIP hashes and embedded commit identifiers match the manifest. The AutoSchemaKG review ZIP has SHA-256 `59d8a11f09c1f26dc77521f7c019786e42e45a7833ac809ddc6b0ba1901cdc4a` and no ZIP commit comment; its identity with the original snapshot is unverified. All three bundled license texts match the supplied review sources byte-for-byte. Four reference-derived modules were compared with relevant upstream functions and annotated. Upstream repository commit verification, exhaustive source/fixture provenance and original AutoSchemaKG archive verification remain open. No upstream runtime reproduction is claimed.

## Release archive verification (2026-12-15)

All three original supplied ZIP SHA-256 hashes and embedded commit identifiers match the recorded manifests. Bundled license text matches the original archives after newline normalization. The earlier byte-for-byte license claim applies only to the previously reviewed local copies, not the Git archive. Five EXP002 fixtures were restored to their original CRLF bytes after Git normalization caused a manifest mismatch; fixture paths are now exempt from text normalization. Original manifest hashes are unchanged. Remote commit verification and exhaustive provenance review remain open.
