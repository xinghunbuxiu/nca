# NCA-1.5k — Persistent Evidence Ledger and External Checkpoints

## Research question
How can a verifier detect deletion, truncation, or wholesale replacement of signed evidence history? A hash chain alone is insufficient: an attacker able to rewrite and re-sign the entire chain may produce another internally valid history. A checkpoint must be retained outside the ledger.

## Design
- Store one Ed25519 EvidenceEnvelope per JSONL line, preserving source ID, sequence, previous hash, and signature.
- Before appending, validate the existing chain and the new entry's expected sequence, previous hash, and current key trust.
- Sign checkpoints with a separately enrolled checkpoint-authority source. Bind ledger ID, ledger source, ledger sequence, and the envelope hash at that prefix.
- Maintain a separate sequential signature chain for checkpoints; keep its file outside the ledger's storage/failure domain.
- Verify the ledger chain and checkpoint chain, then compare every checkpoint to its corresponding ledger prefix.
- New entries after the latest checkpoint are explicitly reported as UNANCHORED_TAIL.

Implementation: nca/ledger.py. Tests: tests/test_ledger.py. Evaluator: experiments/evaluate_ledger.py.

## Statuses
ANCHORED means the current ledger head matches the latest checkpoint. UNANCHORED_TAIL means the prefix is checkpointed but later entries are not. CHECKPOINT_MISMATCH indicates a rewritten/truncated/replaced prefix. NO_CHECKPOINT means signatures validate but history is not externally anchored. Invalid ledger and checkpoint chains are reported separately.

## Security boundaries
The checkpoint authority's public key must be trusted independently. Different source IDs do not prove real-world independence. The checkpoint file must be retained outside the ledger and protected separately. The append API assumes one writer per ledger file; there is no multi-process lock, distributed consensus, or replication protocol. fsync requests local durability but does not make storage tamper-proof. The tail after the newest checkpoint remains unanchored. Signatures do not prove observation, truth, or witness honesty. No FactMemory integration.

## Reproduction
```bash
python -m unittest tests.test_ledger -v
python -m experiments.evaluate_ledger
```

## Learning-story seed
A library appends each new borrowing record to the end of its book. Another library periodically signs a fingerprint of the latest page and keeps it separately. Replacing an earlier page makes the fingerprint disagree. New pages written after yesterday's checkpoint are not protected until another checkpoint is signed and retained.
Question: Can yesterday's saved fingerprint automatically protect pages written today?
