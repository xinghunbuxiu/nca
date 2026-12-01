# NCA-1.0: Incremental Rule Revision

## Research question

Can the single cognitive core revise a previously accepted rule when new
counterevidence arrives, while preserving the observations and an auditable
history of the change?

## Mechanism

`IncrementalRuleLearner` accepts one labeled `Example` at a time. It keeps
observations append-only, recomputes the bounded one-feature rules from NCA-0.9,
and compares the active rule set before and after each observation.

The event log records:
- `RULE_CONFIRMED`: a rule newly satisfies minimum support and precision;
- `RULE_WEAKENED`: an active rule's precision declines while it remains eligible;
- `RULE_STRENGTHENED`: an active rule's precision improves;
- `RULE_REVOKED`: an active rule falls below its configured eligibility threshold.

A later observation can make a weakened rule eligible again. The original
observations and prior events remain available; no past experience is silently
overwritten.

## Reproducible threshold example

With minimum support 2 and minimum precision 0.8:
1. Three `backbone -> animal` examples confirm the rule at precision 1.0.
2. One `backbone -> plant` counterexample changes precision to 3/4 = 0.75;
   the rule is revoked and no longer used for prediction.
3. A further `backbone -> animal` example changes precision to 4/5 = 0.8;
   the rule is confirmed again.

This demonstrates deterministic threshold-based revision, not that the system
has discovered biological truth. Labels and features remain externally supplied.

## Persistence

`snapshot()` exports a JSON-compatible record with a schema version,
thresholds, all observations, and the event log. `restore()` rejects unknown
schema versions and rebuilds the active rules from the stored observations.
The snapshot is a portable state representation; atomic disk writes, tamper
resistance, distributed synchronization, and schema migrations are not yet
implemented.

## Limits

This is still supervised, one-feature rule induction. It does not extract
features from raw language, learn multi-feature concepts, infer causality,
handle contradictory source reliability, or autonomously decide whether a
label is correct. A counterexample changes a rule's measured support; it does
not prove the counterexample is true. Thresholds are engineering parameters,
not calibrated confidence.

## Reproduce

Run `python -m unittest discover -s tests -v` with Python 3.11+.
