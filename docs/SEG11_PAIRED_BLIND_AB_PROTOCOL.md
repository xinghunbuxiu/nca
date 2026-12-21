# SEGMENTATION-11 paired blind A/B candidate comparison

## Purpose

This protocol compares two candidate segmentations of the same source context using paired, blinded human review. It produces descriptive evidence about reviewer decisions and candidate-to-candidate decision shifts. It does **not** estimate accuracy, establish a gold standard, or select a winner by majority vote.

The candidate strings are supplied by an upstream generator. The protocol does not implement or endorse a segmentation algorithm.

## Input contract

Each pair contains exactly:

- `pair_id`: evaluator-only stable identifier;
- `context`: the same source context for both candidates;
- `candidate_a`: candidate A's segmentation text;
- `candidate_b`: candidate B's segmentation text.

Every pair must have a unique `pair_id`. Candidate outputs and context are non-empty, trimmed, bounded strings.

## Blinding and assignment

1. The coordinator maps candidate A/B to opaque item IDs using the registered randomization seed.
2. The reviewer packet contains only opaque item ID, candidate text, and source context. It contains no candidate label, pair ID, generator identity, or candidate digest.
3. Each primary reviewer receives an independently shuffled packet containing both candidates for each source pair. This is a paired design: reviewers may recognize that two items share a context, but cannot identify which is A or B from packet metadata.
4. The candidate identity map is evaluator-only and is durably sealed as a `CANDIDATE_COMPARISON_PRIVATE_MAP` event.
5. Primary reviewers submit exactly one `UNIT`, `NOT_UNIT`, `AMBIGUOUS`, or `UNKNOWN` decision and a rationale for every item.
6. Submissions are sealed before disagreement resolution. A distinct third reviewer receives only disputed items and does not see the primary reviewers' answers.
7. The evaluator compares sealed submissions and retains ambiguity/unknown outcomes. Panel agreement remains agreement, not reference truth.

## Interpretation

The report includes:

- A/B decision distributions;
- within-reviewer A-vs-B decision match rates for each source pair;
- reviewer agreement/disagreement and third-party dispositions;
- candidate and panel manifest digests.

These are descriptive comparisons only. In particular:

- A higher `UNIT` rate is not evidence of better segmentation.
- Reviewer agreement is not correctness.
- No accuracy, precision, recall, or winner claim is permitted without an independently established reference set and a separately validated scoring protocol.
- `AMBIGUOUS` and `UNKNOWN` are preserved rather than coerced into binary labels.

## Run-lifecycle binding

Use `prepare_candidate_comparison()` to create the panel and private map. Seal both with `record_candidate_comparison_prepared()`, then seal primary and (if needed) third-party submissions using the durable reference-panel ledger methods. Call `evaluate_candidate_comparison()` and persist its `panel_evaluation` with `ledger.record_evaluation()`.

When freezing the SEG-11 run, pass the ledger path and the panel manifest digest to `freeze_run()`. The frozen manifest binds the full ledger file digest and, when present, the private candidate-map digest. Unseal revalidates the event chain, candidate-map schema, item coverage, and candidate/context digests against the blinded packets.

## Operational limitations

The code does not authenticate reviewer identities, provision isolated reviewer accounts, prevent collusion, or prove independent execution environments. The coordinator must arrange genuinely separate human reviewers and preserve the operational audit trail. Synthetic tests validate protocol mechanics only; they are not human-review results.
