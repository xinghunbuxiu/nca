# ARTICLE-LEARNING-01 — raw article observation

## Research question

Can NCA accept an unlabelled raw article, preserve it byte-for-byte at the text level, split it into traceable sentence spans, and discover repeated surface patterns with exact provenance and local context—without a dictionary, semantic labels, or an external language model?

## Method

- Keep each source article as an immutable `Observation`.
- Split only on a small declared set of punctuation and line-break boundaries. Preserve exact Unicode code-point offsets into the original article.
- Convert sentence spans into traceable sentence observations and run the existing repeated-substring candidate discovery over those units.
- Map each discovered occurrence back to its original article offsets and preserve sentence/source IDs, local left/right context, and sentence content hash.
- Repeated substrings remain `CANDIDATE` with evidence kind `REPEATED_SURFACE_PATTERN`.
- Snapshot/restore reconstructs the raw article set and deterministically regenerates sentence and candidate views.

## Controlled material

Two short synthetic Chinese articles use repeated surface forms such as “模型通过”. No dictionary, tokenizer, labels, semantic annotations, or external model output is supplied to the learner.

## Limits

This is structural observation, not word segmentation, syntax parsing, semantic understanding, fact extraction, or truth verification. A repeated substring may be a coincidental character sequence, a partial word, or a phrase fragment. Sentence splitting is a punctuation heuristic and may fail on abbreviations, quotations, decimal numbers, headings, and languages with different punctuation conventions. Candidate count/occurrence count are not confidence or correctness.

## Validation

Exact-head Push/PR and full NCA CI outcomes are recorded in `RESULT-01.md`. Failures, if any, are preserved as separate `CI-FAILURE-*.md` files.
