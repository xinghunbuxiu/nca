# SEG-11 Active Support Projection Audit 01

## Purpose
Independently recompute the active candidate-to-occurrence support projection from final lifecycle link rows and verify the published projection exactly.

## Checks
- Recompute expected active support using only links whose final lifecycle state is ACCEPTED.
- Compare the complete candidate-to-occurrence mapping, not only individual membership checks.
- Reject duplicate link identities, duplicate candidate-occurrence pairs, and references to unknown occurrences.
- Detect both omitted accepted links and injected non-accepted support.
- Preserve the lifecycle ledger and occurrence records; this audit is read-only.

## Evidence boundary
Project-authored controlled fixture only. This verifies projection consistency, not segmentation quality or linguistic validity.

CI replay: this design and its adversarial projection-mutation tests are included in the SEG-11 Sequence Dependence workflow.
