# NCA-1.5k scope and decision record

## In scope
- File-backed append-only JSONL ledger for one source.
- Signature, sequence, and hash validation before append.
- fsync after each append.
- Separately signed checkpoint chain, stored in a distinct file.
- Prefix checkpoint validation, including detection of rewritten or truncated history.
- Explicit reporting of unanchored tail entries.

## Out of scope
- Distributed consensus, multi-writer operation, gossip, peer-to-peer replication.
- Secure private-key storage, trusted timestamp authority, identity certificate authority.
- Automatic cloud backup or assuming a second local path is independent.
- Semantic claim deduplication, truth verification, FactMemory integration.

## Decision gate
Run adversarial tests against rewrite, truncation, checkpoint substitution, checkpoint rollback, malformed lines, sequence gaps, and unanchored tails. Do not claim tamper-proof storage: the design only detects divergence from an independently retained, authenticated checkpoint.
