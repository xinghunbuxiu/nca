# COGNITION-FOUNDATION-08 RESULT-01

- Exact documentation HEAD: `5c951757eecb6c2afeb62ca046b6dd332e42e75f`.
- Dedicated Push workflow run: `47314939262` — completed success.
- Dedicated PR workflow run: `47314947323` — completed success.
- Both runs executed all 8 focused unit tests and the end-to-end experiment runner successfully.
- PR #42 remains Draft/open/unmerged.

## Controlled setup

Training observations:
- 1 → B
- 2 → A
- 4 → A

The bounded learner generates two competing rules:
- modulo-2
- threshold-1

Two held-out probes are supplied by the controlled evaluator:
- input 3 → B
- input 5 → A

For each probe, both candidates receive an immutable evidence event containing the raw Observation, test ID, declared prediction, and observed outcome.

## Observed result

- Candidate count: 2.
- Revision chain length: 3 per candidate (initial revision + two appended events).
- Each candidate receives one SUPPORTS and one CHALLENGES event.
- Both final statuses: CONFLICTED.
- Total evidence events: 4.
- Snapshot restore deterministically reproduces the same event log and revision chains.
- No winner is selected.

The two held-out labels are a deliberately constructed conflict fixture, not a natural dataset or a truth oracle. The test establishes event/revision behavior only.

## CI status boundary

The dedicated FOUNDATION-08 Push and PR workflows both passed on the exact HEAD above. Related NCA-3.0 focused workflows on that HEAD also passed. The full repository NCA CI PR run `47314947225` was still in progress when this result was written; it must not be described as passed until it completes.

## Interpretation and limits

This stage demonstrates that candidate state can change through appended evidence while old revisions and raw observations remain available. CONFLICTED means mixed prediction agreement in the recorded test set; it does not mean the candidate is false, and SUPPORTED/CHALLENGED do not mean truth/falsehood.

No confidence probability, autonomous truth discovery, neural weight update, distributed persistence, tamper resistance, open-domain generalization, or natural-language learning is established.
