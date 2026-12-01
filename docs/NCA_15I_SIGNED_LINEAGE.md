# NCA-1.5i — Signed evidence-lineage declarations

## Research question
Can a publisher cryptographically bind declared ancestry so removing or changing a parent link after signing is detectable? What remains undetectable when a publisher signs a knowingly false observation declaration?

## Design
Each Ed25519-signed NCA_LINEAGE_V1 payload binds evidence_id, source_id, claim_id, kind, and every parent_id. Verification checks the existing public-key/source binding, verifies the signature, reconstructs records, then applies NCA-1.5h graph validation.

Implementation: nca/signed_lineage.py. It reuses nca/signatures.py and nca/lineage.py; no new dependency or handwritten cryptography is introduced.

## Adversarial checks
Run:
```bash
python -m unittest tests.test_signed_lineage tests.test_signed_lineage_evaluation -v
python -m experiments.evaluate_signed_lineage
```

Checks cover valid signed copy chains, post-signing parent deletion, unknown keys, source/key mismatch, missing parents, cycles, duplicate evidence IDs, claim mismatch, and compromised keys. A valid self-signed OBSERVATION declaration is deliberately accepted as a signed declaration, while observations_proven and independence_proven remain false.

## Interpretation boundary
A signature authenticates exact bytes and the signing key. It does not prove real-world identity, direct observation, truth, or independent access to evidence. Attestations are individual signed declarations, not replay-protected event logs. Trusted timestamps, secure identity enrollment, independent witness attestations, transparency-log inclusion proofs, and external checkpoint retention remain future work. No FactMemory integration is performed.

## Learning-story seed
A library stamps a card and writes “I copied this from Library A.” If someone erases the parent name, the seal no longer matches. But a dishonest library can create a new card saying “I saw this myself” and seal that too. The seal proves who signed the sentence, not whether the librarian really saw the event.

Animation: sign a copy declaration; erase the parent and fail verification; create and sign a self-observation claim; accept the signature but display “observation not proven.” The seal is a teaching analogy, not the literal cryptographic implementation.

Question: If a signature is genuine, does that make the statement true?
