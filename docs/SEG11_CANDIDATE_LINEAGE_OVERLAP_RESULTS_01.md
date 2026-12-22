# SEGMENTATION-11 Candidate Lineage Overlap — Results 01

## Scope

Audit candidate-local evidence membership against globally unique root-event identity. The same historical occurrence lineage may be relevant to multiple competing candidate structures. Such membership must remain visible per candidate without being summed as independent evidence across candidates.

## Controlled fixture

- 6 occurrence records.
- 5 unique events.
- 2 globally unique root events.
- 1 root event shared across candidate branches.
- 3 cross-candidate event memberships.

## Expected accounting

| Candidate | Local root memberships | Unresolved events |
|---|---:|---:|
| candidate-A | 1 | 0 |
| candidate-B | 2 | 1 |

Candidate A and B both reference root-1. Their local root-membership counts sum to 3, but the global unique-root count is 2. This is not a contradiction: candidate-local support answers which roots are relevant to a candidate; global accounting answers how many distinct root events exist.

Derived events in either branch inherit root-1 and do not create new roots. The partially unresolved branch retains root-1 as known lineage while keeping its missing parent explicit. It does not manufacture another root.

## Invariants

- Shared root events count once globally.
- Candidate memberships are not summed into global evidence.
- Root identity is stable across candidate branches.
- Unresolved events remain visible and do not become independent roots.
- All occurrence records remain preserved.
- No candidate score, ranking, or winner is emitted.

## Claim boundary

This is a project-authored controlled fixture. It validates cross-candidate evidence-accounting mechanics only. It does not establish candidate quality, wordhood, semantic validity, or segmentation accuracy. No natural-language corpus was downloaded; P2 remains blocked.
