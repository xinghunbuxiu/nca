# SEGMENTATION-04 S0/S1/S2 Synthetic Oracle Comparison Gate 01

Date: 2026-12-05
Exact code/test HEAD: `8a7f1bba6fc0d3014a35f4b978bf2981b75f6a6d`
Status: VALIDATION GATE PASSED — controlled five-case comparison only

## Research question

On the same five validation cases, can evidence-grounded S1/S2 inquiry produce correct local segmentation decisions while preserving ambiguity and abstaining on incomplete candidate inventory?

This is a protocol and orchestration test with a deterministic synthetic oracle. It is not a natural teacher study, a language-learning evaluation, or evidence of autonomous understanding.

## Implementation

- Public strategies: `nca/segmentation04_strategies.py`
- Isolated synthetic oracle worker/adapter: `nca/segmentation04_oracle_worker.py`, `nca/segmentation04_oracle_process.py`
- Private aggregate evaluator: `nca/segmentation04_evaluator_worker.py`, `nca/segmentation04_process.py`
- Runner: `experiments/run_segmentation04_s0_s1_s2.py`
- Regression tests: `tests/test_segmentation04_oracle.py`

The oracle receives only committed inquiry requests and private fixture labels through a dedicated inherited pipe. It returns response messages only. The strategy receives only public cases and those response messages. The evaluator separately receives predictions and private labels and emits aggregate metrics only. These are process boundaries, not OS sandboxes against hostile same-user code.

## Exact-head CI

- Push workflow [47514952713](https://github.com/xinghunbuxiu/nca/actions/runs/47514952713), job `145658305459`: SUCCESS, 151/151 tests.
- PR workflow [47514956619](https://github.com/xinghunbuxiu/nca/actions/runs/47514956619), job `145658317328`: SUCCESS, 151/151 tests.
- Both workflows executed the S0/S1/S2 synthetic-oracle comparison step successfully.

## Aggregate results

All three strategies were evaluated on the same five validation cases (four complete candidate inventories and one deliberately incomplete inventory).

| Strategy | Correct decisions | Accuracy, all 5 | Complete-case coverage | False certainty | Inquiries | Response-option capacity |
|---|---:|---:|---:|---:|---:|---:|
| S0 no inquiry | 1/5 | 20% | 0/4 (0%) | 0 | 0 | 0 bits |
| S1 binary occurrence inquiry | 4/5 | 80% | 3/4 (75%) | 0 | 15 | 23.774 bits |
| S2 contrastive segmentation inquiry | 4/5 | 80% | 3/4 (75%) | 0 | 4 | 7.585 bits |

Additional observations:
- S1 oracle responses: 9 YES, 4 NO, 2 UNSURE.
- S2 oracle responses: 3 listed alternatives selected, 1 UNSURE; the incomplete-inventory case received no question because no complete public tiling existed.
- Both S1 and S2 abstained on the genuinely ambiguous case with two accepted segmentations.
- Both preserved the incomplete-inventory abstention; neither emitted a false segmentation.
- Both produced the same aggregate decision quality in this fixture. S2 used fewer inquiries and had lower offered response-option capacity in this particular construction.

## Interpretation boundaries

1. This does not establish S2 superiority. Five controlled cases are insufficient to select a winner; no winner is declared.
2. Response-option capacity is not realized information gain. Neither strategy has a defensible posterior distribution in this experiment, so entropy reduction is unavailable and is not fabricated.
3. The oracle is derived from hidden labels and returns deterministic idealized answers. This measures protocol behavior under an idealized response source, not the quality, ambiguity, noise, or reliability of human teaching.
4. The fixture's multiple-valid case intentionally preserves ambiguity; the incomplete case tests explicit candidate gaps. A complete registered tiling does not prove the inventory is exhaustive.
5. S1's 15 candidate-local questions and S2's 4 contrastive questions have different question semantics and answer capacities; raw question count alone is not a fair information comparison.
6. No natural-language understanding, autonomous lexical acquisition, semantic grounding, or generalization is established.
7. Final-heldout was not accessed.

## Failure history

The initial process/test pass produced an invalid S1 stream because hidden span lists were compared directly with candidate tuples. The defect and its original run IDs/results are permanently recorded in [SEGMENTATION-04-SYNTHETIC-ORACLE-FAILURE-01.md](SEGMENTATION-04-SYNTHETIC-ORACLE-FAILURE-01.md). The correction normalizes span pairs and adds regression assertions that accepted exact occurrences receive YES and rejected candidates receive NO. The failed result is not overwritten or counted as valid evidence.

## Next experiment

The next stage should not enlarge the fixture blindly or tune against final-heldout. First add response uncertainty/noise and an explicitly declared prior/posterior model, then test whether the strategies preserve calibrated uncertainty when answers are inconsistent, incomplete, or adversarial. Keep natural-teacher evaluation separate from synthetic-oracle protocol validation.
