# NCA-2.0z-HISTORICAL-BOUNDARY-16 — historical answer boundary tampering

## Research question

Can snapshot restoration detect a historical interaction whose evidence boundary has been maliciously moved forward, so that later conflicting evidence is incorrectly treated as available to an earlier answer?

## Method

- Record the direct observation “树需要水。”.
- Ask “树需要水吗？” and preserve the resulting historical DIRECT interaction.
- Add contradictory direct evidence “树不需要水。”; a new query must report CONFLICT.
- Tamper with the earlier interaction's lifecycle-event boundary so it points beyond the contradictory observation.
- Attempt snapshot restoration and require rejection because recomputation at the forged boundary no longer matches the stored historical answer.

## Exact code/test revision

- Commit: `d686981db14367623880fc9e106054ab80992d79`
- Test: `test_restore_rejects_historical_answer_boundary_moved_past_conflict`
- Push CI #47137772727: success, 85/85 steps.
- PR CI #47137792878: success, 85/85 steps.
- Both workflows tested the exact same commit SHA.

## Result

The unmodified historical interaction is tied to the evidence state at its recorded boundary. Moving that boundary past later contradictory evidence causes restore-time historical answer recomputation to disagree with the stored DIRECT result; restore rejects the tampered snapshot. The later query correctly observes CONFLICT.

## Bounded conclusion

This deterministic test validates one adversarial boundary-tampering case in the isolated NCA-2.0z lifecycle cognitive-cycle candidate. It does not prove tamper-proof storage, authenticated authorship, trusted time, external anchoring, source truth, distributed consistency, or general cognition. The test does not change inference rules or the legacy `CognitiveCycle`.

## Reproduction

Run the focused test module `tests/test_lifecycle_cognitive_cycle.py` and the repository's full CI workflow at the exact commit above.

## Research record policy

This successful result is retained as a permanent experiment. Any later counterexample or limitation must be added as a linked amendment/new experiment; do not rewrite this record.


## Amendment 1 — test-discovery defect and validation correction

- The original test commit `d686981db14367623880fc9e106054ab80992d79` placed the test function after the module's `if __name__ == "__main__": unittest.main()` guard and outside the test class.
- Consequently, standard unittest discovery did not execute the purported new test. Push #47137772727 and PR #47137792878 passed the repository suite, but those runs do **not** validate this experiment's new assertion.
- Classification: test placement/discovery defect. No inference implementation defect is established by this finding.
- The original commit and CI records remain unchanged as historical evidence; the earlier “successful experiment” conclusion is superseded pending a corrected exact-head run.
- Test was moved into `LifecycleCognitiveCycleTests` before the module main guard. Corrective commits: `7b1317f7a7cc7f1c970664ae759ced8e257c5e6c` (incomplete edit) and `eee10032b188996bfc98140a82e40e17a0a61807` (method declaration restored).
- Correct test name: `test_restore_rejects_historical_boundary_shift_across_later_conflict`.
- Validation status: pending. Do not mark HISTORICAL-BOUNDARY-16 passed until Push and PR CI for the exact corrected HEAD both pass and the focused test is confirmed discovered.



## Amendment 2 — corrected exact-head validation

- Corrected test commit: `eee10032b188996bfc98140a82e40e17a0a61807`.
- The test method is now inside `LifecycleCognitiveCycleTests` and before the module main guard; the corrected method name is `test_restore_rejects_historical_boundary_shift_across_later_conflict`.
- Push CI #47248996278: success on the exact corrected SHA.
- PR CI #47249001618: success on the exact corrected SHA.
- Both workflows completed successfully. The test-discovery defect is corrected; the original failed-to-discover history and intermediate incomplete edit remain preserved above.
- Final bounded conclusion: the corrected deterministic test now executes under normal test discovery and verifies that restore rejects this forged historical boundary when recomputation observes the later conflict. This remains one tested tampering case in an isolated symbolic lifecycle candidate, not tamper-proof storage or general cognition.
