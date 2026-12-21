# SEGMENTATION-11 Common-Input Generator Adapter 01

Status: DEVELOPMENT DIAGNOSTIC ONLY
Module: `experiments/segmentation11_generator_adapter.py`
Tests: `tests/test_segmentation11_generator_adapter.py`

## Purpose

Provide one deterministic input contract for two genuinely different candidate-generation paths, so their behavior can be inspected without conflating candidate discovery with a final segmentation.

The adapter accepts only:
- training observations: opaque ID -> raw text;
- target observations: opaque ID -> raw text.

Training and target IDs must be disjoint. Both methods are bound to the same canonical input-manifest SHA-256. No gold labels, target annotations, or human judgments are accepted.

## Methods

### A — frequency-trained greedy longest match

- Enumerates training substrings up to a fixed maximum code-point length.
- Retains substrings meeting frozen occurrence and distinct-observation thresholds.
- Sorts by descending length, then lexical order.
- Scans each target left-to-right and selects the first longest matching candidate at each cursor.
- Produces a non-overlapping greedy projection.

This is a deliberately simple, interpretable baseline. It is not a learned segmentation model.

### B — SEGMENTATION-03 evidence proposer

- Calls the existing `propose_candidates()` implementation on training observations only.
- Uses its recurrence, distinct-observation, and left/right context-diversity thresholds.
- Projects every selected candidate surface to all occurrences in each target observation.
- Preserves overlapping and nested spans.

This produces a candidate inventory, not a single segmentation path.

Both methods apply the same candidate-surface eligibility rule before target projection: a surface must begin with a Unicode letter or number and may then contain letters, numbers, or combining marks. Whitespace and punctuation are excluded, including punctuation-attached strings such as 国。. This prevents sentence delimiters from entering the candidate inventory as if they were lexical units. The policy is recorded in each method configuration and covered by regression tests.

## Output contract

Each method record includes:
- method ID/name;
- shared input-manifest digest;
- exact configuration and configuration digest;
- target observation -> list of source-aligned candidate spans;
- deterministic output digest.

Every candidate record contains its exact surface and zero-based, half-open Python Unicode code-point offsets. The adapter checks that the surface equals the corresponding target-text slice and rejects duplicate spans.

An empty span list is an explicit no-proposal outcome. It must not be replaced by a fabricated candidate.

The comparison section also reports per-target exact-span intersection, A-only/B-only counts, exact-span Jaccard, B-side overlapping-span-pair counts, and whether either method abstained. These are descriptive set diagnostics only; Jaccard is not accuracy and does not account for gold segmentation or linguistic validity.


The adapter additionally emits deterministic stratified counts for each method:

- target-text length buckets: 1–8, 9–16, 17–32, and 33+ Unicode code points;
- candidate-span length buckets: 1, 2, 3–4, and 5+ code points;
- relative start and end boundary quartiles (Q1–Q4), computed by dividing the zero-based boundary offset by target-text code-point length;
- total targets, total spans, and no-proposal target count.

These are marginal distributions, not quality scores. The implementation enforces count conservation: every target and every emitted span must appear in exactly one bucket for each applicable dimension. Empty inventories contribute to target-length/no-proposal counts but not to span-length or position counts. The buckets are descriptive and must not be interpreted as optimal length ranges or preferred boundary locations.


## Per-target structural difference profile

For every target observation, the comparison reports:

- inventory status: `BOTH_NO_PROPOSAL`, `EXACT_INVENTORY_MATCH`, `PARTIAL_INVENTORY_OVERLAP`, or `DISJOINT_INVENTORIES`;
- A/B candidate counts, signed count delta, shared/A-only/B-only counts, and symmetric-difference count;
- exact-span Jaccard when the union is non-empty;
- candidate density per 100 target code points;
- A/B overlap, nested, and crossing pair counts and their signed B-minus-A deltas.

When both methods emit no spans, Jaccard is `null` rather than 1.0: an empty/empty pair is recorded as `BOTH_NO_PROPOSAL`, not presented as a measured inventory match. The `structural_difference_targets` list is sorted by descending symmetric-difference count, then target ID, solely to make the largest absolute discrepancies easy to inspect. It is not a ranking of method quality. Density is a length-normalized count, not a correctness rate.

## Interpretation limits

This adapter is a common-input development diagnostic. It does not:
- prove the methods are linguistically correct;
- establish that inputs are eligible natural-source P2 material;
- convert an inventory into one candidate per item;
- construct SEG-11 blind A/B reviewer packets;
- establish reviewer independence or reference truth;
- authorize accuracy, winner, or superiority claims.

In particular, A's greedy non-overlapping path and B's overlapping inventory are intentionally different output behaviors. Their counts are not directly comparable as if they measured the same segmentation objective. A later P2 study must define and freeze a candidate-level comparison policy that preserves multiple hypotheses and abstentions rather than selecting a convenient top span after seeing outcomes.

## Current gate

The repository still lacks a frozen, rights-reviewed natural-source P2 item set. The adapter can be exercised on controlled development inputs only. Do not pass its outputs to `prepare_candidate_comparison()` until the source-intake and reviewer-pair contracts explicitly support multi-hypothesis and no-proposal states.
