# COGNITION-FOUNDATION-02 — Near-duplicate content-family stress test

Date: 2026-12-04

## Question

Can byte-different copies with different claimed source IDs create false independent support for a repeated surface candidate?

## Method

- Compute character-shingle sets for each complete observation.
- Calculate pairwise Jaccard similarity.
- Link observations whose similarity meets a configurable threshold.
- Use connected components as content families.
- Require candidate occurrences to span a configurable minimum number of content families.

This is a surface-level near-duplicate heuristic. It does not infer paraphrase, meaning, author identity, source authenticity, or truth.

## Attack fixture

Two observations share almost all text but differ in the final character:

- `prefix-common-tail-AAAA`
- `prefix-common-tail-AAAB`

They carry different observation IDs, different source IDs, and different content hashes. The repeated candidate `common` should be found without the family guard and rejected when two distinct content families are required.

## Unrelated control

Two unrelated surface strings both contain `common`:

- `alpha-common-111`
- `omega-common-999`

The control checks that the configured similarity threshold does not merge every pair sharing the target substring.

## Known risks

- Shared boilerplate can merge unrelated documents.
- Paraphrases with low character overlap will not be recognized.
- Transitive connected components can chain multiple documents into one family.
- Similarity thresholds depend on language, document length, and corpus composition.
- Claimed source IDs remain unauthenticated.

No universal threshold is selected. No semantic or open-domain learning claim is made.


## Result

Dedicated workflow run `47294165078` passed on commit `7af00015a06907a2b6844b4a721ebcb876a23c92`. The near-duplicate attack produced 17 candidates without the family guard and zero with it; the unrelated control retained the target candidate. Full metrics and limitations: [NEAR-DUPLICATE-RESULT-01.md](NEAR-DUPLICATE-RESULT-01.md).
