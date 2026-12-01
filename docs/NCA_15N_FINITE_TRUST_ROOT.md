# NCA-1.5n — Finite trust root and witness-log anchoring

## Research question

NCA-1.5m added witness attestations over retainer receipt heads. That creates an apparent infinite regress: who anchors each witness's own attestation log? NCA-1.5n tests a finite governance boundary rather than adding another peer-witness tier.

## Decision

Use one operator-managed offline Ed25519 root key as the explicit trust root. Its public key is pinned in verifier configuration through an out-of-band enrollment process. The root signs statements that bind a witness identity, exact attestation-log sequence, and exact head-envelope hash. The operator retains copies of root-log head hashes in separate administrative/storage domains.

The root may authorize a successor key by signing a rotation event that binds the new key ID and raw public key. Historical statements remain verifiable with the historical key registry. The verifier accepts a successor only after validating the signed rotation event and exact public-key binding.

This is a finite trust model: the offline root and its enrollment procedure are governance assumptions. They are not themselves proven by another NCA witness. Loss of the root key requires an explicit out-of-band recovery/re-enrollment procedure; the software does not pretend that a lost private key can be reconstructed or that a replacement has cryptographic continuity without an old-key or separately pre-enrolled recovery signature.

## Implementation

- Module: `nca/trust_root.py`
- Tests: `tests/test_trust_root.py`
- Evaluator: `experiments/evaluate_trust_root.py`
- Root statements are an ordered Ed25519 chain. Statement types are witness-log anchor and root-key rotation.
- Verification reports root-log integrity, equality with retained copies, and witness-log anchoring separately. One root log can anchor multiple witness identities; the verifier selects the latest non-regressing anchor for the requested witness.
- Root-head equality with a retained copy is confirmed only when the current root head matches a supplied retained copy at the same sequence. This does not prove that no newer statement exists elsewhere; it only proves equality with the supplied copy. A pinned root key alone authenticates statements but does not prove that the presented root log is current.
- A root-log tail newer than supplied copies is explicitly unanchored.
- Root-key rotation is authorized by the currently active root key. The old key cannot sign a later root statement after the rotation event.
- Root key registry, identity mapping, private-key custody, offline backup, and out-of-band pinning remain operator responsibilities.

## Compared finite options

| Option | What it contributes | Main limitation | NCA-1.5n decision |
|---|---|---|---|
| Offline root key | One finite authority signs witness-log heads | Requires secure custody, enrollment, backup, and recovery | Implemented as the explicit trust root |
| Fixed external root-head copies | Detects root-log truncation or conflicting presentations relative to retained copies | Copies must actually be stored in separate failure/admin domains | Supported as verifier input |
| Public transparency publication | Wider retrieval and public observation of root-head digests | Publication, inclusion proofs, availability, and anti-equivocation policy need a concrete provider/protocol | Deferred; no provider-specific claim |
| Cross-organization receipts | Adds governance diversity and signed acknowledgements | Organization identity and administrative independence are not implied by different IDs | Deferred; not required for finite root |

The smallest practical combination is an offline root key plus at least two operator-controlled copies of the latest root-log head in separate administrative/storage domains. The two copies reduce a single-storage failure risk, but do not establish independent governance if the same operator controls both.

## Status semantics

- `ROOT_LOG_HEAD_MATCHES_RETAINED_COPY`: presented root log exactly matches a retained head.
- `ROOT_KEY_PINNED_NO_EXTERNAL_COPY`: signatures verify under the pinned root key, but the presented root head has not been compared with an external retained copy.
- `ROOT_LOG_BEHIND_RETAINED_COPY`: presented root log is shorter than a previously retained head.
- `ROOT_LOG_HEAD_CONFLICT`: retained copies conflict at the same sequence, or the presented head differs at the retained sequence.
- `ROOT_LOG_TAIL_UNANCHORED`: presented root log is newer than supplied retained copies.
- `WITNESS_LOG_ANCHORED`: witness log exactly matches the root-signed sequence and head hash.
- `WITNESS_LOG_BEHIND_ROOT_ANCHOR`: presented witness log is shorter than the root-signed head.
- `WITNESS_LOG_ANCHOR_MISMATCH`: the presented chain has a different hash at the anchored sequence, even if it continues with newer entries.
- `WITNESS_LOG_UNANCHORED_TAIL`: witness log contains entries newer than the root anchor.
- Invalid root keys, transitions, signatures, and witness chains are rejected explicitly.

All reports keep `rollback_proven=false` and `independence_proven=false`. Root/witness signatures authenticate statements; they do not prove physical retention, truthful observations, real-world identity, or organizational independence.

## Experiments

Run:

```bash
python -m unittest tests.test_trust_root -v
python -m experiments.evaluate_trust_root
```

The tests cover pinned-root verification, lack of external copies, witness tails and stale views, fork detection at the anchored prefix, multiple witness identities in one root log, root-anchor regression, root-log truncation, conflicting copies, unanchored root tails, authorized rotation, rejection of old-key post-rotation signatures, wrong pins, and tampering. These are deterministic protocol-mechanism tests, not a real multi-organization deployment.

## Recovery and lifecycle boundary

1. **Enrollment:** verify the offline root public key through a separately authenticated operator procedure, then pin its key ID/public key in verifier configuration.
2. **Rotation:** the active root signs a successor-key event; distribute the new public key through the trusted registry; retain old public keys for historical verification.
3. **Revocation/compromise:** stop accepting statements issued under the compromised key from the declared compromise point. Publish a new root epoch through a separately pre-enrolled recovery key or an explicit out-of-band re-enrollment. This prototype does not implement a recovery-key quorum.
4. **Loss:** restore an offline backup if available. If no private-key backup or pre-enrolled recovery key exists, cryptographic continuity cannot be recreated; begin a new trust epoch and record the discontinuity.
5. **Unavailable copies:** report root-log latestness as unproven. Do not silently downgrade this to “anchored and current.”

## Limitations

- The root private key remains a high-value single trust authority.
- The verifier trusts the initial root-key pin and public-key registry supplied by the operator.
- Retained root-head hashes are only useful if copies are genuinely outside the root log's rewrite/failure domain.
- Multiple copies under one administrator do not prove organizational independence.
- No public transparency service, cross-organization protocol, trusted timestamp, quorum, consensus, Byzantine fault tolerance, secure key hardware, or automatic recovery-key quorum is implemented.
- This does not prove rollback cause, durable storage, observation truth, or general system security.
- No FactMemory integration.

## Learning-story seed

A school keeps a master seal key in a locked offline safe. The school principal signs the latest page-number and fingerprint of a witness library's notebook. Two other school offices keep copies of that signed fingerprint in separate safes. If the library later presents an older notebook page, the principal's signed record can show that the page is behind. The two safes help reveal if the principal's own record book has been shortened. But everyone still has to decide who is allowed to hold the master key.

Animation:
1. A library writes witness records.
2. The offline school key signs the exact notebook head.
3. Two separate offices retain copies of the signed root head.
4. A new root key is authorized by a transition signed by the old key.
5. The old key tries to sign again and is rejected.
6. A missing external copy appears as “latestness unknown,” not “safe.”

Learner question: If a key is called the root key, does that prove its owner is honest? No. It means the system has chosen that key as a trust starting point. The school story is an analogy, not the cryptographic protocol.
