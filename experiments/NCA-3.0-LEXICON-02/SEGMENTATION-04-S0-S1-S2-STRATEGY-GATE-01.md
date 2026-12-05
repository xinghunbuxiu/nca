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


## Follow-up: isolated oracle and three-way comparison completed

The earlier statement that no oracle/comparison existed describes the state at that earlier commit and is superseded by the follow-up record; it is retained as history.

- Isolated synthetic oracle and coordinator were added.
- The first run exposed a span list/tuple comparison defect. Its original output and CI IDs are preserved in SEGMENTATION-04-SYNTHETIC-ORACLE-FAILURE-01.md.
- After correction, Push [47514952713](https://github.com/xinghunbuxiu/nca/actions/runs/47514952713), job 145658305459, and PR [47514956619](https://github.com/xinghunbuxiu/nca/actions/runs/47514956619), job 145658317328, both passed **151/151 tests**.
- Corrected controlled results: S0 1/5 correct; S1 4/5; S2 4/5. S1 used 15 inquiries (23.774 response-capacity bits); S2 used 4 (7.585 bits). Both had 75% complete-case coverage and zero false certainty.
- This is still a five-case deterministic synthetic-oracle protocol gate. No winner is declared, no posterior/realized information gain is claimed, and final-heldout remains sealed.
- Full result: SEGMENTATION-04-S0-S1-S2-SYNTHETIC-ORACLE-GATE-01.md.
