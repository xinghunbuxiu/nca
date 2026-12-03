# NCA-2.0z-HISTORICAL-BOUNDARY-16 — historical answer boundary tampering

## Research question

Can snapshot restoration detect a historical interaction whose evidence boundary has been maliciously moved forward, so that later conflicting evidence is incorrectly treated as available to an earlier answer?

## Method

- Record the direct observation “树需要水。”.
- Ask “树需要水吗？” and preserve the resulting historical DIRECT interaction.
- Add contradictory direct evidence “树不需要水。”; a new query must report CONFLICT.
- Tamper with the earlier interaction's lifecycle-event boundary so it points beyond the contradictory observation.
- Attempt snapshot restoration and require rejection because recomputation at the forged boundary no longer matches the stored historical answer.

## Exact code/test revision

- Commit: `d686981db14367623880fc9e106054ab80992d79`
- Test: `test_restore_rejects_historical_answer_boundary_moved_past_conflict`
- Push CI #47137772727: success, 85/85 steps.
- PR CI #47137792878: success, 85/85 steps.
- Both workflows tested the exact same commit SHA.

## Result

The unmodified historical interaction is tied to the evidence state at its recorded boundary. Moving that boundary past later contradictory evidence causes restore-time historical answer recomputation to disagree with the stored DIRECT result; restore rejects the tampered snapshot. The later query correctly observes CONFLICT.

## Bounded conclusion

This deterministic test validates one adversarial boundary-tampering case in the isolated NCA-2.0z lifecycle cognitive-cycle candidate. It does not prove tamper-proof storage, authenticated authorship, trusted time, external anchoring, source truth, distributed consistency, or general cognition. The test does not change inference rules or the legacy `CognitiveCycle`.

## Reproduction

Run the focused test module `tests/test_lifecycle_cognitive_cycle.py` and the repository's full CI workflow at the exact commit above.

## Research record policy

This successful result is retained as a permanent experiment. Any later counterexample or limitation must be added as a linked amendment/new experiment; do not rewrite this record.
