# QUESTION-TO-HYPOTHESES-03 — CI-FAILURE-02

- Workflow run: 47355885610 (Push); corresponding PR run: 47355897691.
- Tested HEAD: 9e2694a09fa1ec99e2561c62b70a6a10eee40586.
- Focused suite: 7 tests; 3 passed, 4 failed.
- Root cause: evaluator used the candidate's opaque candidate_id as the literal text to locate in held-out articles, rather than candidate_value. Consequently no held-out occurrences were found, all predictions became UNKNOWN, the baseline was empty, and source-overlap validation was skipped because that check was also not wired into the actual function body.
- Classification: evaluator integration defect, not evidence that the generated hypotheses generalize.
- Correction: evaluate against StructuralHypothesisSet.candidate_value and reject any held-out source present in StructuralHypothesisSet.source_ids.
- Original failure remains preserved; subsequent validation belongs in RESULT-02 or a later numbered result.
