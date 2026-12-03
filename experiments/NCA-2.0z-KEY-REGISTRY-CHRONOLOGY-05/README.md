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


## Preserved initial failures and diagnosis

- Test commit `3f8692f1e0b9b59eb2cd9c5a0e01e5aaf58c6d80`: Push CI #47023707890 and PR CI #47023714730 failed after 434 tests with three failures.
- The two chronology tests exposed real metadata-validation gaps: `PublicKeyRecord` accepted `revoked_at` and `compromised_from` earlier than `active_from`.
- The precedence test exposed a real classification defect: when revocation (2026-06-01) preceded compromise (2026-08-01), the verifier reported `VALID_PRE_COMPROMISE` rather than the earliest cutoff `VALID_PRE_REVOCATION`.
- The archive-only commit `6e9d5219aae94b773c808e8ddc8e2fd15c8b6a10` also triggered Push CI #47023726104 and PR CI #47023732438, which failed on the same three tests. These were not independent new defects; the archive commit inherited the uncorrected code and tests.

## Corrective implementation and expanded regression coverage

- Implementation fix: `d86b03ce13e8ec2dbab2bb3a08a9b603041dd29a`.
- `PublicKeyRecord` now rejects revocation or compromise dates earlier than `active_from`.
- Verification now selects the earliest recorded trust-ending date, so later metadata cannot mask the first trust cutoff.
- Additional ordering tests: `61977943a4e1dcc06556c7bb566fe900b47349e1`.
- Added coverage for a signature issued between revocation and later compromise, and the inverse ordering where compromise precedes revocation.
- Exact-head Push and PR CI are pending; record their results before closing this experiment.


## Same-day trust termination probe — failure retained and correction added

- Probe commit: `eb33dd3ea44d48e2af7b509c4e51eda28d0b21f4`.
- Added two tests for simultaneous revocation and compromise on the same date: a signature predating that date, and a signature issued on that date.
- Push CI #47032115440 and PR CI #47032122651 both failed after 438 tests with exactly these two assertion failures:
  - historical signature returned `VALID_PRE_REVOCATION`, while the test required an explicit simultaneous-termination status;
  - signature issued on the cutoff date returned `KEY_REVOKED`, while the test required a status that did not arbitrarily choose one cause.
- Classification: real status-classification ambiguity. The implementation's `min(...)` selected the first list item when dates tied, making revocation appear to have precedence solely because it was inserted first.
- Corrective implementation commit: `737aa4230bebc9cc4452db741d839b81a8c126f7`.
- New behavior: same-day dual termination returns `VALID_PRE_TRUST_TERMINATION` for a historically valid earlier signature after current trust ends, and `KEY_TRUST_TERMINATED` for evidence issued on/after the cutoff. The reason names both revocation and compromise.
- Exact-SHA Push and PR CI for the correction are pending. This experiment remains open until both pass.


## Strict date-format probe — failures preserved and implementation corrected

- Test-only probe commit: `36589336501facd7ad117f867472977b79656d8d`.
- Push CI #47034898858 and PR CI #47034904929 both failed after 442 tests with seven assertion failures across four probe categories:
  - `date.fromisoformat` accepted basic date form `20260601` and ISO week-date form `2026-W22-1`, although the registry contract requires canonical `YYYY-MM-DD`;
  - empty strings for `revoked_at` and `compromised_from` were silently treated as absent because validation used truthiness;
  - `create_envelope` and `verify_envelope` accepted non-canonical date spellings for issue and verification dates.
- Classification: real input-validation defect. The tests were valid; Python's ISO parser accepts more than the narrower public format, and optional-field truthiness bypassed validation for empty strings.
- Corrective implementation commit: `d5f55939f0d3287bfd961895d15d6230dff47b36`.
- Correction requires an exact four-digit-year `YYYY-MM-DD` lexical form and canonical round-trip; optional trust dates are absent only when `None`, not when empty.
- Exact-SHA Push and PR CI for the correction are pending. This probe remains open until both pass.


## Strict date-format probe — exact-head CI result

- Corrective code commit `d5f55939f0d3287bfd961895d15d6230dff47b36` passed exact-SHA Push CI #47035356745 and PR CI #47035363445.
- The strict-date correction is validated by the complete CI workflow on both push and pull-request paths. The seven failures from probe commit `36589336501facd7ad117f867472977b79656d8d` remain recorded above and are not overwritten.
- Archive update commit `0249a3c4780702ccf56cfdfb3fa0bc07ca0442e8` passed Push CI #47035458738.
- This closes the strict-format correction check, not the entire key-registry chronology research area; additional malformed-date boundary probes remain planned.


## Impossible-date and leap-day boundary probe — exact-head validation passed

- Test-only boundary probe commit: `35e79df9a60d03f3422f0c0eda4336e944e5a4dc`.
- Added checks that impossible calendar dates are rejected in registry status dates; non-string values are rejected at registry, envelope-creation, and verifier date entry points; 2024-02-29 is accepted while 2025-02-29 is rejected; and an envelope carrying an impossible issued date verifies as `INVALID_PAYLOAD`.
- Exact-SHA Push CI #47036255424 and PR CI #47036258541 both passed.
- The implementation's strict lexical `YYYY-MM-DD` parser delegates calendar validity to `date.fromisoformat`, so impossible dates are rejected; verifier parsing classifies an invalid envelope issue date as `INVALID_PAYLOAD`.
- This closes the current date-format/calendar-boundary probe set. It does not establish trusted wall-clock time, trusted timestamps, key custody, identity uniqueness, or independent trust governance.


### Documentation CI closure

- Archive commit `cb18cd14af092f5dcac2a35233a4ff6626dfc19b`: Push CI #47036787617 and PR CI #47036792619 both passed.
- Current-state commit `744a15669fbcee3431a38f17660aac886a5ef049`: Push CI #47036802237 and PR CI #47036810826 both passed.
- Development-log commit `17aea57d5693872bb84e8c2fbb48aae8149aa2f4`: Push CI #47036823551 and PR CI #47036830270 both passed.
