# NCA-1.5l — Cross-node checkpoint gossip and rollback detection

## Question

Can nodes exchange independently retained signed checkpoints and detect split views or stale presentations without pretending that peer communication is distributed consensus?

## Protocol

1. A checkpoint authority signs the NCA-1.5k checkpoint envelope.
2. A retaining node verifies that checkpoint and signs a receipt containing the complete checkpoint envelope, its envelope hash, ledger identity, sequence, and head hash.
3. Each retainer keeps its own append-only receipt chain, signed with its own enrolled key.
4. A verifier receives receipt chains from configured retainers, validates every receipt chain and embedded checkpoint signature, then compares views.
5. Same ledger + same checkpoint sequence + different head hash is reported as EQUIVOCATION.
6. A lower latest sequence is reported as STALE_OR_BEHIND, not proven rollback. Offline, delayed, partitioned, and rolled-back peers cannot be distinguished from this evidence alone.
7. A retainer whose own signed receipt history moves from a higher checkpoint sequence to a lower one is reported as RECEIPT_REGRESSION. This proves conflicting signed declarations under the enrolled key, not physical rollback.

Implementation: `nca/checkpoint_gossip.py`. Tests: `tests/test_checkpoint_gossip.py`. Evaluation: `experiments/evaluate_checkpoint_gossip.py`.

## Statuses

- `CONSISTENT`: supplied retainers report matching latest checkpoint sequence and head.
- `EQUIVOCATION`: signed views conflict at the same ledger sequence.
- `STALE_OR_BEHIND`: a peer reports a lower checkpoint sequence; cause is ambiguous.
- `RECEIPT_REGRESSION`: one retainer's signed receipt history regresses to an older sequence.
- `INCOMPLETE_PEERS`: configured peers are missing or unexpected peers are present.
- `INVALID_RECEIPT_CHAIN` / `INVALID_RECEIPT`: receipt chain, embedded checkpoint, signature, or binding failed.
- `NO_VIEWS`: no receipts were supplied.

## Threat-model boundaries

- A receipt proves that a key signed a declaration about retaining a checkpoint. It does not prove the node actually stored it durably or honestly.
- The configured key registry and mapping from source IDs to real operators are trusted inputs.
- Different source IDs do not prove organizational, physical, or administrative independence.
- Same-sequence conflicting signed checkpoints expose equivocation, but do not identify which view is correct.
- A peer behind the highest observed sequence may simply be offline or partitioned. Rollback is not proven.
- A malicious node can lie in a signed receipt; the protocol authenticates the lie, not storage.
- No peer discovery, transport, retry protocol, consensus, quorum finality, Byzantine fault tolerance, or automatic repair is implemented.
- No trusted timestamp, durable replay database, key rotation protocol, or FactMemory integration is added.
- The protocol compares signed declarations; it does not prove ledger semantics or claim truth.

## Experiment

Run `python -m unittest tests.test_checkpoint_gossip -v` and `python -m experiments.evaluate_checkpoint_gossip`. The evaluator uses deterministic mechanism cases, not live machines or real networks.

## Learning-story seed

Three school libraries each keep a signed note about the last page of a shared reading log. Two libraries report page 12 with the same fingerprint; the third reports page 9. We can say the third library is behind, but we cannot know whether it was offline or someone showed it an old note. If two libraries report different fingerprints for page 12, we have evidence that conflicting versions were signed.

Animation: (1) two libraries exchange signed checkpoint notes; (2) same sequence but different fingerprints triggers a split-view warning; (3) one library is offline and later reports an older checkpoint; (4) the display says “behind — cause unknown,” not “attack confirmed.”

Question: If one library reports an older page number, can we prove someone rolled its records back? No: it may simply have been disconnected. The library-note analogy is a teaching aid, not the cryptographic protocol.
