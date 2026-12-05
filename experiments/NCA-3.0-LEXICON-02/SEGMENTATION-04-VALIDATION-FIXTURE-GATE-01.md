# SEGMENTATION-04 Validation Fixture Gate 01

Date: 2026-12-05
Status: PASS (corrected validation fixture and process-isolated evaluator)

## Purpose

Create a validation-only controlled fixture before comparing S0 (no inquiry), S1 (binary inquiry), and S2 (contrastive inquiry). This gate does not evaluate the NCA learner.

## Public learner payload

Five cases expose only opaque case/context IDs, raw text, candidate occurrence spans, surface strings, and occurrence-local evidence IDs:
1. Two competing segmentation alternatives that are both accepted, preserving genuine ambiguity.
2. Same raw surface `山海风` treated as one expression in one context.
3. The same surface crosses a segmentation boundary in another context.
4. An incomplete candidate inventory with an uncovered character interval; no registered complete tiling exists.
5. One unique complete segmentation.

Hidden accepted alternatives, inventory completeness, and scenario labels are held in evaluator-only records. Public payload schema tests assert those fields are absent.

## Conservative baseline

The all-abstain baseline on validation:
- cases: 5
- complete-inventory cases: 4
- incomplete-inventory cases: 1
- correct decisions: 1/5 (0.20)
- correct abstention on incomplete inventory: 1/1
- abstentions on complete inventory: 4/4
- coverage on complete inventory: 0.0
- false certainty: 0

This baseline shows why abstention alone is not problem solving: it avoids false certainty on the incomplete case but solves none of the complete cases.

## Process boundary

The evaluator is being moved into a separate worker process. Hidden labels are sent through a dedicated inherited pipe; predictions are sent on stdin; only aggregate metrics are returned. This is process separation, not an OS sandbox against hostile code running under the same account.

## CI

Initial in-process fixture gate: [run 47511777989](https://github.com/xinghunbuxiu/nca/actions/runs/47511777989), job `145648475703`: SUCCESS, **137/137 tests passed**, all 19 workflow steps succeeded.

The isolated evaluator revision passed in [run 47511894219](https://github.com/xinghunbuxiu/nca/actions/runs/47511894219), **138/138 tests**. A later fixture review caught and corrected the full-span candidate defect. The corrected exact-HEAD run [47511965900](https://github.com/xinghunbuxiu/nca/actions/runs/47511965900), job `145649078829`, also passed **138/138 tests** with all 19 workflow steps successful. Its runner confirmed the actual uncovered gap, correct abstention on the incomplete case, and aggregate-only isolated evaluation.

## Limitations

- All scenarios are hand-authored synthetic validation cases.
- No natural teacher response, autonomous segmentation learner, or real-world lexical understanding is evaluated.
- The fixture only tests whether the current registered inventory supports a complete tiling. A complete tiling does not prove that no undiscovered expression exists.
- Final-heldout data has not been opened or evaluated.
