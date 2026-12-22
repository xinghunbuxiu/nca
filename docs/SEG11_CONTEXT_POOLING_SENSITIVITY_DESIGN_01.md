# SEG-11 Context Pooling Sensitivity — Design 01

## Question
Does pooling observations from different contexts change which substring hypotheses pass recurrence and boundary-context thresholds?

## Method
Run the same frozen raw-text proposer once on the pooled observation mapping and once independently per context. Use identical thresholds and a non-binding candidate cap. Compare exact candidate surfaces and retain occurrence-level context profiles.

## Interpretation rules
- POOLED_ONLY means thresholds are satisfied only after contexts are pooled. It does not establish cross-context linguistic transfer.
- A candidate absent from a local inventory is not a negative label.
- A locally qualifying candidate must remain in the pooled inventory under this uncapped monotone configuration.
- Candidate overlap is retained; no winner, merge, or segmentation path is selected.
- Context is metadata external to the proposer; the proposer still sees only observation IDs and raw text.

## Claim boundary
Candidate-discovery sensitivity only, not wordhood, semantic identity, segmentation accuracy, or generalization. The fixture is project-authored synthetic data only.
