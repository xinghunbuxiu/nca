# COGNITION-FOUNDATION-02 — Exact-copy source spoofing result 01

Date: 2026-12-04

## Execution evidence

Dedicated workflow run **47293475381** completed successfully:

- Raw candidate discovery tests passed.
- Evaluator isolation tests passed.
- Source diversity stress tests passed, including the exact-copy attack.
- Source diversity sweep completed.

## Exact-copy attack

The attack creates eight observations with:

- eight distinct observation IDs;
- eight distinct claimed source IDs;
- one identical text payload (`qzx-qzx`);
- one distinct content SHA-256 hash.

Observed assertions:

| Configuration | Candidate count |
|---|---:|
| Distinct sources ≥ 5, distinct content hashes ≥ 1 | Greater than 0 |
| Distinct sources ≥ 5, distinct content hashes ≥ 2 | 0 |

The first configuration is fooled by cloned payloads carrying different source IDs. The second rejects them because they do not contain at least two distinct raw content hashes.

## Interpretation

This validates a narrow exact-copy guard: changing IDs and source labels does not make byte-identical content become distinct content.

It does **not** detect paraphrases, near-duplicates, common templates, shared authorship, coordinated generation, or forged source metadata. Content hashes are not a source-authentication mechanism and cannot prove independent evidence.

## Decision

Keep content-hash diversity as a separate optional constraint. Do not treat it as sufficient source independence. The next adversarial tests should cover near-duplicate/template copying and source-family relationships.
