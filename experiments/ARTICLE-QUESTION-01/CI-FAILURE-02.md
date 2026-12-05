# ARTICLE-QUESTION-01 — CI-FAILURE-02

- Workflow run: `47344496639`
- Commit under test: `d8bee2a55485d6f910aa9edd71484599ada72a57`
- Failure: restore converted nested JSON lists to tuples by mutating the caller's snapshot dictionary. Deterministic replay then compared the reconstructed snapshot with the mutated input and rejected an otherwise valid JSON round trip.
- Evidence: five tests passed; `test_snapshot_restore_is_deterministic_and_json_compatible` failed with `research question snapshot failed deterministic replay`.
- Classification: restore function violated input immutability.
- Resolution: copy each question row before converting its collection fields. This is recorded in a subsequent fix commit. This failure record remains unchanged.
