# ARTICLE-QUESTION-VALIDATION-01 — CI-FAILURE-01

- Workflow run: `47345070328`
- Commit under test: `d979278319c276b2003818823e06623268fe7276`
- Failure: test expected the novel left context to contain one character, but the configured context window is two code points. The implementation correctly retained the exact two-character context `我买`.
- Evidence: 11 of 12 focused tests passed; `test_novel_context_is_preserved_without_meaning_claim` failed only on the expected fixture value.
- Classification: test-fixture expectation error, not a validation algorithm failure.
- Resolution is recorded in a subsequent test/runner correction. This failure record remains immutable.
