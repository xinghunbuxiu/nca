# NCA Development Memory

This document is the durable handoff record for continuing NCA across sessions. Update it whenever a meaningful design decision, implementation milestone, experiment, failure, or scope change occurs.

## Purpose

Preserve not only what was built, but how and why it was built, so a future session can resume from repository evidence rather than relying on chat history.

## Non-negotiable research boundaries

- NCA is a single cognitive core. Learning, memory, inference, planning, evaluation, and feature discovery are internal capabilities, not independent agents.
- The first research phase must not load pretrained foundation models or call external LLM APIs.
- Ordinary CPU execution and reproducible experiments are priorities.
- Distinguish facts, memories, learned rules, model parameters, and compute resources.
- Do not claim general language understanding, causal discovery, or general intelligence from narrow synthetic experiments.
- Record uncertainty, negative results, limitations, and failed approaches.
- Keep the cognitive state logically separate from the physical machine; migration and recovery are future engineering goals.
- Use lawful, clearly licensed or public-domain learning materials.

## Required record for every substantial work session

1. **Question** — What are we trying to learn or solve?
2. **Decomposition** — Break the question into small, testable subproblems.
3. **Hypotheses** — State competing explanations or expected outcomes.
4. **Decision** — Explain the selected design and rejected alternatives.
5. **Implementation** — List files, interfaces, algorithms, and commit.
6. **Experiment** — Record dataset construction, controls, commands, and test conditions.
7. **Evidence** — Record measured results and CI links; distinguish measured facts from interpretation.
8. **Failure and correction** — Preserve what failed, why, and what changed.
9. **Limitations** — State what the result does not demonstrate.
10. **Next question** — Define the next smallest useful experiment.
11. **Learning-story seed** — Give a child-friendly analogy, a visual scene, and one question for the learner.

## Session handoff protocol

At the beginning of a new work session:
1. Read `CURRENT_STATE.md`.
2. Read the latest entries in `docs/DEVELOPMENT_LOG.md`.
3. Inspect the referenced source files and latest GitHub Actions run.
4. Verify the current branch/HEAD and working status before making changes.
5. Continue from the recorded next question; do not silently replace earlier decisions.

At the end of a work session:
1. Update the development log with the actual work and evidence.
2. Update `CURRENT_STATE.md` with the latest commit, CI status, current limitations, and next task.
3. Commit the records with the implementation.
4. Never mark CI successful until the matching latest commit's workflow has completed successfully.

## Record quality rules

- Every claim about implementation must point to a file, commit, test, or run where possible.
- Separate observation, interpretation, and hypothesis.
- Preserve superseded decisions with a reason; do not erase research history.
- Keep child-facing explanations accurate. Analogies are teaching aids, not literal descriptions of the architecture.
- Do not turn a small synthetic benchmark into a broad capability claim.


## Evidence-lineage research rule (NCA-1.5h)

- Keep cryptographic authenticity, source identity, evidence ancestry, and real-world independence as four separate questions.
- A signature proves control of a signing key over exact bytes; it does not prove the claim is true or that the signer observed it independently.
- A COPY record must reference its parent evidence; a DERIVATION inherits the declared origins of its premises; neither adds a new observation root.
- Count declared origin sources separately from publishing nodes. Deduplicate repeated records by source identity.
- Multiple declared roots must never be labeled “independent confirmed.” Use a status such as MULTIPLE_DECLARED_ORIGINS and retain `independence_proven=False`.
- Missing lineage must not silently be interpreted as independent evidence. Unknown ancestry is a first-class limitation and should be tested explicitly.
- Claim identity, source identity, and independence validation are not solved by exact-string IDs. Do not imply semantic duplicate detection or source authentication where none exists.
- Do not convert root counts into probabilities or confidence scores without a separately justified statistical model.

- Represent missing/unverifiable ancestry explicitly as `UNKNOWN`. Do not silently convert absence of parent links into a declared direct observation.
- UNKNOWN ancestry propagates through COPY and DERIVATION. Reports with any unresolved target ancestry must be `INCOMPLETE_LINEAGE`, even when some declared roots are known.


## Signed evidence-lineage rule (NCA-1.5i)

- Sign the complete lineage declaration: evidence_id, source_id, claim_id, kind, and every parent_id. A partial signature that omits ancestry cannot detect post-signing parent-link removal.
- Verify the key/source binding and signature before accepting the declaration; then validate the complete reconstructed graph using the NCA-1.5h validator.
- A valid signature authenticates exact bytes and key control only. It does not prove the signer observed the claim, that the OBSERVATION declaration is true, or that sources are independent.
- Keep observations_proven=false and independence_proven=false until a separate trusted collection/witness protocol is demonstrated.
- Distinguish invalid signatures, unknown/mismatched keys, revoked/compromised keys, malformed signed payloads, and structurally invalid lineage graphs.
- The NCA-1.5i implementation signs each declaration independently. It is not a replay-protected event log; do not imply replay prevention, trusted timestamps, or external anchoring.
- Never erase failed CI runs from DEVELOPMENT_LOG. Record the reason and exact correction, then verify the corrected HEAD.
- No FactMemory integration until observation acquisition, identity binding, semantic claim identity, and independent corroboration have separate evidence.


## Independent collection witness rule (NCA-1.5j)

- A collection-event attestation binds event ID, evidence ID, claim ID, collector source, witness source, observation date, nonce, and method.
- Require separate COLLECTOR and WITNESS role signatures over identical event fields; the event must match an OBSERVATION in a valid signed-lineage report.
- Distinguish key enrollment from real-world identity. A registry is trusted input, not self-authenticating identity.
- Replay checks over an in-memory verification batch are not durable replay prevention. Cross-batch protection requires a persistent, externally protected event ledger or transparency log.
- A signed observation date is not a trusted timestamp. Two signatures do not prove physical observation, claim truth, honesty, or independence; signers may collude.
- Keep observations_proven, claim_truth_proven, and independence_proven false. Do not integrate with FactMemory.


## Persistent evidence ledger rule (NCA-1.5k)

- Store signed envelopes as ordered append-only records; validate the complete existing source chain before accepting a new sequence and previous-hash link.
- A signed checkpoint binds ledger ID, source ID, sequence, and the exact envelope hash at that prefix. The checkpoint authority uses a separately enrolled key and a separate signature chain.
- Keep checkpoint records outside the ledger's storage/failure domain and distribute/authenticate the authority public key independently. A different source_id is only a declared distinction, not proof of real-world independence.
- Verify checkpoint prefixes, not only the current head. A valid append after a checkpoint must be reported as UNANCHORED_TAIL until a newer checkpoint is retained.
- NO_CHECKPOINT means the signature chain may be internally valid but history is not externally anchored. Never call a self-consistent chain tamper-proof.
- JSONL append plus fsync assumes a single writer. It is not a multi-writer transaction, distributed consensus, durable replication, or secure storage against an administrator.
- A checkpoint detects divergence from the independently retained checkpoint. If the attacker can rewrite both ledger and checkpoint store, or compromise the checkpoint authority/key registry, this mechanism cannot detect the rewrite.
- Do not infer truth, physical observation, or independence from signatures/checkpoints. No FactMemory integration.

## Cross-node checkpoint gossip rule (NCA-1.5l)

- A retainer receipt must bind the complete signed checkpoint envelope, its envelope hash, ledger identity, sequence, and head hash. The retainer signs the receipt with its own enrolled key and a per-retainer append-only receipt chain.
- Verify the retainer receipt chain and the embedded checkpoint's own signature and exact payload binding before comparing views.
- Same ledger + same checkpoint sequence + different head hash is EQUIVOCATION evidence. It exposes conflicting signed views but does not establish which view is correct.
- A peer reporting a lower latest sequence is STALE_OR_BEHIND, never automatically “rollback detected.” Offline, delayed, partitioned, and rolled-back peers are indistinguishable without additional independent evidence.
- A single retainer's signed receipt history moving from a higher ledger sequence to a lower one is RECEIPT_REGRESSION. This proves conflicting declarations under the enrolled key, not physical storage rollback.
- Missing or unexpected peers are INCOMPLETE_PEERS, not evidence of attack.
- A signed receipt authenticates a retention declaration, not actual durable storage. Different source IDs do not prove real-world or administrative independence.
- Do not call this consensus, quorum finality, Byzantine fault tolerance, or a replicated ledger. No transport, peer discovery, retry, repair, trusted timestamp, or durable global replay store is implied.
- Keep rollback_proven=false and independence_proven=false in all current reports. Do not integrate with FactMemory.

## Independent retainer receipt-head anchoring rule (NCA-1.5m)

- A witness attestation must embed the complete signed retainer receipt envelope and bind its envelope hash, receipt sequence, ledger identity, and checkpoint-head fields.
- Validate the witness's own append-only attestation chain, the witness signature, the embedded retainer receipt signature, the embedded checkpoint signature, and every cross-field binding before comparison.
- A valid presented receipt chain ending below a previously witnessed receipt sequence is BEHIND_PREVIOUSLY_ATTESTED_HEAD. This proves the presentation is behind a retained signed statement; it does not distinguish an incomplete transfer, offline recovery, delayed synchronization, or physical rollback.
- A presented chain newer than all supplied witness attestations is UNANCHORED_NEW_HEAD, not invalid. It awaits independent retention.
- Different valid retainer-signed receipt envelopes at the same receipt sequence are RETAINER_EQUIVOCATION evidence. Do not infer which one was first served without trusted ordering evidence.
- A witness's later signed observation of a lower retainer receipt sequence is WITNESS_VIEW_REGRESSION. This identifies inconsistent signed observations, not necessarily dishonest intent.
- A witness may keep one global signed attestation chain covering multiple retainers; verification for one retainer must validate the full witness chain and filter target observations only after signature and binding checks.
- Witness signatures authenticate statements, not durable storage. Public-key enrollment and real-world identity remain trusted inputs; source-ID diversity is not independence proof.
- Keep rollback_proven=false and independence_proven=false. Do not call this consensus, quorum finality, or Byzantine fault tolerance. No FactMemory integration.

## Finite trust-root rule (NCA-1.5n)

- Stop the recursive witness pattern at an explicit operator-managed offline root key pinned through an out-of-band enrollment process. The trust root is a governance assumption, not something proved by another NCA witness.
- A root-signed witness-log anchor binds the witness source identity, exact sequence, and exact envelope hash. A root log may anchor multiple witness identities; track each identity independently and reject sequence regression or conflicting same-sequence anchors.
- Verify a presented witness chain at the exact anchored sequence. If the chain is longer than the anchor, first compare the hash at the anchored sequence; a fork at that prefix is WITNESS_LOG_ANCHOR_MISMATCH, not an ordinary unanchored tail.
- A pinned root public key authenticates root statements but does not prove the presented root log is current. Retained root-head copies establish equality with the supplied copy only; they do not prove that no newer statement exists elsewhere. Report this distinction explicitly.
- Root-key rotation must be signed by the currently active root key and bind the successor key ID and exact raw public key. Retain old public keys for historical verification; reject old-key statements after the rotation event.
- If the root key is lost or compromised without a pre-enrolled recovery key or usable backup, do not invent cryptographic continuity. Re-enroll a new trust epoch out of band and record the discontinuity.
- Different storage copies or source IDs do not prove organizational independence. Keep rollback_proven=false and independence_proven=false; no consensus, quorum, or Byzantine-fault-tolerance claims.
- Keep public transparency services, cross-organization receipts, hardware key custody, automated recovery quorum, and FactMemory integration outside this milestone unless separately implemented and tested.
## NCA-2.0 core cognition protocol — first concept experiment

- Transition from NCA-1.5 trust infrastructure to NCA-2.0 only after a finite trust root is established. Do not keep adding witness tiers without a concrete deployment failure.
- Begin with the smallest falsifiable loop: unlabeled observation -> candidate concept -> held-out assignment -> unknown/ambiguous handling. No pretrained model and no external LLM API.
- The first baseline may use numeric measurement vectors, but the learner must not receive class labels, semantic names, or a requested cluster count. Keep hidden labels entirely in the evaluator.
- A known algorithm such as complete-link clustering is a transparent baseline, not a novel cognitive theory. State the algorithm and its computational limits openly.
- Evaluate cluster quality with pairwise precision/recall, held-out accuracy and coverage, order stability, outlier rejection, and a trivial baseline. Report the synthetic data geometry and scale assumptions.
- Do not call a geometric cluster a semantic concept. Do not claim language understanding, causal discovery, or general intelligence from synthetic clustering.
- Preserve small groups as unconfirmed; preserve ambiguous nearest matches; allow UNKNOWN.
- The first NCA-2.0a implementation is batch-only, fixed-scale Euclidean, complete-link, max_observations bounded. The next experiments must test overlap, scale variation, irrelevant dimensions, missing values, noise, and distribution shift before adding concept identity, online learning, or relation graphs.
- Keep the architecture one central cognitive core. Clustering, memory, and retrieval are internal mechanisms, not peer agents with independent decision authority.
 
## NCA-2.0b adversarial concept evaluation rules

- Do not change the production learner merely to make an adversarial benchmark pass. First characterize the failure and compare preprocessing/algorithm baselines in the evaluator.
- For pairwise clustering metrics, count every unassigned observation as its own singleton; never drop unassigned points from recall. Exclude only explicitly labeled outliers from latent-group pairwise metrics, and report their treatment separately.
- Use training-only statistics for normalization; never fit preprocessing on held-out observations.
- Report both pairwise training partition quality and held-out assignment accuracy/coverage. These measure different things and can disagree.
- Scale normalization is not feature relevance learning. Standardizing an irrelevant high-variance dimension can give it equal influence rather than remove it.
- Preserve failure states: scale mismatch, irrelevant dimensions, overlap, high noise, missing values, and distribution shift must be visible in result JSON and docs.
- Compare linkage algorithms on identical observations, but do not generalize a winner from one synthetic distribution.
- NCA-2.0b confirms complete-link can be overly conservative (high precision, lost recall); single-link and centroid-link may recover clean groups but require chain/overlap adversarial tests before selection.
- Do not silently impute missing values. Explicit rejection is the current behavior, not missing-data support.
- Keep the one-core architecture and do not add language interfaces, LLM APIs, or agent peers before the concept mechanism has a justified robustness strategy.


## NCA-2.0c feature relevance research guardrails

- Keep production `ConceptLearner` unchanged until a preprocessing/filtering mechanism survives multi-seed adversarial evaluation.
- Every transform and selector must be fitted from training observations only. Hidden labels may be used only in the evaluator's scoring stage.
- Scaling is not feature relevance: z-score and robust scaling change units, not the meaning or task value of a dimension.
- Low variance does not imply irrelevance; high variance does not imply usefulness.
- Correlation pruning detects only the redundancy represented by its correlation measure. It cannot classify independent dimensions as signal versus noise.
- Preserve the identifiability boundary: without extra assumptions, labels, or interventions, general task relevance cannot be inferred from unlabeled observations alone.
- Report held-out pairwise distance AUC as a geometry-ranking metric, not as clustering accuracy or semantic understanding. Count ties as one half.
- Next NCA-2.0d should test multiple seeds, heavy-tailed noise, extreme outlier contamination, correlated noise, dimensionality growth, and distribution shift before any production integration.


## NCA-2.0d robustness guardrails

- Robust scaling is not universally best. Preserve the outlier-contamination counterexample where its mean held-out AUC is below z-score.
- Report multiple-seed distributions (at least mean, median, min/max or range); do not select only the best seed.
- Treat pairwise distance AUC as geometry-ranking evidence, not clustering accuracy or semantic performance.
- Keep all scaler fitting on training observations; hidden labels are scoring-only.
- Distribution drift results in this phase measure degradation only; do not claim detection or adaptation.
- Scaling is not feature selection. Thirty dimensions with only two signal dimensions remain a deliberately hard geometry problem.
- NCA-2.0e should investigate confidence/UNKNOWN rejection and the trade-off between false confident assignments and coverage before changing the production ConceptLearner.


## NCA-2.0e rejection and UNKNOWN protocol

- Treat UNKNOWN as a valid cognitive outcome, not an exception or a failed prediction.
- Evaluate rejection separately from concept formation. Keep the production ConceptLearner unchanged until a policy survives multiple scenarios and seeds.
- Compare at least a fixed distance boundary, a training-only local-density estimate, and a training-only uncertainty/margin boundary.
- Fit all calibration values from training observations and the learner's own discovered partition only. Hidden labels must not enter fitting, calibration, or policy selection.
- Report coverage and error together: total coverage, known-sample coverage, selective accuracy, false-confident rate over all samples, false-confident rate among accepted samples, and OOD rejection recall where OOD examples exist.
- Never reward a policy for rejecting everything. Preserve non-collapse coverage assertions on the in-distribution control.
- A prototype margin measures relative ambiguity between known prototypes; it does not prove membership and is not an OOD detector by itself. Explicitly test distant observations that lie directionally closer to one prototype.
- A local density threshold is an empirical training support estimate, not a calibrated probability or guaranteed confidence bound. Dense novel regions and drift remain adversarial cases.
- Do not choose a universal winner from a small synthetic benchmark. Keep per-scenario and per-seed results visible, and retain failure cases.
- No production learner integration, online drift adaptation, language understanding, causal claim, or general-intelligence claim follows from this evaluator alone.


### NCA-2.0e calibration correction

- The first NCA-2.0e implementation used a ratio (second prototype distance divided by nearest prototype distance) for the uncertainty boundary.
- PR CI Run #320 exposed that this ratio rejected every deliberately far directional outlier in the test case. The intended failure hypothesis was not demonstrated; the test expectation was invalid for the chosen calibration.
- Replace the ratio with an absolute margin: second-nearest prototype distance minus nearest prototype distance. Calibrate its 5th percentile using training-only leave-one-out prototypes.
- This correction does not establish that margin-only rejection is an OOD detector. It is specifically intended to test whether a large absolute separation can be misleading when both candidate prototypes are far away.
- Preserve Run #320 as a failed experimental attempt. Validate the corrected exact HEAD before making any performance claim.


## NCA-2.0f rejection calibration stability guardrails

- Test whether fitted UNKNOWN boundaries change with sample size, training noise, and concept-support imbalance.
- Report threshold spread together with known coverage, OOD acceptance, and selective accuracy. Stable thresholds alone do not prove correct decisions; wide threshold spread alone does not prove poor decisions.
- Compare the same fixed-distance, local-density, and absolute prototype-margin policies; fit local thresholds from training-only leave-one-out observations.
- Keep hidden labels out of fitting/calibration and use them only after fitting for scoring.
- Five seeds are diagnostic, not a formal uncertainty interval. Do not claim statistical guarantees or universal policy rankings.
- Keep production `ConceptLearner` unchanged until stability and predictive trade-offs are independently replicated across broader data.


## NCA-2.0f findings and additional guardrail

- Calibration support is itself evidence. If a concept has too few members for a leave-one-out density estimate, do not fabricate a fallback radius; return explicit UNKNOWN / insufficient calibration support.
- Separate “the sample is outside known support” from “the system cannot estimate support reliably.” Both may cause rejection, but their reasons differ.
- A fixed threshold has zero fitted-threshold variance by definition; do not compare this trivial stability to learned-threshold variance as if it were predictive superiority.
- NCA-2.0f synthetic results: high training noise collapsed the absolute prototype-margin threshold while it continued accepting all directional OOD samples. Margin is not an OOD membership test.
- Five seeds and one directional OOD geometry are diagnostic only. Expand resampling and OOD directions before any production policy choice.


## NCA-2.0g resampling and OOD-geometry guardrails

- Distinguish model-fit instability from calibration-threshold instability. Measure whether the same fixed observation receives different accept/reject or concept outcomes across repeated training subsamples.
- Use unstratified training subsampling when testing sample sensitivity; record the sample fraction and repeated-fit count. Overlapping subsamples are not independent bootstrap replicates.
- Separate far directional OOD, radial OOD, dense novel clusters, and ambiguous near-boundary known samples. Ambiguity is not automatically OOD.
- Report known coverage, OOD acceptance/rejection, selective accuracy, false-confident rate, and outcome instability together. Do not reward blanket rejection.
- Synthetic hidden group IDs may be used after fitting for scoring only; they must not enter model fitting or threshold calibration.
- Insufficient calibration support is a valid UNKNOWN reason; never invent fallback thresholds.
- No production ConceptLearner change or universal OOD claim from these finite synthetic experiments.


## NCA-2.0g first findings

- Prototype-margin OOD failure depends on geometry: it accepted all directional, 37% radial, and 0% dense-novel OOD under clean training; under noisy training it accepted about 79–93% across those geometries.
- Local density rejected all tested OOD but rejected about two-thirds of ambiguous near-boundary known samples. This demonstrates why ambiguity and OOD must be scored separately.
- Fixed distance had high known coverage but poor selective accuracy on deliberately overlapping/ambiguous known populations.
- Noisy training increased discovered concept count from 3 to a mean of 6.9; inspect concept fragmentation before attributing all instability to rejection thresholds.
- Report resampling outcome disagreement separately from threshold spread. The eight subsamples overlap and are not independent statistical replicates.
- No universal policy winner, calibrated probability, production integration, or real-world OOD guarantee.


## NCA-2.0h concept/calibration decomposition guardrails

- Treat the concept partition and rejection calibration as separate experimental factors. Do not attribute all outcome instability to thresholds.
- Compare three controls on the same subsamples and held-out observations: (1) refit concepts and recalibrate; (2) freeze a reference concept structure and recalibrate from each subsample; (3) refit concepts while reusing reference calibration thresholds.
- The frozen reference model is an evaluator control only. It must not be silently promoted to production architecture.
- The frozen-calibration local-density scalar is explicitly the median of supported reference per-concept thresholds; it is an ablation, not an equivalent per-concept estimator.
- Report partition agreement and prototype drift as geometric proxies only. They do not establish semantic identity or concept truth.
- Keep directional OOD, radial OOD, dense novel clusters, and ambiguous known boundary observations separate.
- Hidden group IDs are post-fit scoring-only; they must not enter reference fitting, subset fitting, threshold calibration, or mode selection.
- Insufficient support remains explicit rejection. Never invent fallback thresholds.
- A pattern across these ablations is diagnostic, not causal proof; the controls alter geometry and calibration assumptions.
- No production ConceptLearner integration, real-world OOD guarantee, causal claim, or general-intelligence claim follows from this finite synthetic benchmark.


### NCA-2.0h equal-budget correction

- The first control used a full 100% training pool for frozen reference concepts/calibration while refit replicates used 80%. This confounded the structure/calibration ablation with training-data quantity.
- Preserve that first artifact as preliminary evidence only. Final controls must derive the frozen reference from one deterministic 80% sample, equal to each resample's training budget; use it as replicate 0.
- Do not interpret the initial metrics as final or causal. Validate the corrected exact HEAD.


### NCA-2.0h corrected equal-budget findings

- Exact validated implementation HEAD: `71d24d1426d3999cd44b415d60b1580ccf16cdd5`; Push Run #412 and PR Run #413; 267 tests and 5/5 evaluator assertions; artifact ID `15568217512`.
- Clean sigma 0.35: exactly 3 concepts, partition Jaccard 1.0, mean nearest-reference prototype drift 0.053.
- Noisy sigma 0.70: mean 6.90 concepts (5–9), partition Jaccard 0.632, mean prototype drift 0.412. Structure instability is therefore material in this synthetic setting.
- Under noisy conditions, local-density known coverage on clear groups: frozen concepts 97.6%, refit+recalibrate 95.3%, refit+frozen calibration 94.9%. All rejected tested OOD, but ambiguous-known coverage was only 30.9–32.9%.
- Prototype-margin OOD acceptance remains high and geometry-dependent: directional 90.1–100%, radial 92.1–92.9%, dense novel 79.3–92.2% across modes. It is not a general OOD detector.
- No mode dominates. These finite ablations are not causal proof or production policy evidence.
- Preserve the first unequal-budget run as preliminary method-correction history; do not cite it as final results.


### NCA-2.0i research guardrails — label-free concept merge

- Question: can accidental concept fragmentation be diagnosed without hidden labels, while avoiding false merges between genuinely distinct nearby concepts?
- Proposal function may see only fitted concepts and numeric observations. Hidden generating-group labels remain outside the proposal path and are used only after proposals are fixed for pairwise precision/recall/F1.
- Evaluator-only candidate: mutual-nearest concept pair; ratio = minimum cross-concept member distance / max(median within-concept nearest-neighbor spacing of both concepts); primary threshold 1.5, with full sweep 0.75/1.0/1.5/2.0/3.0.
- Test elongated one-source concept, nearby distinct groups, overlapping distinct groups, and well-separated negative control; eight deterministic seeds each.
- Treat false merges on overlapping groups as a first-class failure. Never choose threshold after inspecting hidden-label scores.
- Do not modify production `nca/concepts.py` based on a synthetic diagnostic alone. This is not semantic identity, open-world concept understanding, or causal inference.
- Preserve child-story analogy: map fragments may be joined by geometric proximity, but two separate villages may also be close; ask how to decide without knowing village labels.


### NCA-2.0i measured findings and guardrails

- Exact validated implementation HEAD `f4a4a81d6930392b28024647acab8492eca75ec5`; Push Run #424 and PR Run #425 succeeded; 271 full tests, 4 dedicated tests, 7/7 evaluator assertions; valid artifact ID `15570081023`.
- At primary threshold 1.5, elongated one-source concept pair recall improved 0.214→0.349 and pair F1 0.351→0.513 with no added false-positive pairs in eight seeds.
- Nearby distinct and well-separated controls were not merged.
- Overlapping distinct groups exposed the failure: F1 0.934→0.911, precision 0.888, recall 0.937→0.956, false-positive pairs 792. At threshold 3.0 F1 fell to 0.775 and false-positive pairs rose to 2,928.
- Conclusion: cross-boundary geometric proximity is insufficient to infer concept identity. Do not implement automatic production merges from this heuristic. Prefer explicit unresolved/ambiguous status until independent evidence agrees.
- First artifact ID `15569532287` was malformed due to a literal backslash-n suffix. Preserve as output-format failure; final artifact `15570081023` parses as valid JSON.


## NCA-2.0j multi-signal merge research rule

- A geometric candidate is not a semantic identity claim.
- Evaluate local bridge support, resampling stability, and feature-space stress robustness as separate diagnostics; do not assume statistical independence.
- Compare single-signal filters, two-of-three consensus, and all-signal conservative abstention against geometry-only.
- Measure both false-merge reduction and lost legitimate repair (fragmentation/recall loss).
- Keep production ConceptLearner unchanged until evidence across controls supports a safe change.
- Hidden synthetic labels may only be used after candidate proposals are fixed.
- When signals conflict, an explicit unresolved/abstain outcome is preferable to an invented merge.


### NCA-2.0j measured result and production boundary

- Exact tested HEAD `34ce9a523113aff33cf790237ae6c89e0b05f348`; Push Run #46811311934 and PR Run #46811318139 succeeded; 275 full tests, 4 dedicated tests, 5 evaluator assertions; artifact ID `15570528019`.
- Geometry-only repaired elongated synthetic fragmentation (F1 0.363→0.531) but worsened overlapping distinct groups (F1 0.850→0.778; false-positive pairs 782→2,534).
- Two-of-three consensus still worsened overlap F1 (0.844) and produced no elongated repair. All-three conservative abstention did not add false positives but also produced no elongated repair.
- Do not add automatic merge to production ConceptLearner. Keep ambiguous candidates unresolved and explicitly abstain when evidence is insufficient.
- Signal agreement is not proof of independence, truth, semantic identity, or causal explanation.


### NCA-2.0k independent-view evidence rules

- Generate candidate pairs from one view only; keep the second view held back as corroborating/contradicting evidence.
- A second view that separates two groups can falsify a merge candidate under the tested measurement model.
- A second view that does not separate groups does not prove shared identity.
- Distinguish `CONTRADICTED_BY_SECOND_VIEW`, `NON_IDENTIFIABLE_OVERLAP`, `NO_CONTRADICTION_BUT_NOT_PROOF`, and missing/unresolved evidence.
- Include an explicit non-identifiability control: distinct hidden labels with identical observable distributions.
- Never treat separately stored/generated views as automatically statistically independent.
- No automatic merge and no production ConceptLearner modification without evidence across controls.
- Hidden labels are scoring-only after all candidate and evidence decisions are fixed.


## NCA-2.0k durable learning — candidate discovery is not evidence classification

When an evaluator expects a downstream stage to execute, first verify the upstream stage actually produced inputs. A zero-candidate result means the contradiction classifier was never exercised. Do not keep tuning synthetic parameters until a test passes without diagnosing the algorithmic reason. Split pipeline claims: (1) candidate discovery recall, (2) evidence classification conditional on a supplied candidate, and (3) end-to-end decision quality. Controlled fixtures may test stage (2), but must be explicitly labelled as supplied candidates and must not be represented as natural discoveries. Scenario presence is not scenario coverage. Keep empty outputs visible; hidden labels stay scoring-only; no production integration from a stage-isolated test.


## NCA-2.0k durable result memory — agreement is not identity

Exact-head CI success validates code execution and declared evaluator assertions, not every scientific hypothesis. Always inspect the artifact. A scenario can be present in a generated dataset yet fail to exercise the intended pipeline branch. For NCA-2.0k, the separated-view control generated zero contradiction diagnostics; do not describe the system as detecting those contradictions end-to-end. In the identical-observables/distinct-hidden-truth control, naive overlap merging generated 1,806 false-positive pairs; a second-view non-contradiction filter reduced this to 1,077 but did not solve non-identifiability. More conservative rejection can reduce false positives while sharply reducing recall. Preserve this trade-off and keep production merging disabled.


## NCA-2.0l method memory — audit the upstream stage

When a multi-stage pipeline fails to exercise a downstream branch, do not keep changing the downstream classifier. Measure upstream output availability and quality first. For unsupervised concept candidates, report cluster purity/mixedness, unassigned observations, candidate count, and post-hoc candidate correctness separately. Candidate generation must not access hidden labels; labels may be used only after the proposals are fixed. Parameter sweeps are diagnostics, not evidence of generalization or a license to pick a favorable threshold on the same data. Keep production learner unchanged until held-out and adversarial tests justify a change.


## NCA-2.0l durable result memory — candidate discovery is a separate bottleneck

- Exact HEAD `798c9a7aafdcbe0be17c59b7ba71a5e7d2c790f9`; Push Run #46824936704 and PR Run #46824952910 passed; artifact ID `15577685592`; 1,792 fits; 7/7 evaluator assertions. Production ConceptLearner unchanged.
- Candidate proposals are label-free. Across all fits: mean 0.632 candidates/fit; 674 cross-hidden-label candidate pairs across 475 fits. Candidate volume is not candidate quality.
- Mean unassigned observations (48 total) rose from 0.04 at noise .004 to 21.57 at noise .20. Mean concept count alone conceals this coverage collapse.
- At center separation 0, all proposals were cross-hidden-label; this is a non-identifiability control, not evidence that the hidden labels should be recoverable.
- Average same-data F1 improvements after candidate merging do not justify automatic merging; they hide condition-specific false merges and are not held-out results.
- Separate upstream states: (a) pure fragments that might be reconnected, (b) mixed concepts that already combine distinct sources, and (c) insufficiently supported/unassigned observations. A downstream classifier cannot fix absent candidates or safely undo mixed clusters.
- Next: test cluster-level UNKNOWN/abstention and state decomposition on held-out seeds and adversarial overlap. No production learner modification until replicated evidence.


## NCA-2.0m multi-view cluster-integrity guardrails

- Primary-view clustering remains label-free. A secondary view is aligned by stable observation ID and cannot rewrite primary memberships in this experiment.
- Internal multimodality is only a diagnostic signal. `MULTIMODAL_SPLIT_SIGNAL` is not proof of multiple semantic concepts.
- `NO_SPLIT_SIGNAL_NOT_PROOF` must never be described as confirmed purity or identity.
- Missing secondary observations produce `UNRESOLVED_MISSING_VIEW`; low support produces `INSUFFICIENT_SUPPORT`. Do not impute missing evidence or invent a threshold.
- Hidden labels are evaluation-only after status decisions. Production ConceptLearner remains unchanged; no auto split/merge.
- Two-means/silhouette can over-split elongated/skewed distributions and miss overlapping mixtures. Report false split and missed mixture rates together, then test on held-out seeds before any production proposal.


## NCA-2.0m multi-view cluster-integrity rule

- Form primary concepts from the primary view only. Join secondary observations by stable observation ID; never infer correspondence by row order.
- A secondary-view two-means/silhouette split is a geometric diagnostic only. `MULTIMODAL_SPLIT_SIGNAL` is not proof of multiple semantic concepts.
- `NO_SPLIT_SIGNAL_NOT_PROOF` is mandatory wording: absence of a detected split is not proof of purity.
- Missing secondary evidence and insufficient support must remain distinct explicit abstentions. Do not impute or silently drop missing members.
- Hidden labels are evaluator-only after all candidate/status decisions. Do not use them to tune per-case thresholds.
- NCA-2.0m found 8/8 split signals in one clear separated-view mixture, 0/8 in a secondary-overlap mixture, and 0/8 false split signals in eight pure synthetic cases. The aggregate 8/32 mixed-cluster split-signal recall includes low-support and missing-view abstentions; report those separately.
- Keep this diagnostic out of production ConceptLearner until held-out tests across skew, elongation, unequal density, overlap, scaling, irrelevant dimensions, and real data justify a change.


## NCA-2.0n secondary-view geometry stress rule

- When evaluating a cluster-internal split diagnostic, distinguish false splits in pure distributions from split detection in mixtures.
- Include elongated and skewed unimodal controls; a method that splits these is not a safe purity diagnostic.
- Include unequal-density, partial-overlap, irrelevant-dimension, and scale-imbalance mixtures; a method that misses these cannot be treated as general mixture detection.
- If the experiment intentionally supplies one whole dataset as a single cluster, state that it isolates the diagnostic and does not evaluate upstream primary-cluster candidate discovery.
- Freeze the operating threshold before scoring. A threshold sweep may report sensitivity but must not select a threshold using hidden labels.
- Hidden labels are post-hoc evaluation only. Production ConceptLearner remains unchanged unless a separate held-out protocol justifies a change.


## NCA-2.0n geometry-diagnostic rule

- Treat two-means/silhouette as a geometry clue only, never as semantic purity evidence.
- Always include elongated and skewed pure controls; record false split rates separately from mixed-cluster detection.
- Stress partial overlap, density imbalance, irrelevant dimensions, and scale imbalance. High performance on clean separated groups does not establish broad diagnostic ability.
- If all observations are supplied as one hypothetical cluster, state that the experiment isolates the cluster diagnostic and does not evaluate upstream concept discovery.
- Threshold sweeps are sensitivity reports. Do not promote a threshold selected from the same hidden-label cases used for evaluation.
- NCA-2.0n found 10/24 false splits among pure cases and 16/40 detections among mixed cases at threshold 0.55. This is a negative result for general-purpose use; keep the diagnostic evaluator-only.
- Preserve CI failures and corrections. The first run's reversed monotonicity assertion was fixed and the exact corrected HEAD was validated; do not erase the failed run.


## NCA-2.0o density-gap corroboration rule

- A geometric split should not be promoted to a candidate concept boundary solely from silhouette.
- The projection-gap ratio is only a corroborating heuristic: centroid-axis boundary gap divided by median within-cluster adjacent spacing.
- Keep baseline and corroborated outputs side by side. Explicitly distinguish weak-gap abstention from no silhouette split.
- Use new deterministic seeds; do not tune thresholds using hidden labels from the evaluation set.
- A reduction in false splits is not a success if useful mixture detection collapses. Report both sides of the tradeoff.
- This method is not a general density estimator and may fail on curved, non-convex, or overlapping clusters.


## NCA-2.0o density-gap corroboration rule

- Compare baseline silhouette alerts with corroborated alerts; never replace the baseline result silently.
- A corroborated split requires both silhouette ≥ 0.55 and centroid-axis projection-gap ratio ≥ 5.0 in this research protocol.
- Report pure false splits and mixed detections separately. A reduction in false alerts is not sufficient if detection collapses.
- NCA-2.0o reduced pure false splits from 10/24 to 6/24 on new synthetic seeds while retaining 16/40 mixed detections, but six skewed-pure false splits remained.
- The gap ratio is a heuristic, not a general density estimator. Validate on untouched seeds and curved/non-convex controls before considering any broader use.
- Keep production ConceptLearner unchanged; no automatic split/merge.


## NCA-2.0p held-out validation rule

- A threshold chosen in one seed set must be frozen before evaluating a separate seed set.
- Add pure curved, ring-shaped, and multi-lobed controls; semantic unity can coexist with geometric multimodality.
- Compare baseline and corroborated outputs side by side and report pure false splits separately from mixed detections.
- Do not use hidden labels to alter thresholds during held-out evaluation.
- A synthetic held-out set is not real-world validation. Production ConceptLearner remains unchanged.


## NCA-2.0p held-out validation rule

- Freeze thresholds before an untouched seed set; do not retune against hidden labels.
- Include pure curved, ring-shaped, and multi-lobed controls. A single semantic category may be geometrically multimodal.
- Report pure false splits separately from mixed detections.
- NCA-2.0p showed 14/32 pure false splits after corroboration and only 8/32 mixed detections on held-out synthetic cases. Treat this as a negative result for general-purpose semantic concept discovery.
- Geometric multimodality is not semantic identity. Additional independent evidence (context, attributes, or predictive consistency) is required; otherwise retain UNKNOWN.
- Keep production ConceptLearner unchanged.


## NCA-2.0q structured attribute evidence rule

- Separate geometric similarity from semantic attribute evidence; do not let Euclidean proximity stand in for identity.
- Pairwise attribute matching is a candidate proposal only, never a final identity decision.
- Require sufficient shared fields; missing attributes return UNKNOWN_INSUFFICIENT.
- Balanced matches/mismatches return UNKNOWN_CONFLICT rather than forced classification.
- Include an attribute-collision control where different hidden groups share identical observable attributes; no method can infer hidden distinctions from absent evidence.
- Compare coverage and accuracy separately. Hidden labels are post-hoc only; production ConceptLearner remains unchanged.



## NCA-2.0q metric aggregation correction

- UNKNOWN-only scenarios may have undefined accuracy among decided pairs. Preserve this as None; never coerce it to zero or attempt an unguarded mean.
- Aggregate only defined metric values. Report coverage/abstention separately so that an undefined accuracy cannot hide zero decision coverage.
- A passing focused unit test is not enough: run the full evaluator and inspect the JSON artifact after exact-head CI.



## NCA-2.0q measured rule — evidence complementarity and collision

- Geometry and attributes are separate evidence channels; disagreement is information, not a reason to pick one channel blindly.
- In the tested synthetic controls, supplied attributes corrected geometry's false separation of one class with two distant modes and false sameness of overlapping distinct classes.
- Complete attribute coverage does not imply discriminative information: the collision control yielded 576 false SAME candidates per dataset and 0.489 accuracy. When inputs are observationally identical, preserve non-identifiability/UNKNOWN rather than inventing distinctions.
- Missing attributes: coverage 0 and accuracy undefined; never coerce undefined accuracy to zero.
- Noisy attributes: report accuracy among decided pairs together with coverage and false candidates; selective accuracy alone hides abstention and residual errors.
- SAME_CANDIDATE/DIFFERENT_CANDIDATE are proposals, not confirmed identity. No majority-vote fusion or production merge without source provenance, conflict policy, calibration, and held-out evidence.



## NCA-2.0r lineage-aware support rule

- Count declared origin roots, not publishers. COPY/DERIVATION inherit parent roots; copied reposts do not create new origins.
- UNKNOWN ancestry is incomplete evidence, not an independent root and not proof of fraud.
- Multiple declared OBSERVATION roots mean multiple declared origins only. They do not prove distinct real-world actors, physical observation, or source independence.
- Include a spoofed-source-ID control where two declared roots map to one evaluator-only actual actor; the decision process must not read that hidden mapping.
- Conflicting supported values remain CONFLICT/UNKNOWN; missing fields remain UNKNOWN_INSUFFICIENT.
- Keep source-lineage and candidate identity separate. No production ConceptLearner or lineage changes without external identity/trust evidence and held-out validation.



## NCA-2.0r durable result memory — origins are not publishers

- Count declared OBSERVATION roots through the lineage graph, not publisher IDs. COPY/DERIVATION inherit parent roots; repeated reposts do not create new origins.
- UNKNOWN ancestry contributes no new origin and remains UNKNOWN_PROVENANCE. Conflicting supported values remain UNKNOWN_CONFLICT; missing fields remain UNKNOWN_INSUFFICIENT.
- Two distinct source IDs can declare two roots while belonging to one real actor. If actor identity is not independently verified, this is indistinguishable from two actors. Always keep independence_proven=false.
- NCA-2.0r passed 328 full tests, 8 focused tests, and 8/8 evaluator assertions on exact HEAD 1c5de99d7611d6a82554d88615fb004b5c3d6693. Artifact IDs 15588703059 and 15587748759 both show 64 cases and matching results.
- Candidate labels are not identity proof. Do not fuse geometry/attributes/lineage by majority vote; preserve conflicts, missingness, and UNKNOWN.



## NCA-2.0s durable rule — conflict-aware evidence fusion

- Geometry and attributes are evidence channels, not votes. Emit consensus candidates only when both decisive channels agree and declared lineage is complete.
- If geometry and attributes disagree, return EVIDENCE_CONFLICT; do not use majority vote or choose the higher-confidence channel without a validated calibration protocol.
- Incomplete, missing, conflicting, or unknown lineage must remain UNKNOWN; do not let geometry overrule provenance uncertainty.
- COPY/DERIVATION inherit roots. Multiple declared roots still do not prove distinct real-world observers.
- Include an indistinguishability control: identical observable declarations with different hidden actor/label realities must produce identical decisions.
- Consensus is a candidate, not identity proof. No production integration without held-out validation, source-trust calibration, and a clear error/coverage tradeoff.



## NCA-2.0s durable result memory — consensus is not truth

- Require complete declared lineage and agreement between geometry and attributes before issuing a consensus candidate. Disagreement -> EVIDENCE_CONFLICT; unknown/missing/conflicting evidence -> explicit UNKNOWN.
- NCA-2.0s exact HEAD passed 337 full tests, 9 focused tests, 9/9 assertions; Push/PR artifacts #15589237169 and #15589151834 match.
- Across 88 cases, candidate coverage was 54.5%, candidate accuracy 66.7%, with 16 false SAME and zero false DIFFERENT. This is a synthetic test, not a generalization estimate.
- Identical observables with different hidden realities must produce identical outputs. Attribute collision and spoofed source IDs each generated 8/8 false SAME candidates; majority vote or channel consensus cannot overcome absent information.
- Do not promote CONSENSUS_*_CANDIDATE to identity proof. No production integration based on this experiment.



## NCA-2.0t durable rule — validate the decision table exhaustively

- Enumerate every geometry × attribute × lineage status combination; hand-picked happy-path tests are insufficient.
- Consensus requires complete declared lineage and equal decisive geometry/attribute statuses.
- Channel disagreement is EVIDENCE_CONFLICT. Unknown lineage and attributes remain UNKNOWN; never count them as negative votes.
- Run deterministic fuzz invariants after exhaustive table comparison.
- A state machine that follows its specification can still make false candidate proposals when inputs are correlated or non-identifiable. Correct execution is not truth.



## NCA-2.0t durable memory — a correct policy is not true evidence

- Exact-head CI passed on Push/PR, 345 full tests and 8 focused tests.
- Exhaust all finite status combinations against an independent specification; fuzz the invariants afterward.
- 48/48 combinations matched and 1,000 seeded fuzz cases preserved invariants.
- Candidate consensus requires complete declared lineage and equal decisive channel statuses. Unknown/conflicting/incomplete inputs remain explicit UNKNOWN or conflict.
- This only proves implementation/specification agreement. It cannot validate the truth, independence, or semantic meaning of upstream evidence. Never equate software consistency with world truth.



## NCA-2.0u durable memory — agreement can amplify shared errors

- Two channels with fixed individual error rates do not remain equally informative when their errors are dependent.
- Vary joint error dependence while holding each marginal error rate fixed; report false consensus separately from disagreement and UNKNOWN.
- Declared provenance completeness does not prove real source independence.
- Hidden truth and actual source-dependency labels are evaluator-only. Never leak them into the decision path.
- Synthetic stress results are sensitivity evidence, not a real-world error-rate estimate.


## NCA-2.0u durable measured result memory — agreement amplifies shared errors

- Exact HEAD `a4d4ccd6d05029fad940a8feb280ec8968029748` passed Push CI #46856008292 and PR CI #46856014830. Both passed 353 full tests, 8 focused NCA-2.0u tests, and 8/8 evaluator assertions.
- Push artifact #15591626113 and PR artifact #15591876160 were downloaded and byte-identical (SHA-256 `16b98929912a9a66bd12f353ca576e7c0d7316de155ceb6e9c647329678b1cde`).
- With each channel's marginal error near 12%, false consensus rose from 1.25% at rho=0 to 10.91% at rho=1 (8.73×); joint error rose from 1.405% to 12.030%.
- Candidate coverage rose 71.09% to 90.37%, while candidate accuracy fell 98.24% to 87.93%. More agreement can mean less reliability when errors share a cause.
- Complete declared lineage is not proof of independent real-world sources. Synthetic sensitivity only; not a real-world rate estimate.
- Do not alter production fusion/learning or treat consensus candidates as identity truth on this evidence. PR #34 remains open/unmerged.


## NCA-2.0v durable memory — cryptographic validity is not source independence

- NCA-2.0k/r/s already contain non-identifiability controls; do not repeat them without adding a new evidence layer.
- NCA-2.0v reuses existing signed lineage and dual-signed collection-event code. A valid signature authenticates the signed declaration/key, not physical observation, claim truth, real-world identity, non-collusion, or independent upstream data.
- Two different source IDs and two valid keys may still be controlled by one real actor. Two separately signed collection statements may still share an upstream observation.
- If all observable bytes are identical while hidden actor/upstream relationships differ, the decision function must return exactly the same output. Under this experiment's evidence, that output is UNKNOWN_INDEPENDENCE.
- Keep hidden actor/upstream mappings evaluator-only and attach them only after decisions.
- A fully declared COPY chain is visible and should collapse to its declared root. UNKNOWN ancestry remains incomplete; do not silently count it as a fresh independent origin.
- Missing witness pairs, replayed event batches, tampered signatures, and unknown keys should be rejected by existing cryptographic verification.
- Exact HEAD d3d1da6077a93b8eb79e5ea1cf59a2ef5c7132de passed Push #46873917231 and PR #46873926887: 363 full tests, 10 focused tests, 13/13 assertions, 77/77 workflow steps each.
- Push artifact #15599656694 and PR artifact #15599312797 have byte-identical JSON payloads (SHA-256 aa60a024f57f00aeb80c0d2d80ce6055a37f428e48d8605c4b868d1a04afc9fe).
- This is a deterministic identifiability result, not a real-world independence detector. Do not claim that current NCA proves operator identity or source independence.
- No production modules changed. PR #35 remains open/unmerged.
