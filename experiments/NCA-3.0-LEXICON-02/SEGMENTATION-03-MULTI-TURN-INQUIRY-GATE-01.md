# SEGMENTATION-03 Multi-Turn Inquiry — Local Resolution Gate 01

Date: 2026-12-05  
Status: PASS — CI verified

## Research question

After each occurrence-scoped answer, can the baseline recompute the local state, ask about a remaining unresolved alternative, and stop when the local region has no unresolved candidate occurrences?

## Verified CI

Workflow [47503170989](https://github.com/xinghunbuxiu/nca/actions/runs/47503170989), job `145621527255`, PR head commit `8de65929b512aaf8a0edcbf696cab16015916d6b`: SUCCESS; 112/112 tests passed; all experiment steps succeeded.

## Controlled result

Fixture: one observation with three overlapping candidate occurrences:
- `candidate-shf` — span [2,5)
- `candidate-sh` — span [2,4)
- `candidate-fl` — span [4,6)

The deterministic selector asks in this order:
1. `candidate-shf`
2. `candidate-sh`
3. `candidate-fl`

A teacher-side synthetic fixture provides `UNIT_HERE` for the first and `NOT_UNIT_HERE` for the latter two. The selector is passed only the candidate store and never receives the teacher answer mapping.

Decision after each answer:
1. `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES`
2. `SUPPORTED_WITH_UNRESOLVED_ALTERNATIVES`
3. `SUPPORTED_LOCAL`

Non-decisive occurrence burden:
- No inquiry: 3 → 3.
- Three inquiry/answer turns: 3 → 0.
- Three of three candidate occurrences became decisive in this controlled fixture.
- After all candidates were decisive, the policy returned `ABSTAIN` with `ALL_CANDIDATE_OCCURRENCES_HAVE_DECISIVE_EVIDENCE`.

## Interpretation and limits

This demonstrates that the inquiry ledger, local feedback, decision engine, and deterministic selector can form a repeated evidence-update loop without globally promoting a surface form. It does **not** demonstrate autonomous semantic learning: the answers were supplied by a synthetic teacher oracle whose mapping is present in the same runner process, not an OS-isolated trusted teacher service. The selector function itself receives no answer mapping, but this is not a security boundary.

The three-candidate fixture is deliberately tiny and controlled. It does not measure whether questions are linguistically meaningful, whether the teacher answers are correct in natural data, whether the policy is efficient at scale, or whether the resulting local decision transfers to unseen contexts.

No validation labels or final-heldout records were accessed. Final-heldout remains SEALED_NOT_EVALUATED.
