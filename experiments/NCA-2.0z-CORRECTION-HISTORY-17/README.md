# NCA-2.0z-CORRECTION-HISTORY-17 — correction preserves historical answers

## Research question

When an evidence record is explicitly corrected, does the system preserve the answer and evidence identity recorded before correction, while ensuring that new questions use only the replacement evidence?

## Method

1. Observe “树属于动物。” from source-A.
2. Ask “树属于动物吗？” and require a DIRECT answer supported by the original evidence ID.
3. Correct that evidence to “树属于植物。” from source-B, with reason “taxonomy correction”.
4. Ask the old question and require UNKNOWN.
5. Ask the corrected question and require DIRECT, supported only by the replacement evidence ID.
6. Snapshot and restore; require byte-structure-equivalent snapshot state, historical statuses DIRECT/UNKNOWN/DIRECT, and preservation of old/new evidence IDs in their respective historical proofs.

## Exact code/test revision

- Commit: `1ea67ab80dfdc2916e3a7eebe7dfb4f4d34c98d5`
- Test: `test_correction_preserves_historical_answer_and_rebinds_new_answer`
- Push CI #47255339027: success.
- PR CI #47255347082: success.
- Both workflows validated the exact same commit SHA.

## Result

The corrected test passed in both Push and PR CI. The old question became UNKNOWN after correction; the new question returned DIRECT and cited only the replacement evidence ID. After snapshot restoration, the original historical DIRECT answer still cited the original evidence ID, and the new DIRECT answer still cited only the replacement evidence ID. The intervening UNKNOWN answer was also retained.

## Bounded conclusion

This verifies one deterministic correction/history scenario in the isolated NCA-2.0z lifecycle cognitive-cycle candidate. It does not establish autonomous fact correction, truth discovery, general language understanding, causal reasoning, neural foundation-model capability, tamper-proof storage, or readiness for large-scale training. The legacy `CognitiveCycle` and inference rules were not changed by this experiment.

## Reproduction

Run `tests/test_lifecycle_cognitive_cycle.py` and the repository Push/PR CI workflows at the exact commit above.

## Research record policy

This result is retained as an immutable experiment record. Any later counterexample, implementation change, or limitation must be appended as a linked amendment or a new experiment; do not rewrite this record.
