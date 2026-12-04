# LEARNING-CYCLE-02 — RESULT-02

Status: focused implementation validation passed; full NCA CI was still running when this record was created.

## Exact tested implementation

- Commit: `7a2f05468e3e67bc2fa3862515718171f7c354f1`
- Dedicated Push workflow: `47337025265` — success (5/5 unit tests; experiment 7/7 assertions).
- Dedicated PR workflow: `47337034152` — success.
- Full NCA PR workflow: `47337034044` — in progress at this record; no failures reported in the observed steps.

## Experiment observations

- The session executed one probe and paused.
- The checkpoint was restored with the environment callback explicitly re-supplied.
- The restored session completed all three unique probes.
- The final candidate ledger exactly matched an uninterrupted control run.
- Six revision events were retained; no winner or truth-verification claim was made.

## Failure history

The earlier focused run `47336717047` failed because of two incorrect test expectations. Both failures are preserved in `CI-FAILURE-01.md`; corrected assertions pass in the exact tested implementation above.

## Limits

Checkpoint data is JSON-compatible and validated, but is not signed or tamper-proof. There is no distributed persistence or consensus. Environment callbacks are external and not serialized. A crash after an external callback returns but before the next checkpoint may cause that external probe to be repeated after restoring an older checkpoint; exactly-once external side effects are not guaranteed.
