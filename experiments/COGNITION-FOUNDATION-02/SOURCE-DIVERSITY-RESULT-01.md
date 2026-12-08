# COGNITION-FOUNDATION-02 — Source diversity result 01

Date: 2026-12-04

## Execution evidence

Dedicated workflow run **47293081738** succeeded on commit `d1d92c0ae83e3560e05e7b184c60a4ab3993809d`.

- Raw candidate discovery tests passed.
- Observation-support evaluator tests passed.
- Source-diversity evaluator tests passed.
- Both controlled experiments completed.

## Source support sweep

Eight synthetic source partitions per split; 48 train observations and 24 held-out observations. Minimum distinct observation support remains 2.

| Minimum distinct sources | Train precision | Train recall | Train F1 | Held-out precision | Held-out recall | Held-out F1 | Negative-control candidates |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.3168 | 1.0000 | 0.4812 | 0.3542 | 1.0000 | 0.5232 | 37 |
| 2 | 0.3211 | 1.0000 | 0.4861 | 0.3542 | 1.0000 | 0.5232 | 31 |
| 3 | 0.3832 | 1.0000 | 0.5541 | 0.4974 | 1.0000 | 0.6644 | 0 |
| 4 | 0.4812 | 1.0000 | 0.6497 | 0.7007 | 1.0000 | 0.8240 | 0 |
| 5 | 0.7164 | 1.0000 | 0.8348 | 1.0000 | 1.0000 | 1.0000 | 0 |
| 6 | 0.8496 | 1.0000 | 0.9187 | 1.0000 | 0.8958 | 0.9451 | 0 |
| 7 | 0.9458 | 1.0000 | 0.9722 | 1.0000 | 0.6146 | 0.7613 | 0 |
| 8 | 1.0000 | 0.7656 | 0.8673 | 0.0000 | 0.0000 | 0.0000 | 0 |

## Interpretation

Source-level support suppresses more accidental patterns than the earlier observation-ID-only filter in this synthetic construction. Threshold 5 gives perfect held-out span recovery for this seed and source partition, while threshold 6 begins to lose held-out recall. Thresholds 7–8 demonstrate over-filtering: precision rises while recall collapses.

This is not a generalizable threshold recommendation. The source IDs are eight partitions emitted by the same synthetic generator; they are not independent real-world sources. The train and held-out sets also share the same motif bank and generation mechanism. The results demonstrate sensitivity to provenance support, not semantics or factual corroboration.

## Decision

- Keep observation and source support as separate evidence dimensions.
- Do not promote any candidate to VERIFIED from support counts alone.
- Do not treat synthetic source partitions as independent evidence authorities.
- Next tests must vary source-generation mechanisms, introduce copied/template sources, and hold out motif families or source generators—not merely new compositions.
