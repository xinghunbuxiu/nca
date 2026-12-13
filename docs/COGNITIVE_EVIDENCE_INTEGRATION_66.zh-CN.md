# Prototype 66 — Evidence assessment integrated with cognitive episodes

## Research question

Does the individual treat a pointing gesture as provisional evidence, then compare it with later direct perception without rewriting the original interpretation? Can repeated retellings of the same gesture avoid being counted as independent observations?

## Implementation

- `CognitiveInteractionSession` now owns an `EvidenceAggregator` (or accepts one explicitly).
- A successfully interpreted pointing gesture creates a `GESTURE` evidence item for a claim scoped to that reference attempt and candidate concept. The interpretation event is marked `PROVISIONAL`, not factual.
- A later recorded self-perception can be attached through `record_direct_evidence`, with explicit polarity and dependence group. The caller must supply the observed relation; the prototype does not infer semantic truth from raw feature strings.
- Evidence assessments are appended as `EVIDENCE_ASSESSMENT` episode events. Each event links to its gesture/interpretation or original reference plus the later perception.
- Existing events are immutable. JSON export/restore preserves the evidence events and their provenance payloads.
- Repeated reports are deduplicated only when upstream assigns the same dependence group. Different source IDs do not imply independence.

## Tests

- Gesture interpretation remains provisional and initially insufficient.
- A later direct observation explicitly marked as refuting creates a conflict with the gesture evidence.
- Repeated relay records with different source IDs but the same dependence group count as one group.
- Original reference event remains byte-for-byte/equality unchanged after new evidence.
- Evidence provenance survives ledger JSON round-trip.

## Boundaries

- This is a deterministic structured-evidence integration, not perception of raw images, object-property understanding, deception detection, or general reasoning.
- The polarity supplied to `record_direct_evidence` is an experimental input from an upstream perceptual/interpretive process; this prototype does not derive it automatically.
- The aggregator's default requirement of two independent groups remains qualitative. A gesture and one later observation can therefore remain conflicted or insufficient; the model does not turn one observation into certainty.
- Persistence restores the ledger, but the in-memory session indexes and aggregator are not reconstructed from an existing ledger yet.

## Next step

Build a held-out adversarial interaction evaluation that varies gesture reliability, later direct observations, repeated retellings, and dependence-group assignments. Measure false resolution and evidence-state transitions separately before expanding the model or building the dashboard.
