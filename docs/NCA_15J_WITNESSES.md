# NCA-1.5j — Independent Witnesses and Collection-Event Attestations

## Research question
A signed lineage authenticates a declaration, not the occurrence of an observation. Can a collector and a separately enrolled witness co-sign the same collection event, while detecting missing witnesses, disagreement, and replay within a verification batch?

## Design
A collection event binds event_id, evidence_id, claim_id, collector_source_id, witness_source_id, observed_at, nonce, and method. The collector signs COLLECTOR and the witness signs WITNESS. Both signatures cover identical event fields. Verification requires a matching OBSERVATION in a valid NCA-1.5i signed-lineage report. Event IDs and nonces are checked within the supplied batch.

Implementation: nca/witness.py; tests: tests/test_witness.py; evaluator: experiments/evaluate_witness.py.

## Boundaries
Two signatures authenticate two key-holder declarations only. Signers may collude. Real identity depends on the external key registry. observed_at is signed metadata, not a trusted timestamp. Replay detection is batch-local, not durable across verifier invocations. This does not prove physical observation, claim truth, or source independence. No sensor attestation, external timestamp, transparency log, or FactMemory integration is included.

## Learning-story seed
A collector writes “I saw rain on the playground,” and a witness co-signs that the collection event was recorded. Missing signatures or changed details are detected. But the two children could invent the story together; signatures do not replace observation.
Question: If two people sign, does that prove they both saw the same event?
