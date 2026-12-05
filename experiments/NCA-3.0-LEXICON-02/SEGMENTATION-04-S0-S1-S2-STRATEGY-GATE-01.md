# SEGMENTATION-04 S0/S1/S2 strategy implementation gate

Date: 2026-12-05
Status: IMPLEMENTED — PR CI verified

## Implemented

Added `nca/segmentation04_strategies.py` with three public-input-only strategies:
- S0 emits abstention for every case.
- S1 consumes exact-occurrence YES/NO/UNSURE responses. It selects a complete segmentation only when exactly one evidence-grounded tiling remains fully supported; multiple tilings remain UNKNOWN.
- S2 enumerates only complete tilings made from registered public candidate occurrences and asks for an explicit listed alternative. It abstains when no complete tiling exists and rejects unlisted responses.

The strategy code does not import or inspect the hidden evaluator records. Responses are injected as inputs; no synthetic teacher or autonomous answer generation is implemented in this gate.

## Test coverage

The added tests cover:
- S0 all-abstain behavior;
- complete-tiling enumeration and explicit gap detection;
- S1 unique selection, ambiguity preservation, and UNSURE handling;
- S2 listed-alternative validation and incomplete-inventory abstention;
- same-surface context isolation;
- rejection of candidate surface/span mismatch.

## Important limitation

This is a strategy decision-layer unit gate, not yet a fair S0/S1/S2 performance comparison. The test response maps are controlled inputs, not a natural teacher. There is not yet an isolated synthetic response oracle or an aggregate three-strategy score report. No winner is selected. Final-heldout remains sealed.

## CI

Workflow update adds the strategy tests to the existing SEGMENTATION-02/03/04 validation gate. Exact run ID and conclusion must be added only after GitHub Actions reports completion.


## Verified CI

- PR workflow [47513007634](https://github.com/xinghunbuxiu/nca/actions/runs/47513007634), job `145652324022`: SUCCESS.
- **147/147 tests passed**, including 9 new SEGMENTATION-04 strategy tests; all workflow steps completed successfully.
- This run tested code at commit `cfc444b501379c1021f5c77963e24bf84f4a4922`; subsequent change was documentation-only.
- No S0/S1/S2 strategy outcome comparison was run. No winner is declared. Final-heldout remains sealed.
