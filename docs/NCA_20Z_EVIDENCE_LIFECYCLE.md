# NCA-2.0z: Append-only evidence lifecycle and explicit correction

## Research question

NCA-2.0x/2.0y demonstrate a bounded cognitive loop with sourced facts, auditable proof paths, conflict/UNKNOWN behavior, and snapshot restoration. The next gap is evidence lifecycle: when an observation is withdrawn or corrected, can the system update its active evidence without erasing history?

## Prototype boundary

This stage adds an isolated prototype in `nca/evidence_lifecycle.py`. It does not modify `CognitiveCycle`, `FactMemory`, `InferenceEngine`, evidence fusion, or any learner. It reuses the existing explicit Chinese fact templates and symbolic inference rules.

## Required semantics

1. **Append-only history:** every accepted observation receives a stable sequence ID and is never physically deleted.
2. **Scoped retraction:** retracting one record must not retract another record supporting the same proposition.
3. **Explicit correction:** validate the replacement first; then mark the old record SUPERSEDED and add a linked ACTIVE replacement.
4. **Atomic failure:** an unsupported replacement leaves records and events unchanged.
5. **Active projection:** inference sees only ACTIVE records; historical records remain inspectable.
6. **Audit restoration:** snapshots preserve records, states, links, reasons, sources, and contiguous event order.
7. **No silent truth choice:** the operation records the replacement source and reason; it does not claim objective truth.

## Acceptance checks

- Correction preserves the original record and records its replacement.
- Superseded evidence is no longer used in active inference.
- Correction does not erase evidence from another source.
- Retraction affects only the selected evidence ID.
- Invalid corrections are atomic.
- Snapshot/restore preserves complete lifecycle history.
- Unsupported claims remain UNKNOWN.

## Non-goals and limitations

- No autonomous fact correction or truth discovery.
- No production integration into the cognitive cycle.
- No distributed consensus, authorization/identity governance, trusted timestamp, or tamper-proof storage.
- No broad natural-language understanding, causal model, vision, neural model, or general intelligence claim.
- A source label is provenance metadata, not proof of source independence.

## Child-facing growth-album seed

A learner first records “the tree belongs to animals.” After checking a source, they correct it to “the tree belongs to plants.” The old note is not silently erased: it is marked superseded, the new note links back to it, and only active evidence is used for answers. This illustrates a real, bounded software behavior; it does not claim the system independently discovered biological truth.
