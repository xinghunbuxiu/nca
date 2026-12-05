# ARTICLE-CONTEXT-01 — exact local context variation

## Research question

When the same character sequence occurs in different sentence contexts, can NCA preserve and compare those exact contexts, then append newly observed contexts without erasing earlier ones?

## Method

- Reuse raw article observations and the existing sentence-span mapping.
- Group each surface candidate's occurrences by the exact pair of local left/right context strings.
- Give each context signature a deterministic ID derived from candidate identity and exact context.
- Compare two analyses of the same candidate identity and report added/removed context IDs and occurrence totals.
- Do not infer word senses, semantic roles, syntax, truth, or semantic difference.

## Controlled fixture

The surface form “苹果” appears in two deliberately different text settings:
- “我吃苹果。苹果很甜。”
- “苹果公司。苹果手机。”

A third article is appended later:
- “切开苹果。苹果成熟。”

No sense labels or semantic annotations are supplied.

## Limits

The system only detects exact local character-context variation under a fixed context window. Context groups are not meanings or word senses. It does not know whether the examples refer to fruit, a company, a brand, or something else. It does not decide whether any sentence is true. Context windows can be affected by sentence-boundary heuristics and truncation.

## Validation

See `RESULT-01.md` for exact-head workflow status. Preserve any failure as a separate `CI-FAILURE-*.md` file; do not overwrite earlier records.
