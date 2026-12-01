# NCA-1.5g — Public-key evidence signatures and anchored history

## Research question

Can a knowledge node sign an evidence record with its own private key so that another node can verify it using only a trusted public key, while preserving key rotation, historical revocation semantics, and a separately retained chain checkpoint?

## Decomposition

1. Replace shared-secret MAC verification with Ed25519 public-key verification.
2. Bind the signature to the canonical payload and all envelope metadata.
3. Let verifiers validate records without receiving the publisher's private key.
4. Rotate keys without breaking one source's ordered evidence chain.
5. Distinguish pre-revocation history from post-revocation evidence.
6. Compare a rewritten or truncated chain against a checkpoint retained outside that chain.
7. Measure HMAC and Ed25519 signing, verification, and envelope storage costs on the CI runner.

## Design decisions

- Use the maintained Python `cryptography` package; do not implement elliptic-curve arithmetic or Ed25519 by hand.
- Keep the dependency in `requirements-signatures.txt` as an optional capability. The ordinary NCA modules remain independent of the package; CI installs it to test the signature feature.
- Use raw 32-byte Ed25519 public keys and 64-byte signatures, encoded as Base64 in evidence envelopes.
- Sign a canonical JSON representation of the complete unsigned envelope, including source/key IDs, sequence, issue date, payload digest, and previous-envelope hash.
- Keep a public-key registry supplied to the verifier. A public key is not automatically a verified real-world identity.
- Permit a chain to cross a key rotation: the old key signs earlier sequence numbers, the new key signs later numbers, and the previous-envelope hash remains continuous.
- Compare the final chain head with an externally retained `ChainAnchor`. The anchor must be stored and authenticated independently; the module only compares values.

## API and behavior

Implementation: `nca/signatures.py`.

- `generate_keypair()`: creates an Ed25519 private-key object and raw public-key bytes.
- `PublicKeyRecord`: binds source ID and key ID to a public key and caller-supplied activation/revocation/compromise dates.
- `create_envelope(...)`: canonicalizes a JSON payload and signs the unsigned envelope.
- `verify_envelope(...)`: verifies using only the public-key record; it never needs the private key.
- `verify_chain(...)`: validates per-source sequence and previous-hash continuity, optionally comparing the final head to an external anchor.

Key lifecycle outcomes:
- A valid old signature after revocation is reported as `VALID_PRE_REVOCATION`, with `trusted_now=False`.
- Evidence dated on/after revocation is `KEY_REVOKED`.
- Evidence dated on/after a known compromise is `KEY_COMPROMISED`; older evidence is historically verifiable but not currently trusted.
- A new key can become active while the old key is revoked; the sequence/hash chain can continue across the rotation.

## Reproduction

```bash
python -m pip install -r requirements-signatures.txt
python -m unittest discover -s tests -v
python -m experiments.evaluate_signatures
python -m experiments.compare_signature_costs
```

The deterministic evaluator covers public-only verification, payload tampering, signature tampering, unknown/mismatched keys, activation dates, revocation, compromise, key rotation, valid chain continuity, rewritten history, truncation, and external-anchor comparison.

The cost experiment writes `experiments/results/nca_1_5g_signature_costs.json` and CI uploads it as the `nca-1-5g-signature-costs` artifact. It reports median time per message and compact envelope/key sizes. These are measurements from one runner, not universal performance claims.

## Security boundaries and limitations

- A valid Ed25519 signature proves that the matching private key signed the exact bytes. It does **not** prove that the claim is true, unbiased, independently observed, or correctly interpreted.
- Public verification does not establish the real-world identity of the key owner. The key-to-source binding and registry distribution must be trusted independently.
- `issued_at`, `active_from`, `revoked_at`, and `compromised_from` are caller-supplied dates. Without trusted timestamps or an independently witnessed log, a compromised signer may backdate a forged record.
- An external anchor detects rewritten/truncated history only if the checkpoint is retained independently and its authenticity is protected. This milestone does not operate a transparency log or anchor authority.
- Private-key persistence, encrypted backup, hardware-backed custody, provisioning, recovery, and secure rotation ceremonies are not implemented. The module intentionally does not serialize private keys.
- Signature size is larger than a SHA-256 HMAC; public-key verification avoids distributing a shared signing secret. The benchmark measures local CPU and storage only, not security equivalence.
- No FactMemory integration, cross-source independence analysis, trusted timestamp service, certificate authority, or general-language claim is included.

## Decision gate

Do not integrate this module into FactMemory yet. First review the CI mechanism results and cost artifact, then design independent-source corroboration and a trustworthy public-key registry/checkpoint distribution model.


### Measured CI result (Run #105)

Run #105 passed on implementation HEAD `e15e95450fbf3529e7a2ea34dc92f11b57d86177`: https://github.com/xinghunbuxiu/nca/actions/runs/46637134884. It passed 134 unit tests, all previous experiment steps, the 12-case NCA-1.5g mechanism evaluator, the cost benchmark, and artifact upload.

Environment: Python 3.11.18, cryptography 47.0.0, one GitHub-hosted Linux Azure runner. Median time per message across 500 messages and 5 rounds:

| Operation | HMAC-SHA256 | Ed25519 |
|---|---:|---:|
| Sign | 1,203 ns | 26,703 ns |
| Verify | 1,248 ns | 88,311 ns |

On this runner, Ed25519 signing took about 22.2× and verification about 70.8× the HMAC time. Compact envelope size was 337 bytes for HMAC and 364 bytes for Ed25519 (+27 bytes, about 8.0%). Binary signature sizes were 32 and 64 bytes; encoded signature strings were 64 and 88 bytes. The shared HMAC secret and raw Ed25519 public key were each 32 bytes in this comparison.

These values are a single-run microbenchmark, not a universal performance ranking. The Ed25519 tradeoff is higher CPU cost and somewhat larger signatures in exchange for independent public verification without distributing the signing secret. The benchmark does not compare security equivalence or application-level latency.
