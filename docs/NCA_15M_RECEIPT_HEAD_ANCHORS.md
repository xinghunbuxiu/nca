# NCA-1.5m — Independent anchoring of retainer receipt heads

## Research question

Can a retainer's receipt-log head be retained by another node, so a later presentation can be compared with a previously observed signed head? What can be concluded if the retainer presents an older prefix?

## Protocol

1. Retainer A produces its normal signed receipt chain from NCA-1.5l.
2. Witness B receives a receipt envelope and validates its signature using the enrolled retainer key.
3. B signs a head attestation containing the complete receipt envelope, its envelope hash, receipt sequence, ledger identity, and checkpoint head fields.
4. B keeps its own append-only attestation chain. Different witnesses retain their own copies.
5. A verifier validates A's currently presented receipt chain, each witness attestation chain, and the embedded retainer receipt signatures.
6. The verifier compares the presented receipt head with the highest attested receipt sequence for the same ledger.

Implementation: `nca/receipt_head_anchors.py`. Tests: `tests/test_receipt_head_anchors.py`. Evaluator: `experiments/evaluate_receipt_head_anchors.py`.

## Outcomes

- `MATCHES_ATTESTED_HEAD`: presented head hash matches the independently attested receipt envelope.
- `BEHIND_PREVIOUSLY_ATTESTED_HEAD`: presented chain is a valid older prefix than a head previously retained by a witness. This is evidence of a stale presentation, but a missing transfer suffix and physical rollback remain indistinguishable.
- `UNANCHORED_NEW_HEAD`: presented chain is newer than all supplied witness attestations; it needs independent retention.
- `RETAINER_EQUIVOCATION`: valid signatures from the retainer bind different receipt envelopes at the same receipt sequence.
- `WITNESS_VIEW_REGRESSION`: a witness later signs an observation of a lower retainer receipt sequence.
- `INCOMPLETE_WITNESSES`: configured witnesses are missing.
- `NO_EXTERNAL_HEAD_ANCHOR`: no valid attestation was supplied.
- `INVALID_WITNESS_CHAIN` / `INVALID_WITNESS_ATTESTATION`: witness chain or attestation binding is invalid.

## Security boundaries

- A witness signature proves that its key signed an attestation, not that the witness durably retained the envelope or is honest.
- A valid older prefix below a previously attested head proves the presentation is behind that retained statement; it does not prove why. Network delay, incomplete transfer, offline recovery, and storage rollback are still possible explanations.
- A same-sequence different receipt envelope, when both signatures verify under the retainer's enrolled key(s), is evidence of retainer equivocation. It does not prove which version was operationally served first unless trusted ordering evidence exists.
- A higher presented head than all supplied attestations is unanchored, not invalid.
- Witness identities and public-key enrollment are trusted inputs. Different source IDs do not prove real-world independence.
- No peer discovery, transport, durable storage implementation, quorum, consensus, Byzantine fault tolerance, trusted timestamp, or FactMemory integration is included.
- `rollback_proven` and `independence_proven` remain false.

## Experiments

Run `python -m unittest tests.test_receipt_head_anchors -v` and `python -m experiments.evaluate_receipt_head_anchors`. Tests use generated keys and deterministic mechanism cases, not real network nodes.

## Learning story

A library asks another library to keep a sealed, signed copy of the last numbered page in its borrowing log. Later the first library shows an older page. The second library can say, “This is older than the page I kept.” But it cannot know whether the first library lost the later pages, has not synchronized yet, or someone rolled back its storage.

Animation: (1) Library A gives page-8 receipt to Library B; (2) B signs and stores its copy; (3) A later presents page 5; (4) B compares and flags “older than previously witnessed”; (5) the screen lists “offline / incomplete transfer / rollback” as unresolved explanations.

Question: Does knowing that a page is older tell us exactly why it is missing? No. The library story is a teaching analogy, not the cryptographic implementation.
