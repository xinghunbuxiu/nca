# NCA-2.0z-KEY-REGISTRY-CHRONOLOGY-05 — temporal metadata and trust-cutoff precedence

Date: 2026-12-03

## Research question

Does the public-key registry reject impossible key-status timelines, and when a key has both a revocation date and a compromise date, does historical verification report the earliest event that ended trust?

## Hypotheses under test

1. A key's `revoked_at` or `compromised_from` date must not precede `active_from`.
2. If a signature predates both revocation and compromise, the historical status should reflect the earliest trust-ending event. For example, revocation on 2026-06-01 followed by compromise on 2026-08-01 should report `VALID_PRE_REVOCATION`, not hide the earlier revocation behind the later compromise label.
3. Signatures issued between the two dates should be rejected according to the first effective terminal event; signatures after compromise should be rejected as compromised.

## Test commit

- Test-only probe commit: `3f8692f1e0b9b59eb2cd9c5a0e01e5aaf58c6d80`.
- Tests added:
  - `test_key_revocation_cannot_precede_activation`
  - `test_key_compromise_cannot_precede_activation`
  - `test_earliest_trust_ending_event_controls_historical_status`
- These are deliberate adversarial probes. Exact-SHA Push and PR CI results must be recorded here after completion. Do not claim this experiment passed until both complete.

## Scope and limits

This is a registry-metadata consistency experiment. It does not prove that the dates are trustworthy, that a key was actually compromised on the recorded date, or that registry governance and private-key custody are secure. A date string in a registry is still an assertion by the registry operator.

## Follow-up

If the tests expose gaps, preserve the failed run and classify each issue separately (metadata validation defect vs status-classification defect), then add the smallest correction and rerun the complete CI on the exact corrected commit.
