# QUESTION-TO-HYPOTHESES-04 — CI-FAILURE-01

- Tested HEAD: b7b7f5b8931d7e2bbcc87e4200cf3f50f15712ed
- Push run: 47359688136 — failed in focused tests.
- PR run: 47359694982 — failed in focused tests.
- 4/5 tests passed; the added-modifier test failed because it expected every hypothesis to become UNKNOWN.
- Actual structural behavior: the left-side exact anchors no longer match and remain UNKNOWN, but the unchanged right-side anchor still matches; its predicted left context differs ("甲" versus "甲的"), so that scoped structural hypothesis is CHALLENGED.
- Classification: test expectation defect, not evaluator defect. The observed CHALLENGES result is appropriate for the exact right-anchor rule and is not a semantic judgment.
- Correction: assert the mixed set of CHALLENGES and UNKNOWN, with no SUPPORTS. Preserve the original failed expectation.


- Full NCA CI run: 47359694782 — failed on the same stale assertion at the same tested HEAD; 683 tests ran, with this single failure.
- This is the same root cause and same historical code revision, not a second independent defect. The corrected assertion was committed afterward and the dedicated corrected Push/PR runs passed.
