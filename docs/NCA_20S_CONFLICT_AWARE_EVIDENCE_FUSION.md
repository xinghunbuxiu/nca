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
