# SEGMENTATION-03 — hypothesis-preserving candidate discovery design

Date: 2026-12-05
Status: DESIGN FROZEN BEFORE IMPLEMENTATION

## Research question

Can NCA discover reusable expression candidates from raw materials while preserving competing/overlapping hypotheses, rather than prematurely forcing a single segmentation? Can candidate discovery be evaluated separately from segmentation and UNKNOWN decisions?

## Motivation from SEGMENTATION-02

- Candidate discovery 01 achieved validation exact-span F1 0.561 and boundary F1 0.738, but the candidate score ranked single-codepoint fragments above several longer expressions.
- Candidate 02 weighted non-overlap projection reduced exact-span F1 to 0.364 and recall to 0.5. It discarded legitimate spans in a corpus with overlapping/nested expressions.
- A simple abstention count achieved UNKNOWN recall 1.0 only while falsely rejecting 3–8 of 8 known cases.
- These results show that candidate discovery, segmentation, and abstention are different decisions. They must not be collapsed into one prediction.

## Required output model

A candidate is a hypothesis, not a committed token. Each candidate record should retain:
- raw surface;
- occurrence locations and source observation IDs;
- left/right context evidence and their distributions;
- frequency and distinct-observation support;
- overlap / containment relations with other candidates;
- competing segmentation hypotheses;
- status such as CANDIDATE, AMBIGUOUS, SUPPORTED, REJECTED, or UNKNOWN;
- append-only evidence and revision history.

Do not greedily delete contained candidates. Do not treat frequency or score as lexical confidence. A candidate can be a valid expression in one context and a subfragment in another.

## Separate evaluation tracks

### A. Candidate inventory discovery
Evaluator-only gold compares candidate surfaces against target expression surfaces in validation. Report:
- candidate type precision/recall;
- target-expression coverage;
- candidate support count distribution;
- candidate overlap/containment count;
- false candidate type count;
- UNKNOWN candidate contamination.

### B. Occurrence segmentation
Separately report exact-span and character-boundary precision/recall/F1. A candidate being present in the inventory does not mean every occurrence is a valid segment.

### C. Ambiguity retention and resolution
Construct cases where the same raw character sequence can support more than one segmentation. Before feedback, the correct output may be multiple hypotheses / AMBIGUOUS rather than one forced answer. After explicit contextual feedback, measure whether the relevant hypothesis is updated without deleting the earlier alternative.

### D. UNKNOWN
Measure UNKNOWN precision/recall/F1 and false abstentions separately. Do not use a raw count threshold as the sole decision criterion.

## Learning and feedback boundary

The learner receives raw text and opaque IDs. Optional feedback is a separate explicit event that identifies an occurrence/context and a human response such as “same reusable expression”, “not a unit here”, or “insufficient evidence”. The feedback event is evidence, not an infallible universal dictionary entry. Preserve source, scope, time/order, conflicts, and revisions.

No target vocabulary, target spans, word list, tokenizer, hidden split metadata, or gold mapping enters the learner. The learner must be able to retain conflicting evidence and return UNKNOWN.

## Protocol

1. Keep SEGMENTATION-01 and SEGMENTATION-02 artifacts immutable.
2. Build a new fixture/evaluator version with explicit ambiguous cases and evaluator-only target-expression inventory.
3. Validate train/validation/final split family isolation and public payload allowlist.
4. Implement candidate inventory learner that emits competing hypotheses and evidence, not a final segmentation.
5. Evaluate inventory discovery on validation only.
6. Add a separate feedback event protocol and test scoped revision / conflict retention.
7. Evaluate occurrence segmentation only after a distinct decision layer is specified.
8. Freeze implementation and parameters before final-heldout evaluation exactly once.

## Interpretation limits

Even a successful synthetic candidate-inventory result does not prove semantic understanding, general Chinese segmentation, causal reasoning, or autonomous cognition. This experiment only tests whether raw repeated expressions can become evidence-backed, revisable hypotheses.
