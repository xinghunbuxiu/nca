[object Object]

## NCA-2.0v durable rule — authenticated records are not independent actors

- A valid signature authenticates bytes under a key; it does not establish the real-world identity, beneficial controller, observation truth, or independence of the key holder.
- Two distinct source IDs and two valid collector/witness signatures may still be controlled by one actor.
- A valid ledger checkpoint, gossip receipt, receipt-head attestation, or finite-root anchor authenticates a statement/view under enrolled keys; it does not prove separate administration or independent upstream acquisition.
- Test the information boundary by building one canonical evidence package and reusing byte-identical verifier inputs under different evaluator-only hidden actor/dependency maps.
- The verifier must produce identical outputs for observationally identical worlds and keep independence_proven=false. Hidden actor mappings and truth labels must never enter decision code.
- Report protocol-validation coverage separately from independence-verification coverage. A protocol can validate successfully while independence remains entirely unverified.
- Do not add another evidence channel or modify production fusion/learning as a substitute for missing information.


## NCA-2.0v durable measured result — authenticated layers do not prove independence

- Exact tested HEAD db0ef5bad84a90f079f38de37c9114e4ccd8340f passed Push CI #46878144407: 363 full tests, 10 focused tests, and 10/10 evaluator assertions.
- Parsed artifact #15602680410. Byte-identical verifier input pair rate 100%; normalized output invariance 100%; all six protocol layers validate.
- Protocol validation coverage is 100%, while independence verification coverage is 0%. All 6/6 explicit independence flags remain false; false-independence assertion count is zero. Observation/truth/rollback assertion count is also zero.
- A valid signature, co-signed event, ledger checkpoint, gossip receipt, receipt-head attestation, and finite trust-root anchor authenticate their declared records; they do not reveal who controls the keys or whether upstream acquisition is independent.
- The result is one deterministic paired-world information-boundary demonstration, not a statistical estimate of real-world independence. Keep hidden governance/dependency maps outside verifier inputs. No production modules changed.
