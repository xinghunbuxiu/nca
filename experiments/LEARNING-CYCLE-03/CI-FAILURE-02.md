# LEARNING-CYCLE-03 — CI-FAILURE-02

- Workflow: dedicated Push run `47339255338`, tested branch HEAD `a12c7c341bc7a2dca9f2bc6771755dc442fb40bf`.
- Focused suite: 7 tests; 6 passed and 1 failed.
- The earlier snapshot-field defect was corrected. The UNKNOWN fixture now correctly exercises an unobserved modulo-4 bucket; deterministic restore, duplicate idempotency, tamper rejection, support/challenge retention and original-candidate retention all passed.
- Remaining failure: `test_old_candidates_are_never_removed` asserted that a new candidate must be added after only the first incremental item (6→A), which did not alter the modulo-4 mapping. The test's expectation was premature; this was a test-sequencing defect, not evidence that an existing candidate was removed.
- Corrective direction: include the second material (3→A), which adds a previously unseen modulo-4 bucket and should create a distinct mapping identity while preserving the old candidate.
- The deterministic runner was skipped because the focused test step failed. This run is not a passing validation and is preserved permanently.
