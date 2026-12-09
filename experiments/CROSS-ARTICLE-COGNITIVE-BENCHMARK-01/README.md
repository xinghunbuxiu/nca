# Cross-Article Cognitive Benchmark 01

Status: DESIGN / UNREVIEWED. This is a benchmark construction artifact, not a gold dataset.

## Purpose

Test whether an article-level interpreter can compare a previously stated claim with evidence in later articles, distinguish semantic relations, preserve provenance dependencies, and abstain when the evidence does not justify a decision.

This benchmark is deliberately separate from the deterministic orchestration tests in ARTICLE-REVISION-01. Passing a fixture test proves only that the pipeline executes its contract.

## Unit of evaluation

One case contains:
- an initial candidate claim with explicit scope;
- one or more source articles, each with immutable source text and an exact evidence excerpt;
- a proposed relation for each evidence item;
- a separate revision recommendation, which must cite the assessed evidence.

Allowed relation labels:
- SUPPORTS
- COUNTERS
- QUALIFIES
- IRRELEVANT
- UNRESOLVED

Provenance dependency is an additional axis, not a relation label. Two articles may both support a claim while sharing one upstream provenance root; they must not be counted as two independent confirmations.

## Required case coverage

The companion `cases.json` includes six draft scenarios: support, counterexample, scope qualification, lexical-but-irrelevant evidence, ambiguity requiring abstention, and derivative reporting with shared provenance.

All labels in that file are `DRAFT_UNREVIEWED`. They are author hypotheses for review, not reference answers, model outputs, or human gold labels. Do not calculate benchmark accuracy against them.

## Human review protocol

1. Two annotators independently review each case without seeing the draft label.
2. Each annotator records relation, exact supporting excerpt, rationale, unresolved ambiguity, and provenance assessment.
3. A third adjudicator resolves disagreements or explicitly retains UNRESOLVED.
4. Preserve all three records append-only, with reviewer identity, protocol version, timestamps, source hashes, and record digests.
5. Only after the independent records and adjudication are complete may a separate manifest mark the case ADJUDICATED. A status field alone is not proof of review.

No human review has been performed for this initial draft. Therefore no case may be marked ADJUDICATED.

## Scoring plan (after adjudication only)

Report:
- per-class precision, recall, and F1; macro-F1 across the five relation labels;
- confusion matrix, especially COUNTERS vs QUALIFIES and IRRELEVANT vs UNRESOLVED;
- abstention rate and selective risk at each coverage level;
- unsupported-revision rate: revisions whose cited evidence does not justify the action under adjudicated labels;
- false-revision rate: claims changed when all adjudicated evidence is SUPPORTS or IRRELEVANT;
- provenance overcount rate: dependent sources treated as independent confirmation;
- evidence-grounding rate: every decision cites a valid exact source excerpt.

Do not collapse relation accuracy and revision quality into one score. A correct relation label can still lead to an invalid revision policy decision.

## Experimental controls

- Freeze case text, source hashes, prompt/configuration, backend identity/version, and decoding settings before a run.
- Store raw backend output and its digest.
- Separate development cases from held-out evaluation cases.
- Do not tune prompts against the held-out set.
- Report deterministic fixture results separately from real-model results.
- Missing provider credentials or backend failures are reported as NOT RUN, never simulated as model success.

## Current limitations

NCA has a model-agnostic structured inference boundary, but no production provider is connected in this repository state. The current deterministic assessor fixtures do not perform natural-language understanding. This benchmark is a reviewable test-set proposal; it does not establish cognitive competence until independently adjudicated cases and real-backend runs exist.

## Next implementation step

Build a runner that consumes this case contract, invokes an explicitly configured semantic backend, stores source-grounded assessments and revisions, and emits machine-readable metrics only when the evaluation manifest is ADJUDICATED. Until then, the runner may emit predictions and operational diagnostics but must not emit accuracy claims.
