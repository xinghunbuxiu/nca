# COGNITION-FOUNDATION-08 — Evidence-driven candidate revision

## Research question

Can new test observations revise candidate status while preserving every prior revision, the exact candidate/model version, and both supporting and challenging evidence?

## Implementation

- `nca/candidate_revision.py` introduces immutable candidate identity (`candidate_id`, `model_version`, `scope`), immutable evidence events, and an append-only revision chain.
- A prediction match appends SUPPORTS; a mismatch appends CHALLENGES.
- Derived status is local to the accumulated events: CANDIDATE, SUPPORTED, CHALLENGED, or CONFLICTED.
- A candidate with both support and challenge evidence becomes CONFLICTED; no evidence is deleted and no earlier revision is rewritten.
- Event IDs are idempotent for exact retries and reject conflicting reuse.
- Snapshots preserve candidate identity and raw Observation records; restore deterministically replays events.
- Each candidate's model version and scope are fixed at registration. A changed model must be registered as a distinct candidate identity/version.

## Controlled experiment

The learner induces two competing rules from 1→B, 2→A, 4→A: modulo-2 and threshold-1. Two held-out outcomes are appended to both candidates. The fixture intentionally supplies opposing outcomes across probes so both candidates accumulate support and challenge evidence. The expected final status is CONFLICTED for both, with the full three-revision chain retained per candidate.

This is an event-lifecycle test, not a claim that either rule is true or that the evaluator represents a real-world task.

## Acceptance tests

- support followed by challenge preserves both revisions;
- challenge followed by support also produces CONFLICTED;
- exact event retry is idempotent; conflicting event ID reuse is rejected;
- unknown candidate references are rejected;
- candidate identity/version cannot be silently replaced;
- snapshot restore reproduces the same event log and revision chain;
- malformed snapshot fields are rejected.

## Limits

- The evaluator supplies observed outcomes; no environment discovery or autonomous test generation is added here.
- SUPPORTS/CHALLENGES means only that one declared prediction matched or failed to match one recorded outcome.
- Status is not truth, confidence, VERIFIED, or a universal judgment.
- No probabilistic noise model, causal inference, model-weight update, open-domain learning, or natural-language understanding is established.
- The current ledger is an in-memory prototype; durable distributed storage, concurrent writers, signatures, and tamper resistance are not implemented.
