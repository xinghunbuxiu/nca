# NCA-2.0t — Exhaustive fusion state-machine validation

## Question

Does the NCA-2.0s fusion function implement its written decision policy for every combination of geometry, attribute, and lineage statuses, including abstention and conflict precedence?

## Protocol

- Exhaust all 3 geometry × 4 attribute × 4 lineage statuses = 48 combinations.
- Compare the implementation against a separately written decision-table specification.
- Run 1,000 deterministic seeded fuzz combinations and verify candidate invariants.
- Candidate output is valid only when lineage is COMPLETE_DECLARED_LINEAGE and geometry/attribute statuses are both decisive and equal.
- Unknown lineage, unknown attributes, and undecided geometry must never produce consensus.
- No production fusion or learning code changes.

## Invariants

1. No consensus without complete declared lineage.
2. No consensus without geometry/attribute agreement.
3. Channel disagreement with complete lineage is EVIDENCE_CONFLICT.
4. Unknown lineage remains its corresponding UNKNOWN state.
5. Unknown/conflicting/insufficient attributes are not votes.
6. Both consensus directions remain reachable.

## Limits

This validates the deterministic state machine, not whether geometry or attributes are truthful, independent, calibrated, or semantically meaningful. It cannot repair the false SAME candidates from NCA-2.0s non-identifiability controls. Passing this stage is not production authorization.

## Run

python -m unittest tests.test_fusion_state_machine_validation -v

python -m experiments.evaluate_fusion_state_machine_validation
