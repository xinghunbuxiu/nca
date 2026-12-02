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


## Exact-head validation results

- Exact validated HEAD: 53be721b66da16de159b7ee3e4c4ce7f42581a63.
- Push CI #46853052947 and PR CI #46853084990 both passed on that exact SHA; each completed 73/73 workflow steps.
- Full unit suite: 345 tests. NCA-2.0t focused suite: 8 tests.
- Exhaustive matrix: 48/48 combinations matched the independent specification (zero mismatches).
- Seeded fuzz: 1,000/1,000 cases preserved both candidate invariants.
- Push artifact #15589847386 and PR artifact #15590248463 were downloaded, parsed, and found byte-equivalent at JSON semantic level; summaries and assertions match.
- Output counts across the 48 combinations: 1 CONSENSUS_SAME_CANDIDATE, 1 CONSENSUS_DIFFERENT_CANDIDATE, 2 EVIDENCE_CONFLICT, 15 UNKNOWN_CONFLICT, 15 UNKNOWN_INSUFFICIENT, 12 UNKNOWN_PROVENANCE, 2 UNKNOWN_INCOMPLETE_CROSS_CHANNEL.
- All 8 evaluator assertions passed. Production fusion and learning modules unchanged.

### Interpretation

This is strong evidence that the current finite fusion state machine follows its written policy for the enumerated statuses. It is not evidence that upstream geometry, attributes, or declared lineage are truthful, independent, or semantically valid. It does not solve NCA-2.0s false SAME candidates under observational collisions/spoofed IDs, and does not authorize production identity decisions.
