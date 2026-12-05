# LEARNING-CYCLE-03 — CI-FAILURE-01

- Workflow: NCA 3.0 incremental learning cycle 03, PR run `47339007439`.
- Tested branch head: `97152c9009179cf99b2682ea7fa852d6751ccda0` (PR merge checkout `c8cd0983c1305d8a2a40d4ca031d3cbaf2f63d28`).
- Focused suite: 7 tests; 3 errors and 1 failure.
- Three errors: snapshot serialization referenced `mismatch_indices`, which does not exist on the `InducedRule` type used by the exact-fit induction module.
- One failed assertion: the fixture expected an UNKNOWN bucket from a modulo-3 candidate, but the initial observations made that modulo-3 rule contradictory, so the candidate was never induced. The test did not create the intended uncovered-bucket condition.
- Classification: implementation/schema mismatch plus invalid experiment fixture. The run is not a successful validation and is retained permanently.
- Corrective direction: serialize only actual `InducedRule` fields; construct a fixture with a present modulo candidate and an unobserved residue; preserve candidate identity when an expanded dataset yields a changed mapping.
- The deterministic experiment runner was skipped because focused tests failed.
