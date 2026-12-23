# SEGMENTATION-11 Raw Candidate Proposal Adapter 01

Status: IMPLEMENTED ON CONTROLLED FIXTURES; NOT A NATURAL-LANGUAGE RESULT.

## Scope

This adapter provides one deterministic raw-input interface and two explicitly distinct proposal policies:

- **FREQUENCY_OVERLAP**: emits every occurrence of every eligible recurring raw substring, retaining overlaps.
- **LONGEST_MATCH**: greedily projects the longest eligible substring at each cursor position, producing a non-overlapping diagnostic baseline.

Both methods receive the same separate training and target maps. The input manifest digest is identical across method runs. Training and target observation IDs must be disjoint. Exact source text is not normalized. Spans use zero-based, half-open Unicode code-point offsets and preserve exact surface text.

## Decision and abstention

Each target returns PROPOSED with its full span set, or ABSTAIN / NO_ELIGIBLE_MATCH. The adapter does not invent a candidate when no eligible substring matches. It does not force one winner among overlapping hypotheses in FREQUENCY_OVERLAP.

## Provenance

Outputs include input, configuration and output SHA-256 digests, method name, caller-supplied code revision, target IDs, exact offsets, and supporting training observation IDs. Digests provide reproducibility/integrity checks, not external identity authentication.

## Claim boundary

This is an engineering interface and controlled-fixture comparison. Both methods are raw substring heuristics. It does not establish lexical units, word boundaries, semantic segmentation, natural-language quality, or P2 reviewer agreement. No natural-source material was acquired; P2 remains BLOCKED pending source rights/provenance intake.

## Context provenance extension

The proposal API accepts an optional `training_contexts` mapping from training observation IDs to caller-supplied context IDs. Each candidate now records the context IDs represented by its supporting training occurrences, plus the distinct-context count. Missing context metadata remains missing; the adapter does not infer contexts from text or observation IDs. Context counts are provenance descriptors, not evidence of linguistic correctness or statistical independence.

Training and target sets must have disjoint observation IDs and must not contain exact duplicate raw-text values. This is a conservative leakage guard; it does not prove that near-duplicate or related texts are independent. The frozen comparison runner uses explicit synthetic context labels solely to test propagation.
