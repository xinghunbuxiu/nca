# NCA-2.0y — Held-out Composition and Provenance

## Research question

NCA-2.0x established a bounded symbolic loop. This stage does not expand language coverage or add inference rules. It tests whether the two existing rules compose over entity names absent from the initial child-science seed, and whether every proof preserves the source facts and provenance labels.

## Held-out fixture

Four facts are observed: fern is-a moss; moss is-a plant; plant is-a living thing; plant requires water. The expected results are a two-hop transitive derivation (fern IS_A living thing) and a two-hop inherited requirement (fern REQUIRES water). The unsupported proposition fern IS_A animal must remain UNKNOWN.

## Provenance checks

Every fact retains its original evidence sentence and declared source label. Derived proofs must expose all constituent facts, evidence text, and source labels. Identical propositions supplied by source-A and source-B must remain two records rather than being silently collapsed. Snapshot/restore must preserve these fields.

A source label is a declaration only. It does not prove real-world identity, factual truth, or source independence.

## Acceptance criteria

- Two-hop IS_A composition over held-out entity names.
- REQUIRES inheritance over the same two-hop class path.
- Full source/evidence visibility in derived proof records.
- Distinct declared sources remain separately auditable.
- Provenance survives snapshot/restore.
- Missing links remain UNKNOWN.

## Limitations

This is a deterministic synthetic fixture with a small set of unseen entity names, not a broad natural-language generalization benchmark. It reuses two existing symbolic rules and does not demonstrate rule induction from unrestricted text, vision, causal modeling, a neural model, or general intelligence.

## Learning-story seed

The researcher replaces the familiar tree example with a fern and splits its class relationship into two steps. The system has not memorized those names from the earlier seed, but can connect the evidence step by step. It keeps the source card attached to every step. When no evidence connects the fern to animals, it says it does not know.
