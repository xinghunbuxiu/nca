# SEG11-P2-POLICY-01 — signed-policy service-boundary probe

## Scope

This experiment adds service-side verification of root-signed witness policy to the durable SEG-11 P2 reference service. It is a test-only single-host model; it is not a production remote trust anchor.

## Initial failing run — retained

- Probe commit: `d81f9ca79907d82a91159ff74a7a16909778baf8`.
- SEGMENTATION-11 JCS workflow run: `50641433428`.
- Python reference job: `156262282175`.
- P2 test step failed with 2 of 13 tests failing; the preceding P1 trust-policy, monotonic store, and external anchor suites passed.
- Failure 1: `test_policy_generation_cannot_jump` constructed a policy document with a literal backslash-plus-n sequence instead of one LF byte. The service correctly rejected the malformed JSON before reaching the generation monotonicity assertion. Classification: test-fixture encoding defect.
- Failure 2: `test_service_validates_untrusted_release_request_schema` called the service adapter directly but omitted the required `decision_type` field in the malformed integer subcase. The service correctly rejected the exact-field-set mismatch before reaching the integer validation assertion. Classification: test-fixture request-shape defect.
- No service implementation defect was demonstrated by these two failures. The failing run is retained and not overwritten.

## Corrective amendments

- Commit `66fd0c0c2e49a59c06c2fc66c21c5f26275cb6d1` added the required decision type to direct-service malformed-request fixtures.
- Commit `0a003675e56705dac02b0f41b163af4e59a3ac87` corrected the policy fixture to append exactly one LF byte.
- Exact-head Push CI for the corrected test fixture is pending at the time this record is written.

## Bounded conclusion

The failed run exposed two test-oracle/fixture defects, not a demonstrated failure of the signed-policy enforcement code. The experiment remains OPEN until the corrected exact-head SEGMENTATION-11 JCS workflow and the corresponding NCA CI complete successfully.

## Corrected exact-head validation

- Corrected code/test HEAD: `0a003675e56705dac02b0f41b163af4e59a3ac87`.
- SEGMENTATION-11 JCS Push run `50641550603` passed both Python and Node jobs. The P2 focused step passed with all 13 tests green.
- NCA full CI run `50641550634` was still running when recorded; full-suite validation remains pending.
- The initial failed run remains part of the permanent experiment record.
