# NCA-2.0z-KEY-ROTATION-04 — writer key rotation and historical trust

Date: 2026-12-03

## Question

Can one evidence-ledger writer rotate from an old Ed25519 signing key to a new key while preserving the verifiable historical chain, and can verification distinguish historical signature validity from current trust?

## Method

- Use one source identity, `nca-node`, with two distinct signing keys.
- Old key `writer-old` is valid from 2026-01-01 and either revoked or marked compromised from 2026-06-01.
- New key `writer-new` is valid from 2026-06-01.
- Append the first lifecycle event with the old key at 2026-05-01.
- Append the next event with the new key at 2026-12-03.
- Verify the signed chain as of 2026-12-03, then create and verify the external checkpoint and lifecycle snapshot.
- The two cases are exercised independently: revocation and compromise.

## Initial failed test oracle — preserved

- Initial test commit: `9ffd5c1b01e819e15259b026dac2c05683e28a84`.
- Push CI #47017802744 failed after 431 tests with two failures, both in the new key-rotation assertions.
- The implementation returned `VALID_PRE_REVOCATION` and `VALID_PRE_COMPROMISE`; the test incorrectly expected the metadata field names `REVOKED_AT` and `COMPROMISED_FROM`.
- Classification: test-oracle defect, not a cryptographic implementation defect. The test compared a status result to the name of the key-record field instead of the verifier's documented historical-validity status.
- The raw failure is retained in the GitHub Actions log: https://github.com/xinghunbuxiu/nca/actions/runs/47017802744
- Corrected expectation commit: `1d43b09045b28eae574582e3de146d3dbb14be56`. No original failed run or expectation was deleted.

## Exact-head result

- Exact corrected HEAD: `1d43b09045b28eae574582e3de146d3dbb14be56`.
- Push CI #47017813313: passed.
- PR CI #47017819878: passed.
- The complete repository test and evaluation workflow completed successfully on both runs.

## Observed semantics

- A signature created before a key's revocation is classified `VALID_PRE_REVOCATION`.
- A signature created before a key's compromise date is classified `VALID_PRE_COMPROMISE`.
- The old key is not trusted now (`trusted_now=False)).
- The new active key's signature is `VALID` and `trusted_now=True`.
- The lifecycle snapshot matches the signed ledger history and verifies against the external checkpoint as `ANCHORED`; `fully_anchored=True`.

## Bounded conclusion

The test supports a separation of three dimensions:

1. **Historical signature validity:** whether the signature was valid under the key's status at signing time.
2. **Current trust:** whether the signing key remains trusted now.
3. **History anchoring:** whether the lifecycle event history matches the signed ledger and has an acceptable external checkpoint.

An anchored historical record can contain a signature that is no longer currently trusted. Anchoring does not restore trust in a revoked or compromised key, and historical signature validity does not prove the signed statement is true.

This experiment does not establish trusted wall-clock time, secure key custody, identity uniqueness, independent checkpoint custody, distributed consensus, tamper-proof storage, or truth of source statements. It is a bounded test of the existing key-registry and ledger semantics, not an autonomous cognition capability.

## Reproduction

Run the repository unit suite with the optional Ed25519 dependency installed. The focused cases are:
- `test_writer_key_rotation_preserves_chain_across_revocation`
- `test_writer_key_rotation_preserves_history_but_withholds_compromised_key_trust`

## Child-friendly growth-book seed

“旧钥匙曾经认真记录过事情。后来我们发现它不能再继续使用，于是换上新钥匙。研究员没有把旧日记撕掉：我们仍然检查旧记录当时是否有效，同时也明确标记旧钥匙现在不再可信。保存历史，不等于永远相信过去的每一把钥匙。”

## Follow-up

Next, test key-registry edge cases: overlapping validity windows, backdated revocation/compromise, unknown key IDs, source-ID mismatch, and checkpoint verification under registry changes. Keep each case independently recorded. No production integration is implied.
