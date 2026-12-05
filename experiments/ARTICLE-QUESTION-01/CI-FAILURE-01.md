# ARTICLE-QUESTION-01 — CI-FAILURE-01

- Workflow run: `47344277237`
- Commit: `809f88b4b02de9eb6d50adecb2cee736583d938b`
- Failure: snapshot output used Python tuples from dataclass serialization, while restore intentionally required JSON-compatible lists. The focused test exposed the mismatch.
- Evidence: five tests passed; `test_snapshot_restore_is_deterministic_and_json_compatible` failed with `ValueError: context_ids must be a list`.
- Classification: serialization contract defect in the new question ledger.
- Resolution is recorded in a subsequent commit. This failure record is immutable and is not overwritten.
