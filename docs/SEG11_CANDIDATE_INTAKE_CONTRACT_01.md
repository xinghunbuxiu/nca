# SEGMENTATION-11 Candidate Intake Contract 01

Date: 2026-12-21  
Status: IMPLEMENTED STRUCTURAL GATE — no real source bundle or human panel has been submitted

## Purpose

This contract is the intake boundary between source acquisition/candidate generation and the existing paired blind A/B comparison. It prevents a panel from being prepared from untraceable text, mismatched inputs, fabricated candidate strings, or candidate outputs whose recorded digests do not match.

Implementation:
- `experiments/segmentation11_candidate_intake.py`
- `tests/test_segmentation11_candidate_intake.py`

## Required evidence

### 1. Source artifact

Each source artifact records:
- stable artifact ID;
- exact decoded source text and SHA-256 over its exact UTF-8 encoding;
- origin description;
- rights basis: `PROJECT_AUTHORED`, `LICENSED`, `PERMISSION_GRANTED`, or `PUBLIC_DOMAIN`;
- a reference to the supporting rights/authorship evidence;
- explicit custodian review attestation;
- source-family ID;
- lineage status `KNOWN` or `UNKNOWN`.

The validator preserves leading/trailing whitespace and line endings. It does not normalize Unicode or newlines. It does not fetch or independently verify the rights evidence: the custodian's attestation remains an external responsibility. Unknown lineage must use the shared `UNKNOWN` family marker and is excluded from the known independent source-family count.

### 2. Source item

Each item points to exact zero-based, half-open Unicode code-point offsets within one artifact:
- `start` / `end`: exact item span;
- `context_start` / `context_end`: context window containing the item;
- inclusion rationale.

The validator derives item text and context from the immutable source text; caller-supplied replacement text is not accepted. Boolean offsets are rejected even though Python treats booleans as integers.

### 3. Candidate generators

At least two registered generator runs are required. Each records:
- method name and version;
- full Git code revision;
- configuration SHA-256;
- exact shared input-manifest SHA-256;
- output SHA-256.

A/B candidates must come from distinct code/configuration identities. Both generators must declare the same frozen input-manifest digest. The output digest is recomputed from the exact candidate strings supplied in the pair records.

### 4. Paired candidate output

Each source item has exactly one A/B pair. Candidate A and B must:
- be produced by two distinct registered generators;
- be non-empty, trimmed strings;
- each be an exact substring of the frozen source item;
- retain the same source context.

This intake version treats each candidate as a proposed unit/span hypothesis, not a complete sentence segmentation string. The blind panel then asks reviewers to classify each proposed unit as `UNIT`, `NOT_UNIT`, `AMBIGUOUS`, or `UNKNOWN`.

## Validation result semantics

`validate_candidate_intake(bundle)` returns panel-ready pair records and provenance counts only after all structural checks pass.

The return object deliberately states:
- `rights_claims_independently_verified: false`;
- `linguistic_correctness_established: false`;
- `final_heldout_accessed: false`.

A successful structural validation is not a license opinion, a semantic evaluation, a reviewer qualification, or evidence that one generator is better.

## Test coverage

The focused test suite covers:
- a valid intake bundle;
- source digest mismatch;
- unreviewed/unknown rights;
- boolean offsets;
- invalid context windows;
- mismatched generator input manifests;
- candidate output digest mutation;
- candidate text absent from the source item;
- reuse of one generator on both sides;
- identical A/B code/configuration;
- duplicate pair records;
- exact whitespace preservation;
- unknown lineage not counted as an independent family.

## Current research status

No real source artifact bundle has yet passed this gate. Existing NCA 1.5 corpora are project-authored parser/intent examples; they are not automatically promoted into a representative SEG-11 segmentation corpus. The SEGMENTATION-01/02/03 generators remain controlled statistical substring methods and must be separately frozen and named before any human A/B panel.

The next experiment is to prepare a small, rights-reviewed source bundle and run two reproducible candidate generators against its identical frozen item manifest. Only the resulting validated pairs may be passed to `prepare_candidate_comparison()`.
