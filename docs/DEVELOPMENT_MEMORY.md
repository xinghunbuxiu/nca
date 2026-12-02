[object Object]

## NCA-2.0v durable rule — authenticated records are not independent actors

- A valid signature authenticates bytes under a key; it does not establish the real-world identity, beneficial controller, observation truth, or independence of the key holder.
- Two distinct source IDs and two valid collector/witness signatures may still be controlled by one actor.
- A valid ledger checkpoint, gossip receipt, receipt-head attestation, or finite-root anchor authenticates a statement/view under enrolled keys; it does not prove separate administration or independent upstream acquisition.
- Test the information boundary by building one canonical evidence package and reusing byte-identical verifier inputs under different evaluator-only hidden actor/dependency maps.
- The verifier must produce identical outputs for observationally identical worlds and keep independence_proven=false. Hidden actor mappings and truth labels must never enter decision code.
- Report protocol-validation coverage separately from independence-verification coverage. A protocol can validate successfully while independence remains entirely unverified.
- Do not add another evidence channel or modify production fusion/learning as a substitute for missing information.
