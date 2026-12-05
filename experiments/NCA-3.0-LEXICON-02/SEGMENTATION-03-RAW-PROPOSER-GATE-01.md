# SEGMENTATION-03 Raw-Text Candidate Proposer — Validation Gate 01

Date: 2026-12-05  
Status: IMPLEMENTED / VALIDATION CI PASSED  
Classification: statistical substring candidate generation; not semantic learning.

## Implementation

- `nca/segmentation03_candidate_proposer.py` enumerates raw substrings (default length 1–5 Unicode code points), counts occurrences and distinct observations, and measures one-code-point left/right context diversity.
- Candidates are ranked by a transparent recurrence/context heuristic. The score is not a probability or lexical confidence.
- Overlapping and nested candidates are retained. No single segmentation is forced.
- Every candidate occurrence carries a stable evidence ID. The proposal binds to the exact public corpus with SHA-256 input digest.
- `nca/segmentation03_candidate_proposer_worker.py` exposes the proposer as a subprocess JSON worker.
- `tests/test_segmentation03_candidate_proposer.py` covers recurrence discovery, overlap retention, deterministic output, abstention when evidence is insufficient, and proposal validation.
- `tests/test_segmentation03_learner_process.py` now also exercises the proposer through the isolated process contract.
- `experiments/run_segmentation03_proposer_validation.py` runs the learner on training observations and scores only candidate-type inventory on validation. It never opens final-heldout.

## Important distinction

The proposer does not learn word meanings, syntax, concepts, or causal structure. It finds recurrent character substrings under fixed statistical thresholds. It is a first executable proposer to test the contract, not an autonomous cognitive learner.

## CI

The first matching run failed because the subprocess integration fixture had only one distinct left context for `山海风`, while the proposer requires at least two. The failure is preserved in `SEGMENTATION-03-RAW-PROPOSER-CI-FAILURE-01.md`. The correction changed only the test observations to provide three distinct left contexts; no algorithm threshold was changed.

- Failed run: [47489650352](https://github.com/xinghunbuxiu/nca/actions/runs/47489650352), job 145579220201, commit `ab16db5dfa3ace0266b44736ff0d224e3190f420`; 71/72 tests passed.
- Corrected run: [47489653765](https://github.com/xinghunbuxiu/nca/actions/runs/47489653765), job 145579230733, correction commit `02741f7569c7bd8e1ebcaaadd2187d89b429ca8f`; 72/72 tests passed and the validation runner completed.

The corrected train-only proposer generated 14 candidate surface types, 165 occurrence records, and 165 evidence records. On validation inventory: 8 TP, 6 FP, 0 FN; precision 0.571, recall 1.000, F1 0.727. This is exactly the same inventory score as the frozen candidate-discovery-01 inventory baseline (14 candidates; 8/6/0), so this new executable path has not improved candidate inventory quality. It does verify that the raw-text proposer can execute through the learner process contract and produce a structurally valid proposal.

## Data boundary

- Learner input: training observation IDs and raw text only.
- Validation: used by the trusted evaluator for candidate inventory scoring only.
- Final-heldout: SEALED_NOT_EVALUATED.
- No hidden target spans, gold labels, concept IDs, or target vocabulary are passed to the proposer.

## Next decision

First obtain a matching CI run and inspect its logs. If it passes, run the proposer validation and compare its validation inventory precision/recall/F1 against the frozen baseline. Do not tune on final-heldout. If it fails, preserve the failure report and correct the smallest cause.


## Interpretation and next step

The proposer is now executable end-to-end, but its validation inventory score only ties the earlier frozen statistical candidate-discovery baseline. It still emits short fragments and context fragments, and inventory scoring does not evaluate whether a candidate is a valid unit at a particular occurrence. The next experiment must therefore evaluate occurrence-level evidence and ambiguity, not simply increase candidate recall or force one segmentation.

Final-heldout remains `SEALED_NOT_EVALUATED`. No semantic learning or autonomous cognitive learning is demonstrated.
