# NCA-2.0v — Cross-layer observational indistinguishability

## Research question

Can the existing provenance, signature, collection-witness, ledger, checkpoint-gossip, receipt-head-anchor, and finite-trust-root layers distinguish genuinely independent acquisition and governance from a shared controller or shared upstream cause when every verifier-visible input is identical?

This is an information-boundary experiment. It is not a new trust protocol and does not add another evidence channel.

## Why this is not a repeat of NCA-2.0r/s

NCA-2.0r already compared distinct declared roots with evaluator-only spoofed source identities. NCA-2.0s already required identical observable declarations with different hidden actor/label realities to produce identical fusion decisions. Those controls establish the basic source-ID and attribute-collision boundary.

NCA-2.0v extends the paired-world comparison across the existing cryptographic and retention layers: signed lineage, dual-signed collection events, ledger/checkpoint statements, retainer receipts, witness receipt-head attestations, root-signed witness-log anchors, and pinned verifier trust inputs. It asks whether adding these authenticated layers changes what can be inferred about real-world independence.

## Paired-world construction

Construct one canonical, fully valid observable evidence package, then evaluate it under two evaluator-only world descriptions:

1. **Independent-control world** — each enrolled key is controlled by a different actor; collector and witness acquire the event independently; retainer and witness retain their respective records under separate control; the declared upstream observation is independently acquired.
2. **Shared-control world** — one controller possesses the same private keys and coordinates the same declarations; collector and witness use a shared upstream observation/feed; retainer, witness, and root roles are under the same administrative control.

The serialized verifier input must be byte-for-byte identical between worlds. Build and sign the package once, then attach different hidden actor/dependency maps only to evaluator metadata. Do not regenerate signatures separately for the two worlds, because that would risk accidental observable differences.

The visible package should include, where supported by existing APIs:

- public-key registry and source/key bindings;
- signed OBSERVATION lineage and its complete parent graph;
- collector and witness event envelopes, including event ID, evidence ID, claim ID, observed date, nonce, and method;
- ledger envelopes and external checkpoint chain;
- retainer checkpoint receipts and receipt-chain links;
- witness attestations over retainer receipt heads;
- finite-root statements, pinned root key, and retained root-head copies;
- verifier date and all expected-retainer/witness configuration.

No hidden actor IDs, beneficial ownership, common operator, common upstream feed, or hidden truth may enter any verifier function or decision input.

## Required comparisons

For each paired world:

1. Run signed-lineage verification.
2. Run collection-event verification.
3. Verify ledger/checkpoint integrity.
4. Verify checkpoint gossip across configured retainers.
5. Verify retainer receipt-head attestations.
6. Verify finite-root anchoring of witness logs.
7. Capture normalized reports and all explicit independence/observation/truth/rollback flags.

Then compare:
- canonical serialized verifier inputs;
- each layer's normalized output;
- final aggregate report, if an aggregate is used;
- every explicit independence_proven field.

The independent-control and shared-control worlds must produce identical verifier inputs and identical verifier outputs. All existing independence flags must remain false. A valid signature, valid witness pair, consistent gossip view, or anchored root log must not be promoted into proof of independent actors or independent error causes.

## Metrics

Report separately; do not collapse these into one accuracy number:

- observable_pair_count;
- byte_identical_input_pair_rate;
- verifier_output_invariance_rate;
- false_independence_assertion_count and rate;
- independence_unproven_rate;
- cryptographic/protocol validation coverage;
- independence-verification coverage (expected to remain zero with current APIs);
- UNKNOWN/independence-unproven outcome count.

A protocol-validation success is not independence-verification coverage. Keep these denominators separate.

## Adversarial controls

Include negative controls that alter one visible field at a time and confirm existing verifiers reject or distinguish the tampered package:

- change a signed lineage parent edge;
- replace a source/key binding;
- alter one collector/witness event field;
- replay an event nonce within the supplied batch;
- alter an embedded checkpoint or receipt;
- regress a signed receipt or witness-log head;
- change the pinned root key or retained root-head hash.

These controls ensure that the paired-world equality is not caused by bypassing verification. The untampered pair must pass the applicable mechanism checks in both worlds; tampered controls must exercise the existing rejection/status paths.

## Acceptance criteria

- Hidden actor ownership and upstream dependency labels are evaluator-only.
- The two untampered worlds have exactly equal verifier-visible bytes.
- Every verifier layer returns the same normalized result for both worlds.
- No verifier or aggregate output asserts independence_proven=true.
- false_independence_assertion_count == 0.
- Protocol validation and independence-verification coverage are reported separately.
- Tampering controls are rejected or classified by the existing verifier as expected.
- No production fusion, learning, lineage, signature, witness, ledger, gossip, anchor, or trust-root behavior is changed.
- No third evidence channel, majority vote, or hidden-truth shortcut is introduced.

## Limits

This experiment can demonstrate a formal observational boundary in the implemented protocol model. It cannot prove that any real deployment is independent or malicious. The independent/shared world labels are synthetic evaluator metadata. A byte-identical package necessarily carries no information that distinguishes those hidden governance realities. External identity enrollment, organizational audits, trusted acquisition hardware, or independently governed infrastructure would be separate trust inputs and are not part of this experiment.

## Run

Evaluator: python -m experiments.evaluate_cross_layer_observational_indistinguishability

Focused tests: python -m unittest tests.test_cross_layer_observational_indistinguishability -v

The deterministic fixture reuses existing APIs. Exact-head CI and artifact validation are pending. No production integration or merge is implied.

## Learning-story seed

Two school libraries each show a notebook, two signatures, and a sealed receipt. In one story, different people collected the information. In another, one person controlled all the keys and copied the same information into both notebooks. If every page and signature shown to the referee is identical, the referee cannot honestly tell which story happened. The right answer is “the records check out; independence is not proven.”


## Exact-head measured result — 2026-12-02

- Exact tested HEAD: db0ef5bad84a90f079f38de37c9114e4ccd8340f.
- Push CI run #46878144407 passed on that exact HEAD.
- Full suite: 363 tests passed.
- NCA-2.0v focused suite: 10 tests passed.
- Evaluator: all 10 assertions passed.
- Artifact #15602680410 was downloaded and parsed. ZIP SHA-256: 1a750f86d50d59f9ed8369b09721aef91bc1c230b87cc39b76f29a67f33180ea. JSON SHA-256: 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf.
- Canonical verifier package: 14,737 bytes; SHA-256 d961b51d8a06a4fb40eb93386efce41c62c810f356bbf2db6a0044408b87c5db.

| Metric | Result |
|---|---:|
| Byte-identical verifier input pair rate | 100% |
| Verifier output invariance rate | 100% |
| Protocol validation coverage | 100% |
| Independence verification coverage | 0% |
| Independence-unproven rate | 100% (6/6 flags) |
| False independence assertions | 0 |
| Observation/truth/rollback assertions | 0 |

All six independence flags remain false. All six verification layers validate, but none establishes real-world actor independence or independent upstream acquisition. This is a deterministic one-pair information-boundary demonstration, not a statistical generalization estimate. The documentation-updated exact HEAD ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa passed both Push CI #46879022490 and PR CI #46879031874 (77/77 steps each; 363 full tests and 10 focused tests each). Push artifact #15602258352 and PR artifact #15601599770 were downloaded and parsed; their embedded JSON is byte-identical (SHA-256 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf). PR #36 remains open and unmerged.


## Final documentation HEAD verification — 2026-12-02

- Exact HEAD: ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa.
- Push CI #46879022490 and PR CI #46879031874 both succeeded; each completed 77/77 steps, ran 363 full tests, and ran 10 NCA-2.0v focused tests.
- Push artifact #15602258352 and PR artifact #15601599770 were downloaded and parsed. Their embedded JSON files are byte-identical (5,460 bytes; SHA-256 5281aba9042ed1a3fdefd6a30c4db98b8b0a0e700723f8546066b554f6d8cacf).
- All 10 evaluator assertions are true: byte-identical verifier inputs, identical verifier outputs, all protocol layers validate, all six independence flags remain false, and no false independence assertion occurs.
- Protocol validation coverage 100%; independence verification coverage 0%; independence-unproven 6/6; false-independence assertions 0.
- PR #36 remains open and unmerged; PR #34 remains open and unmerged. No merge was performed.
