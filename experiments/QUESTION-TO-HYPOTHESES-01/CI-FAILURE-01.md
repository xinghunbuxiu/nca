# QUESTION-TO-HYPOTHESES-01 — CI-FAILURE-01

- Workflow run: 47350742325
- Job: question-to-hypotheses
- Failed step: Focused tests
- Commit under test: PR merge candidate containing bridge implementation at branch HEAD c0e55696bab4d4933fe1735262002c48f6f5e61b
- Classification: test-fixture/oracle defect; not a production bridge defect.

## Observed failure

The test intended to verify rejection when one hypothesis lacks a prediction, but supplied only one prediction row. The existing TestProposal validator correctly rejects fewer than two rows before the active-testing ranker can check whether every expected hypothesis ID is covered. The test expected a later validation error and therefore asserted the wrong diagnostic.

## Correction

The fixture now supplies two rows but substitutes an unknown hypothesis ID for one expected ID. This reaches the intended exact-coverage validation branch. The original failed run and log are retained; no historical result is overwritten.

## Scope

This failure does not establish a flaw in hypothesis reasoning or test ranking. It exposes an invalid test fixture. The corrected test requires fresh exact-HEAD Push, PR and full NCA CI.
