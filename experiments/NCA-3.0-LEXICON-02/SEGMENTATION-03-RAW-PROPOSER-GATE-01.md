# SEGMENTATION-03 Raw-Text Candidate Proposer — Validation Gate 01

Date: 2026-12-05  
Status: IMPLEMENTED / CI RESULT UNVERIFIED  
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

The workflow has been updated to register the proposer tests and validation runner. During review, the first discovery test fixture was corrected to provide the minimum left-context diversity required by the declared algorithm; the subprocess integration fixture received the same correction. The GitHub workflow lookup has not yet returned the dedicated SEGMENTATION workflow run, so no test count or PASS status is claimed. This gate remains CI_UNVERIFIED until a matching Actions run is observed.

## Data boundary

- Learner input: training observation IDs and raw text only.
- Validation: used by the trusted evaluator for candidate inventory scoring only.
- Final-heldout: SEALED_NOT_EVALUATED.
- No hidden target spans, gold labels, concept IDs, or target vocabulary are passed to the proposer.

## Next decision

First obtain a matching CI run and inspect its logs. If it passes, run the proposer validation and compare its validation inventory precision/recall/F1 against the frozen baseline. Do not tune on final-heldout. If it fails, preserve the failure report and correct the smallest cause.
