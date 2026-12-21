# SEGMENTATION-11 Multi-Hypothesis Inventory Review Protocol 01

Status: PROTOCOL + INITIAL REFERENCE IMPLEMENTATION — CI VALIDATION PENDING
Scope: bridge the common-input generator adapter's span-set output to blinded human review without collapsing inventories to one selected span.

## 1. Problem statement

The common-input adapter emits, for each target observation and each method, a set of source-aligned spans. Method A emits a greedy non-overlapping projection; Method B emits an overlapping candidate inventory. The existing candidate-intake and paired A/B panel contracts instead require exactly one non-empty candidate string per source item.

Selecting one span after inspecting outputs would discard hypotheses, suppress overlaps, erase no-proposal outcomes, and introduce a post-hoc selection degree of freedom. The existing single-candidate intake must therefore not be used as an adapter for span inventories.

## 2. Unit of review

The review unit is one frozen target observation, not one candidate span. A reviewer receives:
- opaque target item ID;
- the frozen target text and its permitted context window;
- a list of unique span hypotheses found by either method;
- for each hypothesis, an opaque hypothesis ID and exact source-aligned start/end offsets plus surface text.

The reviewer does not receive method labels, generator names, A/B identities, method-specific counts, or the private mapping from hypotheses to generators. Hypotheses are deduplicated by exact (start, end) within a target. If both methods propose the same span, the reviewer judges it once; the evaluator-only map records that both methods proposed it.

The target item remains one review item even when it contains many hypotheses. This preserves the fact that hypotheses from one target share a context family and must not be misrepresented as independent samples.

## 3. Explicit no-proposal semantics

Each method-target output is an array:
- non-empty array: one or more proposed spans;
- empty array: explicit `NO_PROPOSAL`.

Null, missing target keys, malformed spans, duplicate spans, out-of-range offsets, and surfaces that do not equal the frozen target slice are invalid—not abstentions.

A target with no hypotheses from either method remains in the evaluator manifest and reviewer packet with an empty hypothesis list. Reviewers submit an empty decision map for that target. They are not asked to invent a span or classify an absence as a linguistic unit.

If one method proposes no span and the other proposes spans, the reviewer evaluates the union of actual spans. The private evaluator map preserves which method proposed none. A no-proposal is not converted into a fake candidate, and it is not silently dropped from method-level reporting.

## 4. Blind packet and private mapping

The public-to-reviewer packet contains only:
- protocol/schema version;
- opaque reviewer and target IDs;
- target text/context;
- randomized hypothesis order;
- opaque hypothesis IDs;
- exact offsets and surface text.

The evaluator-only manifest contains:
- the shared input-manifest digest;
- both method IDs, revisions, configuration digests and output digests;
- for each target, the exact span set emitted by each method;
- the union hypothesis IDs and their method-membership bitset;
- explicit per-method `NO_PROPOSAL` states;
- packet digests, reviewer assignments, randomization seed and protocol digest.

The private manifest is not included in reviewer packets or reviewer submissions. Every reviewer receives the same hypothesis payload for a target, but independent randomized ordering and opaque IDs. Target IDs/context families must remain stable across the two generator outputs.

## 5. Reviewer response contract

For every assigned target, a reviewer must return exactly one decision for every presented hypothesis ID and no others:
- `UNIT`
- `NOT_UNIT`
- `AMBIGUOUS`
- `UNKNOWN`

Each hypothesis decision requires a rationale. An empty hypothesis list requires an empty decision map. Missing decisions, duplicate IDs, additional IDs, or any attempt to submit method labels are rejected.

Two primary reviewers work independently. Disagreements are sent to a distinct third reviewer using only the disputed target and hypothesis payload; primary decisions and rationales remain hidden. Third-party outcomes are recorded but are not automatically promoted to reference truth. `AMBIGUOUS` and `UNKNOWN` remain explicit states.

## 6. Permitted descriptive comparisons

After submissions are sealed and validated, the evaluator may report:
- target count and source-family count;
- method-specific proposal counts and no-proposal counts;
- unique union-hypothesis count and shared-span count;
- overlap/nesting/crossing counts within each method's output;
- reviewer agreement and disagreement by hypothesis;
- method-specific counts of hypotheses receiving each panel disposition;
- method membership of hypotheses receiving each disposition;
- per-target inventory sizes and exact-set intersection/union diagnostics.

These are descriptive outputs. Panel agreement is not truth. Third-party disposition is not automatically gold. No accuracy, recall, precision, F1, superiority, winner, or linguistic-correctness claim is permitted unless a separately frozen and independently established reference standard is later authorized.

Candidate counts are not directly comparable as segmentation quality: A emits a greedy path while B emits an overlapping inventory. No-proposal rates must be shown separately and never hidden by denominator changes.

The common-input adapter reports pairwise span geometry separately for each method:
- `overlapping_pairs`: two distinct spans share at least one source position;
- `nested_pairs`: one span strictly contains the other;
- `crossing_pairs`: spans overlap but neither contains the other.

These categories are mutually exclusive and must sum to `overlapping_pairs`. They describe inventory geometry only; they do not indicate which boundary is linguistically correct.

## 7. Integrity and reproducibility gates

Before panel preparation:
1. Validate the exact common input manifest and disjoint training/target IDs.
2. Validate both generator revisions/configuration digests and shared input-manifest digest.
3. Recompute both output digests.
4. Validate every span against the exact target string using zero-based, half-open Unicode code-point offsets.
5. Require exactly one output array for every target from each method.
6. Deduplicate the union only by exact span coordinates; preserve distinct overlapping/nested spans.
7. Bind every opaque hypothesis ID to target ID, offsets, surface digest and method-membership set.
8. Freeze reviewer packets and evaluator-only mapping before any reviewer sees the material.
9. Reject any mutation between preparation, submission sealing and evaluation.

## 8. Relationship to existing contracts

This protocol does not alter:
- `NCA-SEG11-CANDIDATE-INTAKE-01`, which remains a single-span-per-pair contract;
- `NCA-SEG11-CANDIDATE-COMPARISON-01`, which remains a paired single-candidate comparison;
- the existing reference-panel ledger lifecycle.

Do not pass span-inventory outputs to either single-candidate contract. A future implementation must use a distinct schema/version and dedicated tests, or explicitly version the reference-panel response model. It must not weaken the existing validators to accept mixed single-span and inventory payloads.

## 9. Initial implementation mapping

The initial executable implementation is:
- `experiments/segmentation11_multi_hypothesis_panel.py`
- `tests/test_segmentation11_multi_hypothesis_panel.py`

It exposes:
- `prepare_inventory_panel()`: validates the two method inventories and creates blind primary packets plus a separate evaluator-private provenance map;
- `make_inventory_submission()`: validates exact target and hypothesis coverage, including empty decision maps for targets with no hypotheses;
- `prepare_inventory_resolution_packet()`: exposes only hypotheses with differing primary decisions to the distinct third reviewer;
- `evaluate_inventory_panel()`: reports primary agreement and optional third-party dispositions without promoting any result to reference truth.

The generator adapter now returns `target_texts` so the panel can verify every span against the exact frozen target string. The SEGMENTATION-11 JCS workflow invokes the dedicated panel test module.

This is an initial reference implementation, not a production reviewer service. Packet delivery, reviewer authentication, independent custody, OS-level isolation, durable submission sealing and immutable lifecycle ledger integration are not provided by this module. A caller must protect the evaluator-private manifest and sealed submissions.

## 10. Current limitations and gate

This document is a protocol design, not an implemented or validated workflow. The repository still lacks a frozen, rights-reviewed natural-source P2 corpus. Controlled/synthetic inputs may validate software behavior only. No human review, natural-language correctness, reference truth, or P2 readiness is claimed.
