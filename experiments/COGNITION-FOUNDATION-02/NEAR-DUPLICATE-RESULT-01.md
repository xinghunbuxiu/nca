# COGNITION-FOUNDATION-02 — Near-duplicate content-family result 01

Date: 2026-12-04

## Execution evidence

Dedicated workflow run **47294165078** succeeded on commit `7af00015a06907a2b6844b4a721ebcb876a23c92`.

- Raw candidate-discovery tests passed.
- Existing observation/source/content-hash stress tests passed.
- Near-duplicate family evaluator test passed.
- Near-duplicate experiment completed with `execution_passed=true`.

## Attack result

Inputs:

- `prefix-common-tail-AAAA`
- `prefix-common-tail-AAAB`

The two observations have distinct observation IDs, claimed source IDs, and content hashes. Under the tested character-shingle Jaccard threshold 0.70 and shingle size 3:

| Metric | Result |
|---|---:|
| Candidate count without content-family guard | 17 |
| Candidate count with content-family guard | 0 |
| Target candidate `common` without guard | Found |
| Target candidate `common` with guard | Rejected |

## Unrelated control

Inputs:

- `alpha-common-111`
- `omega-common-999`

At threshold 0.80, the shared target candidate `common` remained discoverable. The control yielded 4 candidate values overall.

## Interpretation and limitations

This validates only the two controlled fixtures. Character-shingle Jaccard detects surface overlap, not semantic paraphrases. Shared boilerplate may merge unrelated sources; low-overlap rewrites may evade grouping; transitive connected components may chain observations into one family. The threshold is not universal and source IDs remain unverified claims.

## Decision

- Keep content-family support as a configurable evidence dimension, not a hard-coded universal rule.
- Do not call the result semantic deduplication, independent-source authentication, or truth verification.
- Next experiment should deliberately introduce shared templates, low-overlap paraphrases, and transitive similarity chains, then measure both false merges and missed duplicates.
