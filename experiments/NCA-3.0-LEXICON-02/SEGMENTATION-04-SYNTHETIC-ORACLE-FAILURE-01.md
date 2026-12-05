# SEGMENTATION-04 Synthetic Oracle Failure 01

Date: 2026-12-05
Status: FAILURE PRESERVED — oracle span comparison defect

## Detection

The first isolated synthetic-oracle S0/S1/S2 workflow completed successfully at the process/test level:
- Push workflow: [47514835998](https://github.com/xinghunbuxiu/nca/actions/runs/47514835998), job `145657958402`.
- PR workflow: [47514841271](https://github.com/xinghunbuxiu/nca/actions/runs/47514841271), job `145657973663`.
- Both reported 151/151 unit tests passed and executed the S0/S1/S2 comparison step.

However, inspection of the experiment output exposed a semantic defect not caught by those tests.

## Defect

The oracle worker compared a candidate span represented as a tuple against hidden accepted spans represented as JSON-decoded lists. Python list membership therefore returned false even for equal numeric boundaries.

Consequently, S1 returned:
- YES: 0
- NO: 13
- UNSURE: 2

This is inconsistent with the fixture's accepted segmentation alternatives. S1 consequently abstained on all five cases and reported 1/5 correct, identical to S0. The test suite had checked response shape and process isolation, but did not assert that known accepted occurrences receive YES.

## Classification

Implementation defect in the synthetic oracle's span normalization. The fixture and hidden labels were not changed. The successful CI result remains a valid record of test execution, but it is not evidence that the S1 oracle semantics were correct.

## Corrective action

Normalize hidden span pairs to tuples before membership comparison. Add a regression assertion requiring both YES and NO answers on complete cases and verifying that accepted exact occurrences receive YES. Re-run exact-head Push and PR CI and inspect raw experiment output.

## Bounded conclusion

No S0/S1/S2 performance conclusion may be drawn from this failed run. The S2 output was not implicated by this particular type mismatch, but the three-way comparison as a whole is invalidated because S1's response stream was wrong. Final-heldout remains sealed; no autonomous-learning claim is made.
