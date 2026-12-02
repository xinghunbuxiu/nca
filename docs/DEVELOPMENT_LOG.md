[object Object]

## 2026-12-02 — NCA-2.0v protocol decomposition

### Question
Do the existing cryptographic and retention layers reveal real-world independence, or do they only authenticate statements and retained views?

### Existing evidence reviewed
- NCA-2.0r already includes distinct declared roots with evaluator-only spoofed actor identity.
- NCA-2.0s already includes identical observable declarations with different hidden actor/label realities and requires identical fusion output.
- NCA-1.5i–1.5n implement signed lineage, dual-signed collection events, persistent ledger/checkpoints, checkpoint gossip, receipt-head anchoring, and a finite trust root. Their documented guarantees explicitly do not prove observation truth, real identity, or independence.

### Decomposition and decision
The next smallest experiment is cross-layer observational indistinguishability, not another channel. Construct one valid signed evidence package and evaluate it against two hidden governance/dependency worlds while keeping every verifier-visible byte identical. Reuse existing verifier APIs; do not alter production logic.

### Protocol artifacts
- Added bilingual NCA-2.0v protocol docs.
- Added README index and state/memory handoff.
- Created branch research/nca-2-0v-cross-layer-observational-indistinguishability from validated NCA-2.0u HEAD 48e6f7f978cb94063b553c8020022048668eeeff.
- No evaluator or tests have been implemented yet; no result is claimed.

### Limits
The paired worlds are synthetic hidden metadata. This can demonstrate an information boundary in the protocol model, not prove facts about a real deployment. Protocol acceptance must not be conflated with independence verification.

### Learning-story seed
Two libraries can show identical notebooks, signatures, and receipts even if one set was collected by different people and the other was coordinated by one controller. If the visible records are identical, the honest answer is that the records validate but independence is not proven.

### Next
Build the deterministic end-to-end evidence fixture, run all existing verification layers, compare byte-level inputs and normalized outputs, then add tampering controls and focused CI tests.


## 2026-12-02 — NCA-2.0v evaluator and cross-layer controls implemented

- Built one deterministic Ed25519 evidence package spanning signed lineage (including a COPY parent edge), collector/witness event signatures, ledger/checkpoint, two retainer receipts, receipt-head attestations, and finite-root witness-log anchoring.
- Split the verifier-visible VerifierPackage from evaluator-only hidden world maps. The verifier functions receive only the public registry and signed evidence records; hidden actor/key-controller and upstream-feed relationships are kept outside the verifier input.
- Compared canonical verifier-input bytes and normalized verifier reports under independent-control and shared-control hidden worlds. The evaluator records input/output invariance, protocol validation coverage, independence-unproven rate, and false independence assertions separately.
- Added focused negative controls for altered signed parent edges, wrong source/key binding, tampered collection events, duplicate event replay, altered receipts, wrong pinned root, and mismatched retained root-head copy.
- Added the NCA-2.0v test/evaluator and CI artifact upload; added v to push branch filters and u as the base branch for the next PR.
- No production modules changed.

### Validation status and preserved failure

- An intermediate run on an earlier test-fixture commit failed because tests passed the EvaluationFixture wrapper where a VerifierPackage was expected. The failure was in the test harness wiring, not in a production verifier.
- Corrected tests to pass fixture.verifier_input and moved hidden-world maps to a separate evaluator-only object. Further assertions derive byte-identical input/output metrics and keep observation/truth/rollback flags false.
- Latest exact-head CI and artifact inspection are pending. Do not mark NCA-2.0v complete until the current HEAD passes and its result artifact is parsed.

### Next
Inspect exact-head CI, correct any remaining test/evaluator defects, parse the uploaded JSON artifact, and record measured values before opening a review PR.
