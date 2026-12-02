# NCA-2.0v — Observable provenance and the independence identifiability boundary

## Research question

Can existing signed-lineage and dual-signed collection-event mechanisms establish that two evidence channels have independent real-world operators or independent upstream observations? If two hidden worlds produce byte-identical observable evidence, must NCA preserve the same decision and abstain on independence?

## Why this is not a repeat of NCA-2.0k/r/s

- NCA-2.0k tested non-identifiability across numeric views.
- NCA-2.0r tested declared lineage and source-ID spoofing.
- NCA-2.0s tested conflict-aware fusion and identical observable declarations with different evaluator-only actor/label realities.
- NCA-2.0v carries the identifiability test through the existing Ed25519 signed-lineage and dual-signed collection-event implementations. It asks whether cryptographic validity adds evidence of real-world operator/upstream independence beyond authenticating declarations.

## Protocol

One deterministic observable packet is generated once and reused unchanged in three evaluator-only worlds:

1. Two distinct real operators and two distinct upstream origins.
2. One real operator controls both source IDs and both channels share one upstream origin.
3. Two real operators use one shared upstream origin.

The observable packet contains two OBSERVATION lineage records with distinct source IDs, two Ed25519-signed lineage declarations, two collection-event statements, four Ed25519 signatures (collector and witness for each event), and the existing public-key registry mapping each key ID to its declared source ID.

The decision function receives only the packet and public-key registry. Hidden operator and upstream maps are attached only after decisions have been produced. The packet is serialized canonically and SHA-256 hashed to verify byte identity across worlds.

## Decision rule

- Invalid signatures, unknown keys, malformed lineage, missing witness pairs, and replayed events are rejected by the existing modules.
- A valid signed declaration means the registered key signed that exact declaration.
- A valid dual-signed collection event means two distinct declared source IDs signed the same event statement.
- Neither result proves physical observation, claim truth, real-world identity, non-collusion, distinct operators, or independent upstream data.
- Therefore valid signatures plus witnessed collection still produce the experiment-level decision UNKNOWN_INDEPENDENCE when those hidden relationships are not observable.
- No evaluator-only field is permitted in the decision function.

## Controls

- A fully declared OBSERVATION -> COPY -> COPY chain must collapse to one declared origin despite three publishers.
- UNKNOWN ancestry must remain INCOMPLETE_LINEAGE.
- A missing witness signature must be rejected.
- Replayed collection-event pairs must be rejected.
- A tampered lineage signature must be rejected.
- An unregistered signing key must be rejected.

## Metrics and assertions

The evaluator records canonical observable packet SHA-256 and byte count, decision status in each hidden world, hidden actor and upstream counts for post-hoc evaluation only, and signature/lineage/witness control outcomes.

Required assertions:
- All hidden worlds have identical observable bytes.
- All hidden worlds receive identical decisions.
- Hidden actor and upstream relationships actually differ.
- Valid signatures and dual witnesses never set independence_proven, observations_proven, or claim_truth_proven.
- Declared copy chains and UNKNOWN ancestry retain conservative lineage semantics.
- Missing, replayed, tampered, and untrusted evidence is rejected.

## Scope and limitations

This is a deterministic mechanism/identifiability experiment, not a real-world independence detector or a statistical estimate of source fraud. The hidden worlds are evaluator-only. Existing lineage, signed-lineage, witness, signature, trust-root, fusion, and concept-learning modules are not modified. No new trust registry, identity provider, distributed consensus, or production decision policy is introduced.

A future system could gain additional observable evidence from independently governed identity enrollment, hardware-backed capture attestations, independently retained raw inputs, or external audit records. Those would be new trust assumptions and must themselves be threat-modelled; this experiment does not assume they exist.

## Reproduction

\`\`\`bash
python -m unittest tests.test_observable_provenance_identifiability -v
python -m experiments.evaluate_observable_provenance_identifiability
\`\`\`

## Learning-story seed

Two school reporters use different badges and sign their observation forms. The forms prove which badges signed which words. But one child might control both badges, or both children might have copied the same notice from a third school. If the forms look exactly the same in two different hidden situations, the computer cannot honestly tell those situations apart. It must say independence unknown.


## Exact-head validation result

- Exact tested HEAD: d3d1da6077a93b8eb79e5ea1cf59a2ef5c7132de.
- Push CI #46873917231 and PR CI #46873926887 both succeeded, with 77/77 workflow steps each.
- Each workflow passed the full 363-test suite and all 10 focused NCA-2.0v tests.
- All 13 evaluator assertions passed.
- Push artifact #15599656694 and PR artifact #15599312797 were downloaded and parsed. The JSON files are byte-identical (4,149 bytes; SHA-256 aa60a024f57f00aeb80c0d2d80ce6055a37f428e48d8605c4b868d1a04afc9fe).
- The exact same observable packet is 3,740 bytes with SHA-256 e0d0e87b6ccec28171862913a26594839faeafcbc4c2eca4d83ae299641fdc7e in all three hidden worlds.
- Post-hoc actor counts are 2, 1, and 2; post-hoc upstream counts are 2, 1, and 1. All three worlds receive the same UNKNOWN_INDEPENDENCE decision.
- Both signed lineage declarations verify, the declared lineage reports MULTIPLE_DECLARED_ORIGINS, and both collection events verify with two signatures each. Nevertheless observations_proven, claim_truth_proven, and independence_proven remain false.
- The declared copy control has three publishers but one origin. UNKNOWN ancestry remains INCOMPLETE_LINEAGE. Missing witness pairs, replayed events, tampered signatures, and unknown keys are rejected.
- Production lineage, signature, witness, trust-root, fusion, and concept-learning modules were not changed. PR #35 remains open and unmerged.

## Interpretation

This experiment demonstrates a concrete cryptographic identifiability boundary: valid signatures and dual-signed collection events authenticate declarations and signer keys, but cannot distinguish distinct operators/upstreams from shared hidden control when the complete observable packet is identical. Returning UNKNOWN_INDEPENDENCE is the only evidence-honest outcome under this observation model. This is a deterministic synthetic mechanism result, not proof about real-world operators or a general independence detector.
