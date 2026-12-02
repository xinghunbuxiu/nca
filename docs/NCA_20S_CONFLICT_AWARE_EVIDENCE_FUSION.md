# NCA-2.0s — Conflict-aware evidence fusion

## Question

Can geometry, structured attributes, and declared lineage be combined conservatively without majority voting, while making channel disagreement, missingness, provenance uncertainty, and non-identifiability explicit?

## Protocol

- Eleven synthetic scenarios × eight seeds (141–148) = 88 cases.
- Geometry and attribute comparators are reused from NCA-2.0q; field-level declared lineage is reused from NCA-2.0r.
- Fusion requires complete declared lineage and agreement between geometry and attribute candidate statuses.
- If geometry and attributes disagree, return EVIDENCE_CONFLICT.
- If lineage is incomplete/unknown/conflicting, return the corresponding UNKNOWN status. If geometry or attributes are undecided, retain UNKNOWN_INCOMPLETE_CROSS_CHANNEL or UNKNOWN_INSUFFICIENT.
- Hidden semantic labels and evaluator-only actual actor IDs are read only after decisions.
- No production module changes and no automatic merge.

## Scenarios

1. Geometry and attributes agree on same candidate.
2. Geometry and attributes agree on different candidate.
3. Geometry and attributes disagree.
4. Geometry lies in its undecided interval.
5. Attribute lineage is unknown.
6. Attribute sources conflict.
7. Attribute fields are missing.
8. Multiple publishers copy one source.
9. Two declared roots belong to two evaluator-defined actors.
10. Two declared roots belong to one evaluator-defined actor, with different hidden group labels.
11. Distinct hidden groups collide on identical attributes and close geometry.

## Fusion semantics

CONSENSUS_SAME_CANDIDATE and CONSENSUS_DIFFERENT_CANDIDATE are proposals only. They are not confirmed identities. EVIDENCE_CONFLICT means the channels disagree and no vote is taken. UNKNOWN states are not treated as negative evidence. Declared origin diversity is not a trust or independence score.

The independent-root and spoofed-source-ID controls intentionally provide the same observable declarations but different evaluator-only actor/label metadata. The decision process must produce the same output for both; this exposes a hard information boundary, not a defect that can be repaired by tuning.

## Limits

All data are synthetic. Geometry and attributes are not statistically independent by default. The experiment does not prove source truth, real-world independence, semantic understanding, or general identity resolution. No production integration is authorized.

## Run

python -m unittest tests.test_conflict_aware_evidence_fusion -v

python -m experiments.evaluate_conflict_aware_evidence_fusion


## Exact-head results

- Exact implementation HEAD: 62c4a9ed41a810422e27b62c2098b5527a1dcdb2.
- Push CI Run #46851794864 and PR CI Run #46851817204 both passed on that exact SHA. Full suite: 337 tests; focused NCA-2.0s suite: 9 tests; evaluator assertions: 9/9 passed.
- Push artifact #15589237169 and PR artifact #15589151834 were downloaded and parsed; both reported 88 cases and identical status counts.
- Fusion status counts: CONSENSUS_SAME_CANDIDATE 40, CONSENSUS_DIFFERENT_CANDIDATE 8, EVIDENCE_CONFLICT 8, UNKNOWN_CONFLICT 8, UNKNOWN_INCOMPLETE_CROSS_CHANNEL 8, UNKNOWN_INSUFFICIENT 8, UNKNOWN_PROVENANCE 8.
- Candidate coverage: 48/88 = 54.5%. Accuracy among issued candidates: 32/48 = 66.7%. There were 16 false SAME candidates and zero false DIFFERENT candidates.
- Geometry/attribute disagreement abstained in 8/8 cases. Unknown lineage, conflicting source values, missing fields, and undecided geometry each produced their own UNKNOWN state in 8/8 cases.
- The attribute-collision and spoofed-source-ID controls each produced 8/8 false SAME candidates. In particular, the independent-root and spoofed-root controls had identical observable declarations but different hidden actor/label realities; the fusion output was identical, as it must be.
- Production modules unchanged. A consensus is only a candidate, not identity proof. These results do not justify production integration.
