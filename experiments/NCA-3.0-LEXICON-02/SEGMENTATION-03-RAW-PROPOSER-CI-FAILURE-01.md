# SEGMENTATION-03 Raw-Text Proposer — CI Failure 01

Date: 2026-12-05  
Classification: preserved test-fixture failure; not an algorithm benchmark failure.

## Failed run

- Workflow: NCA 3.0 SEGMENTATION-02 three-way data gate
- Run: [47489650352](https://github.com/xinghunbuxiu/nca/actions/runs/47489650352)
- Job: 145579220201
- Tested commit: `ab16db5dfa3ace0266b44736ff0d224e3190f420`
- Result: 71/72 tests passed; one assertion failed in `test_raw_text_proposer_runs_through_process_contract`.

## Failure

The test expected the candidate surface `山海风`, but the proposer returned only `山` and `海`.

The test observations all began with `山海风`, so the left-context diversity of that substring was 1. The proposer default requires left-context diversity >= 2. The implementation therefore behaved consistently with its declared threshold; the test fixture did not satisfy the condition it intended to exercise.

## Correction

The test input was changed to provide three distinct left contexts:

- `我看山海风来到海边`
- `听说山海风吹过山谷`
- `远处山海风记录远方`

The correction changed only test data, not proposer thresholds or algorithm code.

- Correction commit: [02741f7569c7bd8e1ebcaaadd2187d89b429ca8f](https://github.com/xinghunbuxiu/nca/commit/02741f7569c7bd8e1ebcaaadd2187d89b429ca8f)
- Corrected workflow run: [47489653765](https://github.com/xinghunbuxiu/nca/actions/runs/47489653765)
- Corrected job: 145579230733
- Result: 72/72 tests passed; validation-only proposer runner completed.

## Interpretation

This is a test-fixture design failure, not evidence that the proposer algorithm failed its own configured threshold. It remains part of the experiment history and must not be deleted or rewritten as a successful first attempt.

No final-heldout data was evaluated. No claim of word segmentation, lexical meaning acquisition, semantic understanding, or autonomous cognitive learning follows from either run.
