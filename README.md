# NCA — Neural Cognitive Architecture

NCA is an experimental, CPU-first research project exploring a small, inspectable cognitive system that does not depend on a pretrained large language model or a hosted LLM API.

The design has **one central cognitive core**. Memory stores, retrieval indexes, compute helpers, and execution machines are subordinate resources; they do not become peer agents and do not own final decisions.

## Research status

**Active direction: NCA-3.0 teacher-led learning and gradual cognitive development.** The current priority is to develop NCA as a student: teacher-supplied material and objectives, independent attempts, teacher review, correction, and unseen transfer exercises. Open-ended search and model consultation are deferred until the guided learning stages demonstrate reliable transfer.

- **Teacher–student learning contract:** [NCA 师生式学习模型 01](docs/NCA_TEACHER_STUDENT_LEARNING_01.zh-CN.md).
- **Teaching archive:** [课程总索引](docs/teaching/README.zh-CN.md), [课程总纲](docs/teaching/CURRICULUM.zh-CN.md), and the first [a/o/e lesson package](docs/teaching/curriculum/zh/pinyin/P01_A_O_E/TEACHER_GUIDE.zh-CN.md). Student handout, assignment, and teacher-only answer key are stored separately.
- **Teaching record implementation:** `nca/teaching.py` stores lessons, teacher-authored assignments, immutable student submissions, item-level teacher reviews, and revisions linked to reviewed attempts. It does not generate semantic answers, grade automatically, or claim mastery.
- **Lexicon baseline:** `nca/lexical_learning.py` can load and query a 54-entry bilingual starter seed. This is a lookup/index baseline, not a full dictionary, language course, or autonomous language learner.
- **Article and evidence research:** existing claim-frame, evidence, adjudication, and uncertainty modules remain bounded research components. They must not be treated as prerequisites for a beginner learner or as proof of natural-language understanding.
- **Historical NCA-2.x tracks:** bounded symbolic cognition, numeric concept discovery, and evidence-lifecycle experiments remain in the repository as separate research history. Their test results do not establish broad language learning.

The project remains CPU-first for core experiments. Every capability claim must state its data scope, actual execution status, coverage, errors, and limitations. Historical failures and negative results remain archived rather than overwritten.

## Principles

- No pretrained model, external LLM API, GPU, or network dependency in the core experiments.
- One central reasoning authority; helper nodes provide bounded services only.
- Separate observations, concepts, hypotheses, evidence, and decisions.
- Unknown is a valid result. Never turn missing evidence into confident claims.
- Distinguish correlation, rule induction, prediction, and causal claims.
- Every capability claim must be backed by a reproducible test and stated limitations.
- Measure correctness, coverage, generalization, runtime, and memory use separately.

## Development memory and learning journey

The project preserves its research decomposition, decisions, experiments, failures, and child-friendly learning-story seeds so future sessions can resume accurately and the work can later become educational material.

- [Current state and session handoff](CURRENT_STATE.md)

- [NCA-3.0 从学习到解决问题的认知方法模型（研究基线提案，尚未实现）](docs/NCA_3_0_LEARNING_TO_SOLUTION_MODEL.zh-CN.md)
- [认知循环与证据生命周期集成设计审查（中文，尚未实现）](docs/NCA_COGNITIVE_LIFECYCLE_INTEGRATION_DESIGN_01.zh-CN.md)
- [NCA-2.0z evidence lifecycle (English)](docs/NCA_20Z_EVIDENCE_LIFECYCLE.md)
- [NCA-2.0z 证据生命周期与显式修订（中文）](docs/NCA_20Z_EVIDENCE_LIFECYCLE.zh-CN.md)
- [NCA-2.0m multi-view cluster integrity (English)](docs/NCA_20M_MULTIVIEW_CLUSTER_INTEGRITY.md)
- [NCA-2.0m 多视角概念簇完整性诊断（中文）](docs/NCA_20M_MULTIVIEW_CLUSTER_INTEGRITY.zh-CN.md)
- [NCA-2.0f rejection calibration stability (English)](docs/NCA_20F_REJECTION_STABILITY.md)
- [NCA-2.0f UNKNOWN 拒绝边界稳定性（中文）](docs/NCA_20F_REJECTION_STABILITY.zh-CN.md)
- [NCA-2.0f rejection calibration stability (English)](docs/NCA_20F_REJECTION_STABILITY.md)
- [NCA-2.0f UNKNOWN 拒绝边界稳定性（中文）](docs/NCA_20F_REJECTION_STABILITY.zh-CN.md)
- [NCA-2.0g repeated rejection resampling and OOD geometry (English)](docs/NCA_20G_REJECTION_RESAMPLING.md)
- [NCA-2.0g 重复重采样与未知样本几何（中文）](docs/NCA_20G_REJECTION_RESAMPLING.zh-CN.md)
- [NCA-2.0e UNKNOWN rejection (English)](docs/NCA_20E_UNKNOWN_REJECTION.md)
- [NCA-2.0e 拒绝判断与 UNKNOWN 边界（中文）](docs/NCA_20E_UNKNOWN_REJECTION.zh-CN.md)
- [NCA-2.0d feature robustness (English)](docs/NCA_20D_FEATURE_ROBUSTNESS.md)
- [NCA-2.0d 特征几何鲁棒性（中文）](docs/NCA_20D_FEATURE_ROBUSTNESS.zh-CN.md)
- [NCA-2.0c unsupervised feature relevance (English)](docs/NCA_20C_FEATURE_RELEVANCE.md)
- [NCA-2.0c 无标签特征相关性与测量几何](docs/NCA_20C_FEATURE_RELEVANCE.zh-CN.md)
- [Development memory and working protocol](docs/DEVELOPMENT_MEMORY.md)
- [Chronological development log and learning-story seeds](docs/DEVELOPMENT_LOG.md)
- [NCA-1.2 automatic feature discovery](docs/NCA_12_FEATURE_DISCOVERY.md)
- [NCA-1.3 controlled learner benchmark](docs/NCA_13_BENCHMARK.md)
- [NCA-1.4 multi-seed/noise robustness (English)](docs/NCA_14_ROBUSTNESS.md)
- [NCA-1.4 多随机种子与噪声鲁棒性实验（中文）](docs/NCA_14_ROBUSTNESS.zh-CN.md)
- [NCA-1.5a Chinese fact corpus and annotation protocol](docs/NCA_15A_CORPUS.md)
- [NCA-1.5a 中文事实语料与标注协议](docs/NCA_15A_CORPUS.zh-CN.md)
- [NCA-1.5b Conservative Chinese intent gate](docs/NCA_15B_INTENT.md)
- [NCA-1.5c Copula boundaries and context requirements](docs/NCA_15C_COPULA.md)
- [NCA-1.5d Context-supported nominal copula resolution](docs/NCA_15D_CONTEXT.md)
- [NCA-1.5e Adversarial context evidence evaluation](docs/NCA_15E_ADVERSARIAL.md)
- [NCA-1.5f Evidence provenance and key lifecycle](docs/NCA_15F_PROVENANCE.md)
- [NCA-1.5g Public-key signatures and anchored history](docs/NCA_15G_SIGNATURES.md)
- [NCA-1.5g 公钥证据签名与历史锚定](docs/NCA_15G_SIGNATURES.zh-CN.md)
- [NCA-1.5h Evidence lineage and source independence](docs/NCA_15H_LINEAGE.md)
- [NCA-1.5h 证据谱系与来源独立性](docs/NCA_15H_LINEAGE.zh-CN.md)
- [NCA-1.5i Signed evidence-lineage declarations](docs/NCA_15I_SIGNED_LINEAGE.md)
- [NCA-1.5i 带数字签名的证据谱系声明](docs/NCA_15I_SIGNED_LINEAGE.zh-CN.md)
- [NCA-1.5f 证据溯源与密钥生命周期](docs/NCA_15F_PROVENANCE.zh-CN.md)
- [NCA-1.5c 系词边界与上下文需求研究](docs/NCA_15C_COPULA.zh-CN.md)
- [NCA-1.5b 中文表达意图门控](docs/NCA_15B_INTENT.zh-CN.md)

Evaluation commands:
- NCA-2.0g rejection resampling and OOD geometry: `python -m experiments.evaluate_rejection_resampling`
- NCA-2.0c feature relevance: `python -m experiments.evaluate_feature_relevance`
- NCA-2.0e UNKNOWN rejection: `python -m experiments.evaluate_unknown_rejection`
- NCA-2.0f rejection calibration stability: `python -m experiments.evaluate_rejection_stability`
- NCA-2.0d feature robustness: `python -m experiments.evaluate_feature_robustness`
- Chinese parser: `python -m experiments.evaluate_chinese_corpus`
- Chinese intent: `python -m experiments.evaluate_chinese_intent`
- Copula boundaries: `python -m experiments.evaluate_copula_boundaries`
- Context resolution: `python -m experiments.evaluate_context_resolution`
- Adversarial context: `python -m experiments.evaluate_adversarial_context`
- Evidence provenance: `python -m experiments.evaluate_provenance`
- Ed25519 signatures: `python -m experiments.evaluate_signatures`
- HMAC/Ed25519 costs: `python -m experiments.compare_signature_costs`
- Cross-node checkpoint gossip: `python -m experiments.evaluate_checkpoint_gossip`
- Independent receipt-head anchors: `python -m experiments.evaluate_receipt_head_anchors`
- Finite trust root: `python -m experiments.evaluate_trust_root`
- Unsupervised concept formation: `python -m experiments.evaluate_concepts`
- Adversarial concept robustness: `python -m experiments.evaluate_concept_robustness`
- Evidence lineage: `python -m experiments.evaluate_lineage`
- Signed evidence lineage: `python -m experiments.evaluate_signed_lineage`
- Controlled learner benchmark: `python -m experiments.compare_learners`
- Robustness sweep: `python -m experiments.robustness_sweep`

## Run tests

Requires Python 3.11+. The core research modules use the standard library. Optional Ed25519 functionality uses the maintained `cryptography` package:

```bash
python -m pip install -r requirements-signatures.txt
python -m unittest discover -s tests -v
```

## Project map

- `docs/RESEARCH_PROTOCOL.md` — experiment rules and evaluation discipline.
- `docs/ARCHITECTURE.md` — single-core and subordinate-node boundaries.
- `nca/` — core implementation (introduced incrementally).
- `tests/` — deterministic regression tests.
- `.github/workflows/ci.yml` — automated tests on pushes and pull requests.

## License

No license has been selected yet. Until one is added, the repository is publicly readable but reuse is not granted by default.

- [NCA-1.5i Signed evidence-lineage declarations](docs/NCA_15I_SIGNED_LINEAGE.md)
- [NCA-1.5i 带数字签名的证据谱系声明](docs/NCA_15I_SIGNED_LINEAGE.zh-CN.md)
- [NCA-1.5j Independent witnesses and collection events](docs/NCA_15J_WITNESSES.md)
- [NCA-1.5j 独立见证者与采集事件](docs/NCA_15J_WITNESSES.zh-CN.md)

- [NCA-1.5k Persistent evidence ledger and external checkpoints](docs/NCA_15K_LEDGER.md)
- [NCA-1.5k 持久化证据账本与外部检查点](docs/NCA_15K_LEDGER.zh-CN.md)
- [NCA-1.5k scope and decision record](docs/NCA_15K_SCOPE.md)
- [NCA-1.5l Cross-node checkpoint gossip](docs/NCA_15L_CHECKPOINT_GOSSIP.md)
- [NCA-1.5l 跨节点检查点交换与历史回退检测](docs/NCA_15L_CHECKPOINT_GOSSIP.zh-CN.md)
- [NCA-1.5m 独立锚定节点回执链头](docs/NCA_15M_RECEIPT_HEAD_ANCHORS.zh-CN.md)
- [NCA-1.5n Finite trust root and witness-log anchoring](docs/NCA_15N_FINITE_TRUST_ROOT.md)
- [NCA-1.5n 有限信任根与见证日志锚定](docs/NCA_15N_FINITE_TRUST_ROOT.zh-CN.md)
- [NCA-2.0a Unsupervised concept formation](docs/NCA_20A_UNSUPERVISED_CONCEPTS.md)
- [NCA-2.0a 无标签观察形成概念](docs/NCA_20A_UNSUPERVISED_CONCEPTS.zh-CN.md)
- [NCA-2.0b Adversarial concept evaluation](docs/NCA_20B_ADVERSARIAL_CONCEPTS.md)
- [NCA-2.0b 概念形成对抗性评估](docs/NCA_20B_ADVERSARIAL_CONCEPTS.zh-CN.md)


## NCA-2.0h — Concept and calibration decomposition

The evaluator separates concept-structure changes from rejection-threshold changes using three controlled modes: refit both, freeze reference concepts and recalibrate, or refit concepts while freezing reference calibration. All modes now use an equal 80% training budget; the first full-pool reference attempt is retained as a preliminary method correction, not final evidence. It reports partition stability, prototype drift, coverage, selective accuracy, and OOD outcomes across four synthetic geometries. Production ConceptLearner remains unchanged.

Reproduce with `python -m unittest tests.test_rejection_decomposition -v` and `python -m experiments.evaluate_rejection_decomposition`.

Research notes: [English](docs/NCA_20H_REJECTION_DECOMPOSITION.md) · [中文](docs/NCA_20H_REJECTION_DECOMPOSITION.zh-CN.md)


### NCA-2.0h corrected findings

Equal-budget validation passed on the tested HEAD: 267 tests and 5/5 evaluator assertions; artifact ID 15568217512. At sigma 0.70, concept count averaged 6.90, partition Jaccard against the 80% reference averaged 0.632, and nearest-reference prototype drift averaged 0.412. Freezing concepts changed rejection outcomes, but no mode dominated: local density rejected all tested OOD while covering only about 31–33% of ambiguous known samples; prototype margin accepted 79–100% of OOD depending on geometry and mode. See the bilingual research notes for details and limitations.


### NCA-2.0h and NCA-2.0i

- [NCA-2.0h concept/calibration decomposition (English)](docs/NCA_20H_REJECTION_DECOMPOSITION.md)
- [NCA-2.0h 概念结构与拒绝校准分解（中文）](docs/NCA_20H_REJECTION_DECOMPOSITION.zh-CN.md)
- [NCA-2.0i label-free concept merge diagnostics (English)](docs/NCA_20I_LABEL_FREE_MERGE.md)
- [NCA-2.0i 无标签概念合并诊断（中文）](docs/NCA_20I_LABEL_FREE_MERGE.zh-CN.md)

NCA-2.0i's merge proposals use only fitted concept memberships and numeric geometry. Synthetic labels are scoring-only after proposals are fixed. Its primary threshold is predeclared at 1.5 and a full threshold sweep is retained. No production learner change is implied.


### NCA-2.0i measured results

Validated implementation HEAD `f4a4a81d6930392b28024647acab8492eca75ec5`: Push Run #424 and PR Run #425 succeeded; 271 tests, 4 dedicated tests, 7/7 evaluator assertions. Valid JSON artifact ID `15570081023`.

At primary threshold 1.5, the elongated single-source scenario improved pair F1 from 0.351 to 0.513 (recall 0.214 to 0.349) with no added false-positive pairs. Nearby distinct and well-separated controls were not merged. But overlapping distinct groups worsened from F1 0.934 to 0.911, with precision 0.888 and 792 false-positive pairs. Raising the threshold to 3.0 reduced F1 to 0.775. This is a clear reason not to add automatic concept merging to production. See bilingual notes for the full threshold sweep and limitations.

- [NCA-2.0j: Multi-signal merge diagnostics and abstention](docs/NCA_20J_MULTI_SIGNAL_MERGE.md) / [中文](docs/NCA_20J_MULTI_SIGNAL_MERGE.zh-CN.md)


### NCA-2.0k — independent-view evidence and abstention

NCA-2.0k adds a two-view synthetic experiment. Candidate pairs are generated from the primary view only; a second aligned view may contradict a candidate or expose overlap, but agreement is not treated as proof of shared identity. Four scenarios include an explicit non-identifiability control where distinct hidden labels have identical observable distributions. This remains evaluator-only; production `ConceptLearner` is unchanged.

- [NCA-2.0k: Independent-view evidence and abstention](docs/NCA_20K_MULTIVIEW_EVIDENCE.md) / [中文](docs/NCA_20K_MULTIVIEW_EVIDENCE.zh-CN.md)


### NCA-2.0l — Candidate discovery diagnostics

- [English protocol](docs/NCA_20L_CANDIDATE_DISCOVERY.md)
- [中文实验方案](docs/NCA_20L_CANDIDATE_DISCOVERY.zh-CN.md)
- Evaluator: `python -m experiments.evaluate_candidate_discovery`
- Scope: 1,792 deterministic synthetic fits across separation, noise, and learner distance-threshold sweeps. Candidate proposals remain label-free; hidden labels are post-fit diagnostics only. Production ConceptLearner remains unchanged.


## Latest research status — NCA-2.0l

NCA-2.0l completed a 1,792-fit synthetic candidate-discovery diagnostic. Exact-head Push and PR CI both passed (HEAD `798c9a7aafdcbe0be17c59b7ba71a5e7d2c790f9`). The sweep found strong threshold/noise sensitivity, rising unassigned observations under noise, and cross-hidden-label candidate proposals. This is a diagnostic, not held-out generalization or semantic understanding; production concept learning and automatic merging remain unchanged. See [English protocol/results](docs/NCA_20L_CANDIDATE_DISCOVERY.md), [中文协议/结果](docs/NCA_20L_CANDIDATE_DISCOVERY.zh-CN.md), and [PR #24](https://github.com/xinghunbuxiu/nca/pull/24).


## Latest research status — NCA-2.0m

NCA-2.0m adds an evaluator-only multi-view cluster-integrity diagnostic. The primary view forms concepts; a secondary view can expose an internal geometric split, missing coverage, or insufficient support. A lack of split signal is explicitly not proof of purity. Production ConceptLearner remains unchanged. See [English protocol](docs/NCA_20M_MULTIVIEW_CLUSTER_INTEGRITY.md) and [中文协议](docs/NCA_20M_MULTIVIEW_CLUSTER_INTEGRITY.zh-CN.md).

- NCA-2.0m multi-view cluster integrity: `python -m experiments.evaluate_multiview_cluster_integrity`

- [NCA-2.0n secondary-view geometry stress (English)](docs/NCA_20N_SECONDARY_VIEW_GEOMETRY_STRESS.md)
- [NCA-2.0n 第二视角几何压力测试（中文）](docs/NCA_20N_SECONDARY_VIEW_GEOMETRY_STRESS.zh-CN.md)
- NCA-2.0n geometry stress: `python -m experiments.evaluate_secondary_view_geometry_stress`

- [NCA-2.0o density-gap corroboration (English)](docs/NCA_20O_DENSITY_AWARE_SPLIT_ABSTENTION.md)
- [NCA-2.0o 密度间隙佐证与分裂弃权（中文）](docs/NCA_20O_DENSITY_AWARE_SPLIT_ABSTENTION.zh-CN.md)
- NCA-2.0o density-aware split abstention: `python -m experiments.evaluate_density_aware_split_abstention`

- [NCA-2.0p held-out density-gap validation (English)](docs/NCA_20P_HELDOUT_GAP_VALIDATION.md)
- [NCA-2.0p 密度间隙佐证留出集验证（中文）](docs/NCA_20P_HELDOUT_GAP_VALIDATION.zh-CN.md)
- NCA-2.0p held-out validation: `python -m experiments.evaluate_heldout_gap_validation`

- [NCA-2.0q structured attribute evidence (English)](docs/NCA_20Q_STRUCTURED_ATTRIBUTE_EVIDENCE.md)
- [NCA-2.0q 结构化属性证据与语义身份边界（中文）](docs/NCA_20Q_STRUCTURED_ATTRIBUTE_EVIDENCE.zh-CN.md)
- NCA-2.0q structured attribute evidence: `python -m experiments.evaluate_structured_attribute_evidence`



## NCA-2.0q historical status

NCA-2.0q exact HEAD 58f0b19a97bb1df8bf254042a01552011e45fede passed Push Run #46848545873 and PR Run #46848555218 (320 full tests, 8 focused tests, 6/6 evaluator assertions). The 56-dataset / 63,168-pair artifact shows that supplied structured attributes can complement geometry on two designed disagreement controls, but identical observable attributes across different hidden groups remain non-identifiable (0.489 attribute accuracy with 576 false SAME candidates per dataset). Missing fields correctly abstain; noisy fields trade coverage for errors. Production ConceptLearner unchanged. See bilingual NCA-2.0q protocol and PR #29.



## NCA-2.0r — Lineage-aware attribute evidence

NCA-2.0r reuses the existing evidence-lineage graph to test whether copied publishers are incorrectly counted as independent support. COPY records inherit declared origin roots; UNKNOWN ancestry remains unresolved; multiple declared roots are never described as proven independence. The spoofed-source-identity control demonstrates the limits of source IDs alone. Production lineage and ConceptLearner remain unchanged.

- [English protocol](docs/NCA_20R_LINEAGE_AWARE_ATTRIBUTE_EVIDENCE.md) / [中文协议](docs/NCA_20R_LINEAGE_AWARE_ATTRIBUTE_EVIDENCE.zh-CN.md)
- Evaluator: `python -m experiments.evaluate_lineage_aware_attribute_evidence`



## NCA-2.0r measured result — lineage-aware attribute evidence

NCA-2.0r exact HEAD 1c5de99d7611d6a82554d88615fb004b5c3d6693 passed Push Run #46850325583 and PR Run #46850339485 (328 full tests, 8 focused tests, 8/8 evaluator assertions). Both artifacts were downloaded and parsed (Push #15588703059; PR #15587748759). Across 64 cases, COPY reposts were correctly reduced to one declared origin despite three publishers; unknown lineage, conflicts, and missing fields produced separate UNKNOWN states. A spoofed-source-ID control demonstrated that two declared roots can still belong to one actual actor, so independence remains unproven. Production lineage and ConceptLearner unchanged. See bilingual NCA-2.0r protocol and PR #31.



## NCA-2.0s — Conflict-aware evidence fusion

NCA-2.0s tests conservative fusion of geometry, structured attributes, and declared lineage. A candidate is emitted only when geometry and attributes agree and lineage is complete; channel disagreement becomes EVIDENCE_CONFLICT, while missing or untrusted lineage remains UNKNOWN. The evaluator includes a paired control where independent sources and spoofed source IDs have identical observable declarations but different evaluator-only realities.

- [English protocol](docs/NCA_20S_CONFLICT_AWARE_EVIDENCE_FUSION.md) / [中文协议](docs/NCA_20S_CONFLICT_AWARE_EVIDENCE_FUSION.zh-CN.md)
- Evaluator: `python -m experiments.evaluate_conflict_aware_evidence_fusion`



## NCA-2.0s measured result — conflict-aware evidence fusion

NCA-2.0s exact HEAD 62c4a9ed41a810422e27b62c2098b5527a1dcdb2 passed Push Run #46851794864 and PR Run #46851817204 (337 full tests, 9 focused tests, 9/9 evaluator assertions). Both artifacts were downloaded and parsed (#15589237169, #15589151834). Across 88 cases, fusion candidate coverage was 54.5% and accuracy among candidates 66.7%, with 16 false SAME and zero false DIFFERENT. It abstained on channel disagreement, missing/unknown lineage and conflicts, but attribute collision and spoofed source IDs still caused 8/8 false SAME candidates each. Identical observables with different hidden realities produced identical outputs. No production modules changed. See bilingual NCA-2.0s protocol and PR #32.



## NCA-2.0t — Exhaustive fusion state-machine validation

NCA-2.0t exhausts all 48 combinations of geometry, attribute, and lineage statuses against an independent decision-table specification, then checks 1,000 seeded fuzz combinations. It validates the NCA-2.0s policy implementation, not evidence truth or semantic understanding.

- [English protocol](docs/NCA_20T_FUSION_STATE_MACHINE_VALIDATION.md) / [中文协议](docs/NCA_20T_FUSION_STATE_MACHINE_VALIDATION.zh-CN.md)
- Evaluator: `python -m experiments.evaluate_fusion_state_machine_validation`



## NCA-2.0t validated — exhaustive fusion state machine

Exact HEAD 53be721b66da16de159b7ee3e4c4ce7f42581a63 passed Push/PR CI (345 full tests, 8 focused tests, 73/73 workflow steps each). The 48-state matrix matched an independent specification with zero mismatches; 1,000 seeded fuzz cases and all 8 assertions passed. Both artifacts were downloaded and matched. This validates software policy execution only, not evidence truth or source independence. See bilingual NCA-2.0t docs and PR #33.



## NCA-2.0u — Correlated upstream evidence stress

NCA-2.0u tests how false consensus changes when geometry and attribute channels have correlated errors but fixed marginal error rates. It uses 10 seeds × 5 correlation settings × 2,000 pairs (100,000 total), with 12% error per channel and 5% missingness. The synthetic model is not a real-world error estimate.

- [English protocol](docs/NCA_20U_CORRELATED_EVIDENCE_STRESS.md) / [中文协议](docs/NCA_20U_CORRELATED_EVIDENCE_STRESS.zh-CN.md)
- Evaluator: `python -m experiments.evaluate_correlated_evidence_stress`


## NCA-2.0u measured result — correlated errors amplify false consensus

Exact HEAD `a4d4ccd6d05029fad940a8feb280ec8968029748` passed Push CI #46856008292 and PR CI #46856014830: 353 full tests, 8 focused tests, and 8/8 evaluator assertions on each workflow. Push artifact #15591626113 and PR artifact #15591876160 were downloaded and byte-matched. Across 100,000 synthetic pairs, with both channel marginals held near 12%, false consensus increased from 1.25% at rho=0 to 10.91% at rho=1 (8.73×). Candidate coverage increased from 71.09% to 90.37%, while candidate accuracy fell from 98.24% to 87.93%. This is synthetic sensitivity evidence, not a real-world error estimate; complete declared lineage does not prove source independence. Production fusion and learning modules remain unchanged. PR #34 remains open/unmerged.

- [NCA-2.0u measured protocol (English)](docs/NCA_20U_CORRELATED_EVIDENCE_STRESS.md) / [中文实测协议](docs/NCA_20U_CORRELATED_EVIDENCE_STRESS.zh-CN.md)


## NCA-2.0v — Cross-layer observational indistinguishability

NCA-2.0v is the next protocol-design stage. It extends the existing NCA-2.0r/s indistinguishability controls across signed lineage, dual-signed collection events, ledger/checkpoint chains, gossip receipts, receipt-head attestations, and the finite trust root. The paired worlds must have byte-identical verifier inputs but different evaluator-only hidden governance/dependency maps; all verifier outputs must remain identical and independence must remain unproven.

- [English protocol](docs/NCA_20V_CROSS_LAYER_OBSERVATIONAL_INDISTINGUISHABILITY.md) / [中文协议](docs/NCA_20V_CROSS_LAYER_OBSERVATIONAL_INDISTINGUISHABILITY.zh-CN.md)
- Status: bilingual protocol, deterministic cross-layer evaluator, tampering controls, focused tests, and CI integration are committed. Final documentation HEAD ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa passed Push CI #46879022490 and PR CI #46879031874 (77/77 steps each; 363 full tests; 10 focused tests). Push and PR result artifacts were downloaded and parsed; embedded JSON SHA-256 matched.
- No production modules changed.


## NCA-2.0v measured result

On final documentation HEAD ea72230ddc1fc3044fb3e5dbf6288a97477ea1aa, Push CI #46879022490 and PR CI #46879031874 both passed (77/77 steps each; 363 full tests and 10 focused tests each). Push artifact #15602258352 and PR artifact #15601599770 were downloaded and parsed; embedded JSON SHA-256 matched. Byte-identical input rate 100%, output invariance 100%, protocol validation coverage 100%, independence verification coverage 0%, independence-unproven 6/6, false independence assertions 0. PR #36 targets the still-open NCA-2.0u branch; PR #34 and PR #36 remain unmerged.


Next research is protocol design only: test whether verifier-initiated acquisition challenges add meaningful observable evidence under explicit adversary tiers, and preserve UNKNOWN when a shared controller can produce the same visible transcript. No third vote channel or production fusion/learning change is authorized by this research direction.


## NCA-2.0w — Verifier-initiated acquisition challenge

- [English research protocol](docs/NCA_20W_ACQUISITION_CHALLENGE.md) / [中文研究协议](docs/NCA_20W_ACQUISITION_CHALLENGE.zh-CN.md)
- Evaluator-only design: compare current witness baseline, verifier-issued challenge binding, and commit-before-reveal. No production modules changed.


## NCA-2.0x — First integrated symbolic cognition cycle

- [English protocol](docs/NCA_20X_COGNITIVE_CYCLE.md) / [中文协议](docs/NCA_20X_COGNITIVE_CYCLE.zh-CN.md)


## NCA-2.0x and NCA-2.0y — integrated cognition and held-out checks

NCA-2.0x connects a bounded explicit Chinese observation-to-memory-to-inference loop with counter-evidence, UNKNOWN/CONFLICT, and snapshot/restore. NCA-2.0y checks two-hop symbolic composition on held-out entity names and audits source/evidence preservation in proof paths. Both reuse the existing two inference rules; neither demonstrates unrestricted language learning or general intelligence.

- [NCA-2.0x cognitive cycle (English)](docs/NCA_20X_COGNITIVE_CYCLE.md) / [中文](docs/NCA_20X_COGNITIVE_CYCLE.zh-CN.md)
- [NCA-2.0y held-out composition and provenance (English)](docs/NCA_20Y_HELDOUT_COMPOSITION_PROVENANCE.md) / [中文](docs/NCA_20Y_HELDOUT_COMPOSITION_PROVENANCE.zh-CN.md)
- NCA-2.0y evaluator: python -m experiments.evaluate_heldout_composition_provenance


## NCA-3.0-LEXICON-01 — Bilingual lexical memory baseline

- [Experiment archive](experiments/NCA-3.0-LEXICON-01/README.md)
- Starter data: `data/lexicon/starter_zh_en.json` (NCA-authored CC0 seed; not a full dictionary)
- Offline CLI: `python -m nca.lexical_learning --data data/lexicon/starter_zh_en.json`
- Scope: bilingual term lookup, explicit Chinese character-to-word indexing, English spelling, and UNKNOWN for missing terms. This is a lexical memory baseline, not autonomous language learning.


## NCA-3.0 — User-directed language learning

- [中文研究设计：从“学习中文”任务到文章中的字、词、句、篇章学习](docs/NCA_3_0_USER_DIRECTED_LANGUAGE_LEARNING.zh-CN.md)
- Defines the deployed interaction goal: users issue learning tasks in natural language; NCA ingests articles, preserves source spans, forms lexical/syntactic/discourse hypotheses, tests them on held-out material, and reports verified/uncertain/unknown outcomes.
- This is a research target and staged plan, not an implemented capability claim.


## NCA-3.0 — Cognition and Learning foundations

- [认知与学习基础研究基线](docs/NCA_3_0_COGNITION_AND_LEARNING_FOUNDATION.zh-CN.md)
- Core decision: cognition and learning are domain-general foundations; language, mathematics, article reading, and problem solving are tasks built on them, not hard-coded domain modules.
- Separates the learning protocol (how to learn), user task (what to learn), and materials/experience (from where to learn). A system instruction is a process scaffold, not proof that the capability exists.
- Status: architecture/protocol baseline only. No general learning cycle implementation or open-domain capability is claimed.
\n\n## NCA-3.0-COGNITION-FOUNDATION-01 — Raw observations and candidate representations\n\n- [Experiment archive](experiments/COGNITION-FOUNDATION-01/README.md)\n- Implementation: `nca/cognition.py`; focused tests: `tests/test_cognition.py`.\n- Preserves raw input separately from caller-supplied candidate spans; validates source references, exact Unicode code-point spans, content hashes, and strict snapshot restoration.\n- This is a data-integrity scaffold only. It does not discover semantic representations or demonstrate autonomous cognition.\n

### COGNITION-FOUNDATION-01 — CI correction

- Permanent failure record: `experiments/COGNITION-FOUNDATION-01/CI-FAILURE-01.md`.
- Fix: append-only representation identity is checked before validating a reused ID's changed payload. New IDs still require complete source-span/status validation.
- The fix is awaiting CI on the latest branch head; the prior failure remains archived.


### COGNITION-FOUNDATION-02 — Candidate structure discovery

- [实验协议](docs/COGNITION_FOUNDATION_02_CANDIDATE_DISCOVERY.zh-CN.md)
- Studies domain-neutral repeated-substring and context-pattern candidates from raw observations, with source spans, overlapping alternatives, negative controls, hidden evaluator labels, and held-out compositions.
- Protocol only: no algorithm or result is claimed. Implementation is gated on FOUNDATION-01 full-suite CI verification.


### COGNITION-FOUNDATION-02 — Raw candidate discovery implementation

- [Experiment archive](experiments/COGNITION-FOUNDATION-02/README.md)
- [Permanent CI failure record](experiments/COGNITION-FOUNDATION-02/CI-FAILURE-01.md)
- Implementation: `nca/candidate_discovery.py`; tests: `tests/test_nca3_candidate_discovery.py` and `tests/test_cognition_foundation_02.py`.
- First implementation is a repeated-substring frequency baseline with exact spans and context diagnostics only. Synthetic evaluator keeps hidden motif spans separate from discoverer input. CI status pending after fixture correction.


- FOUNDATION-02 baseline outcome: `experiments/COGNITION-FOUNDATION-02/BASELINE-RESULT-01.md` (high recall, low precision; quality failure).
- Subsequent independent-observation support-threshold sweep is under CI; evaluator API test import failure is archived in `experiments/COGNITION-FOUNDATION-02/CI-FAILURE-02.md`.


### FOUNDATION-02 source-diversity stress

- Protocol: `experiments/COGNITION-FOUNDATION-02/SOURCE-DIVERSITY-01.md`.
- Adds `min_distinct_sources` to candidate filtering and sweeps source support from 1 to 8. Synthetic sources are partitions from one generator, not independent authorities. CI is running.


- Source-diversity sweep result: `experiments/COGNITION-FOUNDATION-02/SOURCE-DIVERSITY-RESULT-01.md` (synthetic source partitions; threshold-sensitive, no real-world independence claim).


- Exact-copy source spoofing result: `experiments/COGNITION-FOUNDATION-02/COPY-ATTACK-RESULT-01.md` (byte-identical clones rejected by content-hash diversity; no paraphrase detection claim).


- Near-duplicate content-family experiment: `experiments/COGNITION-FOUNDATION-02/NEAR-DUPLICATE-01.md` (character-shingle Jaccard; surface heuristic only; CI pending).


- Near-duplicate content-family result: `experiments/COGNITION-FOUNDATION-02/NEAR-DUPLICATE-RESULT-01.md` (controlled attack rejected; unrelated control retained; no semantic deduplication claim).


- Content-family adversarial failure experiment: `experiments/COGNITION-FOUNDATION-02/CONTENT-FAMILY-ADVERSARIAL-01.md` (shared-template false merge, low-overlap paraphrase miss, and transitive-chain risk; CI pending).


- Content-family adversarial result: `experiments/COGNITION-FOUNDATION-02/CONTENT-FAMILY-ADVERSARIAL-RESULT-01.md` (three failure modes reproduced; confirms surface-similarity limits).


- COGNITION-FOUNDATION-03 competing hypotheses and evidence records: `experiments/COGNITION-FOUNDATION-03/README.md` (append-only candidate hypotheses; no autonomous inference claim).


- COGNITION-FOUNDATION-03 discriminating test ranking: `nca/active_testing.py` (ranks caller-provided proposals by prediction disagreement; not autonomous test generation).



### COGNITION-FOUNDATION-05 — Bounded learner-generated hypotheses

- Implementation: `nca/induction.py`; tests: `tests/test_induction.py`.
- The learner enumerates fitting modulo-residue and one-cut threshold rules from integer input/output observations, then derives probes from candidate prediction disagreement.
- End-to-end controlled experiment: `experiments/run_cognition_foundation_05.py`; archive: `experiments/COGNITION-FOUNDATION-05/README.md`.
- Explicit limit: the hypothesis grammar is researcher-defined and narrow. This is not open-domain or natural-language autonomous learning.


### SEGMENTATION-03 — hypothesis-preserving candidate store

- Integration: `nca/segmentation03_hypotheses.py` joins candidate occurrences with occurrence-scoped feedback without collapsing overlaps or deleting discovery evidence.
- Permanent result: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-HYPOTHESIS-STORE-GATE-01.md`.
- Exact workflow: `47478138246`, job `145542376203`, tested commit `6b0114247a3a66f7fd6b602d0467204843ce0aed`; 49/49 tests passed.
- Same-surface cross-context judgments remain CONTEXT_DEPENDENT; same-occurrence disagreement remains CONFLICT; UNSURE remains UNKNOWN. Snapshot/restore retains candidates, overlap, discovery evidence, and feedback history.
- This is protocol integration only. Autonomous candidate discovery, segmentation learning, lexical grounding, and semantic transfer remain unproven. Final-heldout remains sealed.


### SEGMENTATION-03 — learner proposal contract v1

- Contract: `nca/segmentation03_proposal.py`; tests: `tests/test_segmentation03_proposal.py`.
- Proposals are bound to the exact public raw-observation corpus by canonical SHA-256 digest. They contain candidate surfaces, exact occurrence spans, and evidence references into public source spans. Overlapping/nested hypotheses remain legal; empty proposal is a legal abstention.
- Validator rejects hidden/extra fields, digest mismatch, unknown IDs, invalid spans, source/surface mismatch, duplicate candidate/evidence/occurrence IDs, unsupported evidence kinds, and missing evidence references.
- Permanent report: `experiments/NCA-3.0-LEXICON-02/SEGMENTATION-03-PROPOSAL-CONTRACT-GATE-01.md`.
- Exact workflow: `47483316912`, job `145559076001`, tested commit `e9a57f8c5412ff247384dc88155b0a66d17e507a`; 60/60 tests passed and the existing validation-only gates completed.
- Protocol validation only. No actual learner is connected yet; no autonomous discovery, segmentation, lexical grounding, or semantic transfer claim. Final-heldout remains sealed.
