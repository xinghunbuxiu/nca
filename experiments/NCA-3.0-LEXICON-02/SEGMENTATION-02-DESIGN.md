# SEGMENTATION-02 — three-way validation and abstention design

Date: 2026-12-05
Status: DESIGN FROZEN BEFORE IMPLEMENTATION
Branch: `research/nca-3-0-learning-to-solution-model`

## 1. Research question

Can a raw-expression learner reject spurious substring candidates and abstain on unsupported expressions, while retaining useful boundary recall on independently generated material?

This experiment follows SEGMENTATION-01 candidate discovery 01. It does not claim semantic learning, natural Chinese segmentation, or lexical grounding.

## 2. Immutable prior evidence

SEGMENTATION-01 fixture v2 and candidate discovery 01 are frozen historical evidence. Their data, parameters, predictions, metrics, and failures must not be rewritten.

Candidate discovery 01 produced exact-span F1 0.552 and boundary F1 0.727 on the v2 held-out set. The longest-match baseline produced exact-span F1 0.571. The candidate method emitted context fragments and subfragments and did not abstain on any held-out case. These results may motivate hypotheses, but v2 held-out labels and metrics MUST NOT be used to tune SEGMENTATION-02.

## 3. Split protocol

Create a new independently seeded fixture with three disjoint partitions:

- train: public raw observations used to induce candidates;
- validation: public raw observations used for candidate selection and threshold selection;
- final held-out: public raw observations evaluated exactly once after the method and parameters are frozen.

The split unit is a context-family / generation-family, not an individual row. No family ID, target span, concept ID, known/unknown flag, or split label is included in learner payloads. Observation IDs are opaque and unique across all partitions.

Validation feedback is aggregate-only. The final held-out evaluator is not called during algorithm or parameter development. The final held-out split and gold mapping remain private to the evaluator process until the final frozen run.

The learner may receive raw validation and final-held-out texts for transductive prediction, but never their labels or family metadata. If implementation chooses a stricter non-transductive protocol, document it before execution and apply it consistently to all methods.

## 4. Dataset requirements

- Variable target-expression lengths: 1–5 Unicode code points.
- Include repeated true units across train contexts, overlapping units, and new combinations.
- Include high-frequency context fragments and cross-boundary substrings that are not target units.
- Include known expressions in unseen contexts.
- Include unseen target expressions that should trigger UNKNOWN.
- Include cases where a candidate occurs in both a known and an unknown context, so global substring presence alone cannot resolve the case.
- Ensure all partitions have disjoint generation/context families and observation IDs.
- Add canary fields to evaluator-only gold records and verify none appear in learner payloads, argv, or environment.
- Keep public payload schema minimal: schema version plus opaque observation ID and raw text.

## 5. Candidate and abstention hypotheses

The next candidate method must test, not assume, the following:

H1. Repeated occurrence alone is insufficient; candidate acceptance should require evidence that is stable across independent observations and not explained by common surrounding context.

H2. Boundary evidence must distinguish a reusable expression from a substring embedded inside a larger expression. Candidate overlap must be represented explicitly; do not greedily collapse it before scoring.

H3. Candidate confidence must be separated from candidate frequency. A high-frequency fragment can still be rejected when its evidence is dominated by cross-boundary/context occurrences.

H4. UNKNOWN is a per-observation decision, not merely an empty candidate list. The method must abstain when evidence is insufficient or conflicting, and must preserve the reason.

These are hypotheses for controlled testing, not preselected algorithm truths. Do not add hand-authored target strings, target boundaries, word lists, Chinese dictionaries, tokenizers, or pretrained language models to the learner.

## 6. Baselines

Run on validation and final held-out under identical public-input constraints:

1. Empty predictor.
2. Frequency-substring baseline.
3. Fixed-length baseline.
4. Greedy longest-match baseline.
5. SEGMENTATION-01 candidate discovery 01 with its original frozen parameters, as a historical comparator only.
6. SEGMENTATION-02 candidate method.

No baseline may receive gold labels. Parameters for tunable methods are selected using validation only and frozen before final held-out evaluation.

## 7. Metrics

Report separately:

- exact-span precision, recall, F1;
- character-boundary precision, recall, F1;
- false-positive spans overall and on unseen-expression cases;
- known-expression case coverage and false-abstention rate;
- UNKNOWN precision, recall, F1, and per-case confusion counts;
- candidate count, overlap count, and rejected-candidate reason counts;
- train/validation/final family and ID overlap;
- canary hits and hidden-field exposure;
- deterministic replay / checkpoint consistency if checkpointing is introduced;
- runtime and peak memory.

Do not collapse segmentation quality and UNKNOWN quality into one score. Report validation and final-held-out results separately.

## 8. Freeze and decision rules

- First freeze the generator, evaluator, payload schema, metrics, and baselines.
- Verify the three-way split and leakage probes before implementing a learner.
- Implement candidate method and parameter search using train + validation only.
- Record every tested parameter set and failed hypothesis append-only.
- Freeze source commit and parameters before the final-held-out run.
- Run final held-out exactly once for the preregistered candidate. If a defect invalidates the run, preserve it and create a dated, justified new evaluation version; do not silently rerun until a favorable result appears.
- A candidate method is not accepted merely for beating an empty baseline. It must be compared with the strongest baseline on exact spans, boundaries, unseen false positives, and UNKNOWN behavior.

## 9. Security and interpretation limits

Evaluator process separation is not an OS sandbox. Same-UID hostile code may still inspect or interfere with processes through operating-system facilities. The experiment validates protocol boundaries against accidental leakage and tested probes, not protection against a fully malicious same-user process.

A synthetic fixture can test a narrow algorithmic hypothesis. Even a successful result does not establish natural-language understanding, semantic grounding, generalization to arbitrary articles, or autonomous cognition.

## 10. Required archive

Preserve generator version, hidden-evaluator version, exact source SHA, parameter search history, raw aggregate outputs, CI run IDs, all failures, and final decision. Failed, negative, invalid, and inconclusive runs are permanent records.
