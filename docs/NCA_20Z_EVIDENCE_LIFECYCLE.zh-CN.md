# NCA-2.0z: Append-only evidence lifecycle and explicit correction

## Research question

NCA-2.0x/2.0y establish a bounded cognitive loop that can retain sourced facts, expose proof paths, preserve conflicts, and restore snapshots. The next gap is evidence lifecycle: when an observation is withdrawn or corrected, can the system change what it currently uses without erasing the historical record?

## Prototype boundary

This stage adds an isolated prototype in `nca/evidence_lifecycle.py`. It does not modify `CognitiveCycle`, `FactMemory`, `InferenceEngine`, fusion, or any learner. The prototype uses existing explicit Chinese fact templates and existing symbolic inference rules.

## Required semantics

1. **Append-only history:** an observation receives a stable sequence ID and is never physically deleted.
2. **Scoped retraction:** retracting one evidence record must not retract another record that happens to support the same proposition.
3. **Explicit correction:** correction validates the replacement first, then marks the old record SUPERSEDED and adds a new ACTIVE record linked to it.
4. **Atomic failure:** an unsupported replacement must leave records and events unchanged.
5. **Active projection:** inference sees only ACTIVE records; historical records remain inspectable.
6. **Audit restoration:** snapshots preserve records, states, links, reasons, sources, and contiguous event order.
7. **No silent truth choice:** the operation records who supplied the replacement and why; it does not claim that the replacement is objectively true.

## Acceptance checks

- Correction preserves the original record and records its replacement.
- The superseded proposition is no longer used as active evidence.
- A correction does not erase evidence from a different source.
- Retraction affects only the selected evidence ID.
- Invalid corrections are atomic.
- Snapshot/restore preserves the complete lifecycle history.
- Unsupported claims remain UNKNOWN.

## Explicit non-goals and limitations

- No automatic fact correction or autonomous truth discovery.
- No production integration into the cognitive cycle.
- No distributed consensus, authorization/identity governance, trusted timestamp, or tamper-proof storage.
- No broad natural-language understanding, causal model, vision, neural model, or general intelligence claim.
- A source label is provenance metadata, not proof of source independence.

## Child-facing growth-album seed

A learner first writes down “the tree belongs to animals.” Later, after checking the source, they correct it to “the tree belongs to plants.” The old note is not secretly erased: it is marked as superseded, the new note points back to it, and the system uses only the corrected active evidence when answering. This is a real, bounded software behavior to illustrate; it is not a claim that the system independently discovered biological truth.
