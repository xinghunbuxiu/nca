# QUESTION-TO-HYPOTHESES-03 — CI-FAILURE-01

- Workflow run: 47355741122 (Push).
- Failed step: focused tests.
- Exact tested HEAD: 0a41ad7b545872e95e490f6b9cfa5d664d88a50c.
- Result: 7/7 tests errored during fixture setup.
- Cause: test and runner fixtures instantiated Observation directly without the required content SHA-256. The existing Observation contract correctly rejected those fixtures.
- Classification: experiment fixture construction defect; no evidence against or for the hypothesis evaluator itself.
- Correction: use Observation.create(...) so fixture hashes are generated and validated by the canonical factory.
- This failure record is immutable; the corrected run is a separate result.
