# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0l-candidate-discovery-diagnostics`  
**Current PR:** [PR #24](https://github.com/xinghunbuxiu/nca/pull/24) — open, unmerged.  
**Exact tested HEAD:** `798c9a7aafdcbe0be17c59b7ba71a5e7d2c790f9`.  
**Push Run #46824936704:** success — https://github.com/xinghunbuxiu/nca/actions/runs/46824936704  
**PR Run #46824952910:** success — https://github.com/xinghunbuxiu/nca/actions/runs/46824952910  
**Artifact:** `nca-2-0l-candidate-discovery-results`, ID `15577685592`; 1,792 fits; 7/7 evaluator assertions; valid JSON.  
**PR policy:** keep PRs open and unmerged unless explicitly asked to merge.

## Active result — NCA-2.0l

Candidate discovery is threshold/noise-sensitive. Across 1,792 fits, mean candidates/fit = 0.632; 674 cross-hidden-label candidate pairs appeared in 475 fits. Mean unassigned observations (48 per fit) rose from 0.04 at sigma .004 to 21.57 at sigma .20. At separation 0, all candidates were cross-hidden-label, demonstrating the non-identifiability control. Average same-data F1 gains after candidate merging are not held-out evidence and do not justify automatic merging. Production `nca/concepts.py` remains unchanged.

## Next action

Investigate explicit cluster states—pure fragments, mixed clusters, and insufficient-support/unassigned—and evaluate cluster-level UNKNOWN/abstention on held-out seeds and adversarial overlap. Report false-merge reduction and coverage/repair loss together. Do not select a universal threshold or enable production auto-merge from this sweep.

---

# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0k-multiview-evidence-abstention`  
**Base:** NCA-2.0j branch HEAD `4b1eada17b177fc26dceeafabb6c5f76b2f5f171` (PR #22 remains open/unmerged).  
**Current implementation HEAD before handoff/docs:** `a23422a748322f128d88cda205eb0a7783aab370` (CI pending).  
**Current phase:** NCA-2.0k independent-view evidence and abstention.  
**Validation status:** no numerical results claimed until exact-HEAD Push and PR CI, evaluator assertions, and artifact are checked.  
**PR policy:** keep all PRs open and unmerged unless explicitly asked to merge.

## NCA-2.0k research question

Can an independently generated second observation view falsify a merge candidate without treating non-separation as proof of shared identity?

- Four synthetic scenarios × eight deterministic seeds.
- Primary view alone forms concepts and generates mutual-nearest candidate pairs.
- Secondary view reports normalized gap and cross-neighbor bridge support.
- Evidence is tri-state/abstaining: contradicted by second view, overlapping/non-identifiable, or no contradiction but not proof; missing evidence remains unresolved.
- Explicit control: distinct hidden labels with identical observable distributions in both views.
- Hidden labels are used only after candidate/evidence decisions are fixed for scoring.
- Production `nca/concepts.py` remains unchanged. No positive identity certificate and no automatic production merge.
- Full experiment, tests, bilingual protocol docs, workflow artifact upload, README, and durable handoff updates are on this branch.
- Workflow branch filters include this branch for both push and pull_request; earlier inspection caught and corrected the PR-filter omission before validation.

---

# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Current research branch:** `research/nca-2-0j-multi-signal-merge-abstention`  
**Current tested HEAD:** `34ce9a523113aff33cf790237ae6c89e0b05f348`.  
**Push Run #46811311934:** success — https://github.com/xinghunbuxiu/nca/actions/runs/46811311934  
**PR Run #46811318139:** success — https://github.com/xinghunbuxiu/nca/actions/runs/46811318139  
**Validation:** full suite 275/275; dedicated NCA-2.0j tests 4/4; evaluator assertions 5/5.  
**NCA-2.0j artifact:** `nca-2-0j-multi-signal-merge-abstention-results`, ID `15570528019`.  
**Current PR:** [PR #22](https://github.com/xinghunbuxiu/nca/pull/22) — open, unmerged.  
**Previous PR #21:** [NCA-2.0i](https://github.com/xinghunbuxiu/nca/pull/21) — open, unmerged.  
**Base HEAD:** `0fbcc4014cdd25ec06c2dbd0cda2b9c4cff1ab7a`; its Push Run #428 and PR Run #429 succeeded.  
**PR policy:** Keep all PRs open and unmerged unless the user explicitly asks to merge.

## Active research — NCA-2.0j measured conclusion

- Tested four synthetic scenarios × eight deterministic seeds.
- Geometry-only improves elongated-fragmentation F1 0.363→0.531 but worsens overlapping-distinct F1 0.850→0.778 (false-positive pairs 782→2,534).
- Two-of-three consensus still worsens overlap F1 to 0.844 and does not repair elongated fragmentation.
- All-three conservative abstention adds no false-positive pairs over baseline, but makes no elongated repair proposals. Safety improves only by abstaining; recall/coverage does not.
- No evidence supports automatic production merge. Keep `nca/concepts.py` unchanged; expose unresolved/abstain rather than force merges.
- Auxiliary signals are not proven independent or truthful. Synthetic numeric results do not demonstrate semantic understanding or general intelligence.
- Exact current tested HEAD and CI evidence are listed above. Documentation-only handoff commit may follow; do not replace the tested code SHA with an unverified claim.

A documentation-update attempt initially overwrote historical state/log/memory content. The complete original files from base HEAD `0fbcc4014cdd25ec06c2dbd0cda2b9c4cff1ab7a` were restored before the tested HEAD; the correction is preserved in DEVELOPMENT_LOG. All earlier milestone records remain present.

---

---

# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Current research branch:** `research/nca-2-0i-label-free-concept-merge-diagnostics`  
**Current branch HEAD:** `47ac11b416f692720fa9c39aa1245ff8c837f8fa` (measured-results documentation/handoff commit; exact-HEAD CI pending).  
**Validated NCA-2.0i implementation HEAD:** `f4a4a81d6930392b28024647acab8492eca75ec5` (Push Run #424 and PR Run #425 succeeded).  
**Base branch:** `research/nca-2-0h-concept-calibration-decomposition`, base HEAD `2cf79cd6da2d3a739dfee1ec57af79d5f4c53f01`.  
**Latest research PR:** [PR #21](https://github.com/xinghunbuxiu/nca/pull/21) — open, unmerged, mergeable.  
**Previous PR #20:** [NCA-2.0h](https://github.com/xinghunbuxiu/nca/pull/20) — open, unmerged.  
**NCA-2.0i Push Run #424:** https://github.com/xinghunbuxiu/nca/actions/runs/46808452718 — success.  
**NCA-2.0i PR Run #425:** https://github.com/xinghunbuxiu/nca/actions/runs/46808458150 — success.  
**Validation:** 271/271 full repository tests, 4/4 NCA-2.0i tests, 7/7 evaluator assertions.  
**NCA-2.0i artifact:** `nca-2-0i-label-free-merge-diagnostics-results`, ID `15570081023`; valid JSON.  
**PR policy:** Keep all PRs open and unmerged unless the user explicitly asks to merge. Do not merge PRs #1–#21.

> Historical sections below preserve earlier milestone records. For the active branch, HEAD, and next action, this handoff block takes precedence over older historical status text.

## Active research — NCA-2.0i

- Question: can a label-free geometric diagnostic identify accidental fragmentation without merging genuinely distinct nearby concepts?
- Proposal: mutual-nearest concept pair; minimum cross-member gap divided by the larger median within-concept nearest-neighbor spacing; primary threshold 1.5; sweep 0.75, 1.0, 1.5, 2.0, 3.0.
- Four synthetic cases × eight deterministic seeds: elongated single source concept, nearby distinct concepts, overlapping distinct concepts, and well-separated negative control.
- Primary threshold results: elongated source concept baseline 4.625 concepts; pair F1 0.351 → 0.513, recall 0.214 → 0.349, precision 1.0, no added false-positive pairs. Nearby distinct and well-separated controls: no proposals. Overlapping distinct groups: F1 0.934 → 0.911, precision 0.888, recall 0.937 → 0.956, 792 false-positive pairs.
- Higher thresholds make the overlap failure worse: at threshold 3.0, F1 falls to 0.775 and false-positive pairs total 2,928.
- Hidden labels are used only for post-proposal pairwise scoring; proposal code sees only concepts and numeric observations.
- Production `nca/concepts.py` remains unchanged. The heuristic is geometric, not semantic.
- First artifact `15569532287` had an invalid literal backslash-n suffix; this output-format failure is preserved. Final artifact `15570081023` is valid JSON.
- Exact implementation HEAD `f4a4a81d6930392b28024647acab8492eca75ec5`: Push Run #424 and PR Run #425 passed; 271 tests, 4 dedicated tests, 7/7 assertions.
- PR #21 remains open/unmerged. Next: do not promote this heuristic to production. NCA-2.0j should investigate whether multiple independent, label-free signals (local density continuity, cross-boundary support, resampling stability, and feature-space robustness) can reduce false merges; if they cannot, retain explicit AMBIGUOUS/UNRESOLVED rather than auto-merge.

## Session startup checklist

1. Read this active handoff.
2. Read the latest NCA-2.0h section in DEVELOPMENT_MEMORY and DEVELOPMENT_LOG.
3. Verify branch HEAD, PR state, exact-HEAD Actions, tests, and result artifact.
4. Continue with the smallest falsifiable experiment; do not merge PRs.

## NCA-1.5n — Finite trust root (implemented; CI passed)

- Module: `nca/trust_root.py`.
- Tests: `tests/test_trust_root.py` (16 mechanism tests).
- Evaluator: `experiments/evaluate_trust_root.py` (6 assertions).
- Bilingual docs: `docs/NCA_15N_FINITE_TRUST_ROOT.md`, `docs/NCA_15N_FINITE_TRUST_ROOT.zh-CN.md`.
- Development protocol updated in `docs/DEVELOPMENT_MEMORY.md`; detailed research record in `docs/DEVELOPMENT_LOG.md`.
- An operator-pinned offline Ed25519 root key anchors witness-log heads. The root log can anchor multiple witness identities independently.
- Root-key rotation is authorized by the active key and binds the successor key ID and exact public key. Old-key signatures after rotation are rejected.
- Retained root-head copies are compared against the presented root log. A match means equality with the supplied copy only, not proof that no newer statement exists elsewhere.
- A witness chain is compared at the exact anchored sequence. A fork at that sequence is rejected even if the presented chain has a newer tail.
- Run #199 verified the exact implementation HEAD above: 222 tests passed, all historical experiment steps passed, and the NCA-1.5n evaluator passed.
- Reports retain `rollback_proven=false`, `independence_proven=false`.

### NCA-1.5n limitations

- The initial root-key pin, public-key registry, real-world identity mapping, and private-key custody are operator trust inputs.
- Root-head copies do not prove global latestness or organizational independence.
- If the root key is lost/compromised without a usable backup or pre-enrolled recovery key, a new trust epoch must be established out of band; cryptographic continuity cannot be invented.
- No public transparency service, cross-organization protocol, trusted timestamp, quorum, consensus, Byzantine fault tolerance, secure hardware custody, automated recovery quorum, or FactMemory integration.

## NCA-1.5m — Independent retainer receipt-head anchoring

- Branch: `research/nca-1-5m-receipt-head-anchors`.
- PR #11: https://github.com/xinghunbuxiu/nca/pull/11 (open/unmerged; base NCA-1.5l).
- Verified HEAD: `7ff2001a0afd1a6d564cbcb19ba5525806d9ca22`.
- Run #170 success: https://github.com/xinghunbuxiu/nca/actions/runs/46654217471.
- 206 unit tests and NCA-1.5m evaluator 3/3 passed.

## Previous verified baseline

- NCA-1.5l HEAD: `4bb9b587b1571fefd4bc4864dc39f8362abae82f`; Run #158 success.
- Last verified main HEAD: `66299643fe96305dad263df5dca4a4f519fde7cd`; Run #78 success.
- PRs #1–#10 remain open/unmerged. PR #11 and #12 are also open/unmerged.

## Next stage — NCA-2.0 core cognitive model

NCA-1.5n establishes a finite trust boundary. Do not keep adding witness layers unless a concrete deployment failure justifies it. The core cognition phase is now active. NCA-2.0a and 2.0b are the first concept formation experiments. The next research phase should move toward the minimum cognitive loop:

1. Raw observations as input, without manually supplied feature labels where possible.
2. Candidate concept formation and stable concept identity.
3. Relation discovery from examples, with explicit counterexamples.
4. Competing hypothesis generation and complexity control.
5. Prediction on unseen observations.
6. Verification, contradiction handling, and revision of internal knowledge.
7. Active selection of the next observation or experiment.

Start with a tiny controlled environment and measure concept accuracy, relation precision/recall, held-out prediction, coverage, sample efficiency, CPU time, and memory. No pretrained foundation model and no external LLM API. Do not call correlations causal discoveries or narrow synthetic success general intelligence. Do not build a chat interface first.





## NCA-2.0c — Unsupervised feature relevance and measurement geometry

- PR #15: https://github.com/xinghunbuxiu/nca/pull/15 (open/unmerged; base NCA-2.0b branch).
- Branch: `research/nca-2-0c-unsupervised-feature-relevance`.
- Evaluator: `experiments/evaluate_feature_relevance.py`; tests: `tests/test_feature_relevance.py` (6 tests); evaluator assertions: 6.
- Bilingual docs: `docs/NCA_20C_FEATURE_RELEVANCE.md`, `docs/NCA_20C_FEATURE_RELEVANCE.zh-CN.md`.
- Production `ConceptLearner` unchanged; raw, training-only z-score, training-only robust scaling, correlation redundancy pruning, and variance-ranking controls are evaluator-only.
- PR Run #264 and push Run #263 success on HEAD `69ea8882d8a56a1bebb4beef8fc3e9b19ad31449`; 246 unit tests and 6 evaluator assertions passed.
- Artifact `nca-2-0c-feature-relevance-results`, ID `15499101877`.
- Held-out pairwise distance AUC in the fixed synthetic scenarios: robust scaling 1.0 on all four; raw 0.470/1.000/0.568/1.000; z-score 0.733/1.000/0.725/0.999; high-variance top-3 fails on high-variance-noise data (0.626); correlation pruning reduces the redundant scenario from 5 to 3 dimensions while preserving AUC 1.0.
- One fixed seed only; no universal feature relevance or semantic claim.
- Initial test failure at noise sigma 0.008 yielded AUC 0.893; the control noise was reduced to 0.003 to establish the intended low-variance-but-separable counterexample. Historical failed runs remain in Actions.
- Next: NCA-2.0d multi-seed, heavy-tail, outlier, correlated-noise, dimensionality-growth, and drift robustness.

## NCA-2.0b — Adversarial concept evaluation (implemented; CI passed)

- PR #14: https://github.com/xinghunbuxiu/nca/pull/14 (open/unmerged; base is NCA-2.0a PR #13 branch).
- Evaluator: `experiments/evaluate_concept_robustness.py`; tests: `tests/test_concept_robustness.py` (4); evaluator assertions: 8.
- Bilingual docs: `docs/NCA_20B_ADVERSARIAL_CONCEPTS.md` and `docs/NCA_20B_ADVERSARIAL_CONCEPTS.zh-CN.md`.
- Production learner was deliberately not modified; training-only z-score is an evaluator comparator only.
- PR Run #232 and push Run #231 passed; 240 repository tests passed.
- Base control: 4 concepts for 3 hidden groups; pairwise precision 1.0, recall 0.878; held-out 30/30 correct.
- 1,000x scale change: raw metric yielded zero concepts and all 30 held-out UNKNOWN; training-only z-score restored held-out 30/30, but training pairwise recall was only 0.684 and it produced 5 concepts.
- Eight irrelevant noise dimensions: zero concepts; all 54 training observations unassigned.
- Overlap: precision 0.671, recall 0.231; 9 concepts.
- Noise sigma 0.7/1.0/1.4 reduced recall to 0.301/0.120/0.065.
- Distribution shift reduced held-out coverage from 1.0 to 0.667; 10/30 UNKNOWN.
- Missing values explicitly rejected; no imputation.
- Single-link and centroid-link each scored 1.0/1.0 on this clean base control; complete-link scored 1.0/0.878. No universal winner inferred.
- Artifact: `nca-2-0b-adversarial-concepts-results`, ID `15495641487`.
- These are synthetic numeric results, not semantic understanding or general intelligence.

## Next step — NCA-2.0e

Investigate when the concept learner should reject a concept assignment and return UNKNOWN. Estimate training-only local density, distance distributions, or uncertainty boundaries; compare false confident assignments against UNKNOWN rejection and coverage under outliers, noise, and held-out drift. Keep this as an evaluator first. Do not change production ConceptLearner until cross-scenario evidence supports a specific mechanism.


## NCA-2.0d — Multi-seed feature geometry robustness

- PR #16: https://github.com/xinghunbuxiu/nca/pull/16 (open/unmerged; base NCA-2.0c branch).
- Branch: `research/nca-2-0d-feature-robustness`.
- Evaluator: `experiments/evaluate_feature_robustness.py`; tests: `tests/test_feature_robustness.py`.
- Bilingual docs: `docs/NCA_20D_FEATURE_ROBUSTNESS.md`, `docs/NCA_20D_FEATURE_ROBUSTNESS.zh-CN.md`.
- Five seeds × six scenarios = 30 evaluations; each run 108 train + 108 held-out observations.
- Scenarios: Gaussian baseline, Student-t heavy tails, magnitude-80 outlier contamination, correlated noise, 30 dimensions with 2 signal dimensions, held-out group-specific drift.
- Compare raw, training-only z-score, and training-only robust scaling; hidden labels are scoring-only.
- Initial CI Run #284 success: 251 unit tests; artifact `nca-2-0d-feature-robustness-results`, ID `15502356238`.
- Median held-out pairwise AUC (raw/z-score/robust): Gaussian 0.5830/0.6821/0.9888; heavy-tail 0.5304/0.6667/0.8732; outliers 0.5254/0.6574/0.6616; correlated 0.5700/0.6316/0.8816; 30D 0.5465/0.6110/0.9472; drift 0.5721/0.6561/0.9158.
- Robust mean AUC under outlier contamination (0.6446) is below z-score (0.6521), despite a slightly higher median. Under drift, robust median falls about 0.073 from Gaussian baseline.
- The latest stricter assertions and documentation commits require current HEAD CI verification; Run #284 predates those changes.
- No drift detection/adaptation; no production ConceptLearner changes; synthetic results only.

## NCA-2.0a — Unlabeled observations to concept candidates

- Branch: `research/nca-2-0a-unsupervised-concepts`; PR #13 open/unmerged, based on PR #12's NCA-1.5n branch.
- Module: `nca/concepts.py`; tests: `tests/test_concepts.py` (14); evaluator: `experiments/evaluate_concepts.py` (11 assertions).
- Learner receives only observation IDs and numeric vectors; no labels, semantic names, or requested cluster count.
- Deterministic complete-link clustering is a known baseline, not a novel algorithm.
- Synthetic result: 3 concepts of 20 samples; training pairwise precision/recall 1.0/1.0; held-out 30/30 correct and 100% coverage; order invariant; 4 outliers unassigned; far novel point UNKNOWN.
- Single-cluster baseline precision 0.3220 versus 1.0 for the learned partition on this deliberately separated dataset.
- Final implementation HEAD `2cb13027f0f654fefaf78175a5c50aaf0d3a5187`; PR Run #212 and push Run #211 success; 236 tests passed; artifact ID `15494127714`.
- Does not prove semantic understanding, language understanding, causality, or general intelligence.
- Next: NCA-2.0b adversarial concept tests for overlap, scale, irrelevant dimensions, missing values, noise, and distribution shift.

**Next handoff:** read DEVELOPMENT_MEMORY and newest DEVELOPMENT_LOG entry, verify PR #13/Actions/HEAD, then continue NCA-2.0b. Do not merge PRs.

## Start here at every new session

1. Read this file.
2. Read `docs/DEVELOPMENT_MEMORY.md`.
3. Read the newest entries in `docs/DEVELOPMENT_LOG.md`.
4. Verify the actual branch HEAD, PRs, Actions, source files, tests, and result artifacts.
5. Continue from NCA-2.0's smallest falsifiable experiment.

## Core research boundaries

- One central NCA cognitive core owns reasoning and final decisions; storage, retrieval, compute, and execution nodes are subordinate resources.
- First research phase uses no pretrained foundation model or external LLM API.
- CPU-first, deterministic, auditable experiments.
- Keep facts, memory, concepts, learned rules, model parameters, and compute resources distinct.
- Unknown is a valid result. Preserve evidence and uncertainty.
- Do not claim general Chinese understanding, causal discovery, or general intelligence from narrow synthetic experiments.
- Do not claim distributed consensus, source independence, physical observation, or claim truth without separate evidence.
- Public GitHub repository; no license has been selected. Do not add one without explicit decision.


## NCA-2.0e — Rejection and UNKNOWN boundaries (validated)

- Branch: `research/nca-2-0e-unknown-rejection`, based on `research/nca-2-0d-feature-robustness`.
- Parent validated HEAD: `af7d8302b8f9c1b22ff3a3c3afa748a8828796ec`; NCA-2.0d PR #16 remains open/unmerged.
- Added evaluator `experiments/evaluate_unknown_rejection.py`, tests `tests/test_unknown_rejection.py`, bilingual docs `docs/NCA_20E_UNKNOWN_REJECTION.md` and `.zh-CN.md`.
- Compares fixed distance threshold (2.5), per-concept local density (training-only 95th percentile of leave-one-out 5-NN distance), and prototype uncertainty margin (training-only 5th percentile of leave-one-out second/best prototype distance ratio).
- Five seeds × six held-out scenarios: in-distribution, noisy held-out, far directional outliers, boundary overlap, group-specific drift, and novel cluster.
- Reports total coverage, known coverage, selective accuracy, false-confident rates (all/accepted), and OOD recall.
- All calibration is training-only; hidden labels are evaluator-only after fitting. Production `nca/concepts.py` remains unchanged.
- CI workflow updated to run the evaluator and upload `nca-2-0e-unknown-rejection-results`.
- README, development memory, and development log updated.
- Initial PR CI Run #320 exposed a bad ratio-margin test hypothesis; corrected to absolute prototype gap. PR CI Run #340 passed on implementation snapshot `b8e5984...`; final handoff HEAD `314360a...` passed PR CI Run #346.
- Next: inspect per-seed/per-scenario trade-offs, preserve failures, then open an incremental PR targeting NCA-2.0d. Do not merge PRs #1–#16.


### NCA-2.0e first failed run and correction

- PR Run #320 failed one new test; 255 other tests passed. Failure: the ratio-based margin threshold did not accept far directional outliers, invalidating the test's expected counterexample.
- Corrected the uncertainty boundary to use the absolute gap between second-nearest and nearest prototype distances, calibrated by training-only leave-one-out values.
- The failed run and reasoning are preserved in `docs/DEVELOPMENT_LOG.md`; corrected exact HEAD still requires full CI validation.


### NCA-2.0e measured findings

- In-distribution mean coverage: fixed 100.0%, local density 94.9%, absolute margin 97.6%; zero observed false-confident assignments.
- Boundary overlap: fixed distance coverage 97.8% with 3.56% false-confident rate; local density and margin coverage only 26.4% and 28.4% respectively, with zero observed accepted errors.
- Group drift: fixed distance false-confident rate 13.56%; local density and margin reduce observed errors but coverage falls to 55.6% and 62.0%.
- Far directional OOD: fixed distance and local density reject all OOD (100% OOD recall); absolute margin accepts all 24/24, with 21.05% false-confident rate and 0% OOD recall.
- This is a synthetic trade-off, not a universal policy ranking. Production `ConceptLearner` remains unchanged.
- Final handoff HEAD `314360a7781d11736f282563634718c259f73392` was verified by PR CI Run #346; 256/256 tests and the six NCA-2.0e assertions passed.


## NCA-2.0f — Rejection calibration stability (first validation passed)

- Branch: `research/nca-2-0f-rejection-stability`, created from validated NCA-2.0e handoff HEAD `314360a7781d11736f282563634718c259f73392`.
- NCA-2.0e final handoff commit Run #346 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/46681413779. This resolves the older CURRENT_STATE mismatch: `b8e5984` was the validated implementation snapshot; `314360a` was the later handoff commit.
- New evaluator: `experiments/evaluate_rejection_stability.py`; tests: `tests/test_rejection_stability.py`; bilingual docs: `docs/NCA_20F_REJECTION_STABILITY.md`, `docs/NCA_20F_REJECTION_STABILITY.zh-CN.md`.
- Five seeds across small/medium/large balanced samples, noisy training, and imbalanced groups. Reports threshold spread and known/OOD coverage for fixed distance, local density, and absolute prototype margin.
- All calibration uses training-only data; hidden labels are scoring-only after fitting. Production `nca/concepts.py` is unchanged.
- First full PR CI passed on implementation HEAD `364fac21f245aa4797ddd64d36b898378792f635`: Run #364, 259/259 tests, 5/5 evaluator assertions. Run: https://github.com/xinghunbuxiu/nca/actions/runs/46789340313.
- Artifact: `nca-2-0f-rejection-stability-results`, ID `15559854556`.
- First Run #362 failed due concepts with <=5 members not meeting the density estimator's leave-one-out support requirement. Corrected by returning explicit UNKNOWN for uncalibrated nearest concepts; failure retained.
- Results: fixed distance has no fitted threshold variation by construction; local-density threshold range across seeds was 0.105–0.260 across conditions; prototype-margin range was 0.183–0.643. Under higher training noise, mean margin threshold fell to 0.125 and accepted 100% of directional OOD points. Local density rejected all directional OOD points in this synthetic set while retaining 90.4–96.4% known coverage in balanced sample-size conditions.
- PR #18 is open/unmerged and mergeable; no earlier PR has been merged.
- These are first-run synthetic diagnostics, not calibrated probabilities or universal rankings. Exact documentation HEAD `2726971c491ac2bce7bdb75cbe07303b0bbf6787` passed CI Run #377; 259/259 tests and NCA-2.0f 5/5 assertions passed. Artifact ID `15561242849`.
- Next: add repeated resampling/bootstrap-style intervals and more diverse OOD directions before considering production integration.


### NCA-2.0f documentation handoff update

- Research implementation validated at `364fac21f245aa4797ddd64d36b898378792f635` (PR CI Run #364, 259 tests, 5/5 evaluator assertions).
- Results, failure/correction history, bilingual docs, and README command formatting have since been updated in documentation-only commits.
- Current documentation HEAD before this handoff update: `cddef457597f38a1742575cd89bb5cd1728caab5`; exact final-HEAD CI is queued/running.
- PR #18 remains open, unmerged, and GitHub reports mergeable=true. No earlier PR was merged.
- Do not report the documentation-updated HEAD as validated until its exact-HEAD workflow completes.


### Final NCA-2.0f handoff verification

- Documentation/README/current-state handoff HEAD: `2726971c491ac2bce7bdb75cbe07303b0bbf6787`.
- Exact HEAD push CI Run #377 succeeded: https://github.com/xinghunbuxiu/nca/actions/runs/46789724617.
- Full suite: 259/259 tests passed; NCA-2.0f evaluator 5/5 assertions passed.
- Artifact: `nca-2-0f-rejection-stability-results`, ID `15561242849`.
- PR #18 remains open, unmerged, and mergeable. The first failed run #362 remains documented.


## NCA-2.0g — Repeated resampling and diverse OOD geometry (validation pending)

- Branch: `research/nca-2-0g-rejection-resampling-geometry`, created from validated NCA-2.0f HEAD `82765245018d03824bb5c0f817f7cb69a2e58310`.
- NCA-2.0f exact HEAD Push Run #380 and PR Run #381 both succeeded: 259/259 tests, 5/5 evaluator assertions; artifact ID `15560921470`.
- PR #18 remains open/unmerged; no prior PR has been merged.
- New evaluator: `experiments/evaluate_rejection_resampling.py`; tests: `tests/test_rejection_resampling.py`; bilingual docs: `docs/NCA_20G_REJECTION_RESAMPLING.md` and `.zh-CN.md`.
- Protocol: six base seeds × eight unstratified 80% subsamples = 48 fits per noise level; sigma 0.35/0.70; directional OOD, radial OOD, dense novel cluster, and ambiguous near-boundary known observations.
- Measures threshold spread, known coverage, OOD acceptance/rejection, selective accuracy, false-confident rate, and per-observation outcome instability across resampled fits.
- All calibration uses only the selected training observations. Synthetic group IDs are scoring-only after fitting. Production `nca/concepts.py` remains unchanged.
- Workflow and artifact upload added; PR #19 is open/unmerged. Exact implementation HEAD `2aad5c333e0df2de98b32a2b8616b06f847cc47d` passed Push Run #388 and PR Run #389: 263/263 tests and 5/5 evaluator assertions; artifact ID `15560622534`.
- Next: inspect the four geometry results separately; do not collapse ambiguity and OOD into one label, and do not integrate any policy without repeatable cross-geometry evidence.


### NCA-2.0g first measured findings

- Clean training: local-density threshold mean/range 0.546/0.160; margin 3.685/0.473; exactly 3 discovered concepts.
- Noisy training: density 1.060/0.312; margin 0.115/0.236; concept count mean 6.90 (5–9).
- Prototype margin accepted 100% directional, 37% radial, and 0% dense-novel OOD in clean conditions; under noisy conditions it accepted 90.1%, 92.5%, and 79.3%, respectively.
- Local density rejected all tested OOD in these synthetic geometries, but only covered 30.6–32.7% of ambiguous near-boundary known samples; accepted selective accuracy was 99.2–100%.
- Fixed distance had 93–100% ambiguous-known coverage but only 67.9–69.6% selective accuracy.
- Under noisy training, margin outcome instability reached 8.3–17.4%; density remained 1.5–4.2%.
- These are finite synthetic observations; do not generalize to real OOD detection.


## 2026-12-02 — NCA-2.0k candidate-generation correction

NCA-2.0k is not complete. Exact-head Push and PR CI for commit 289cd040db47112f67d68aa2c906700ad6d3a659 failed because the ConceptLearner generated zero candidate pairs in the separated-view contradiction control. The previous geometry/threshold tuning did not solve candidate discovery. The evidence classifier is now isolated in a helper and has direct unit tests using an explicitly supplied candidate pair; this validates classification only, not end-to-end candidate discovery. The evaluator reports empty candidate sets honestly and no longer equates scenario inclusion with successful evidence exercise. Production nca/concepts.py remains unchanged. PR #23 stays open and unmerged. Next: validate the exact new HEAD with full CI and artifact, then research primary-view candidate recall independently.


## NCA-2.0k exact-head validation and results (2026-12-02)

Commit a6821b10064f2a597a6d9ad9cab24e4ce9d39b62 passed both Push run 46820837567 and PR run 46820844029. Artifact 15575268099 was downloaded and inspected. All eight evaluator assertions passed. Critical negative result: the primary-overlap/secondary-separated control yielded zero naturally generated CONTRADICTED_BY_SECOND_VIEW diagnostics. The explicit classifier test is stage-isolated only. In the identical-observables/distinct-truth control, overlap-based naive merging caused 1,806 false-positive pairs; the secondary non-contradiction filter reduced but did not eliminate false positives (1,077). No production merge integration. NCA-2.0k end-to-end contradiction claim remains unvalidated. PR #23 stays open/unmerged.


## NCA-2.0l — candidate discovery diagnostics (in progress)

Branch research/nca-2-0l-candidate-discovery-diagnostics created from the NCA-2.0k branch. Added an evaluator and five unit tests to measure ConceptLearner partition purity, mixed concepts, unassigned observations, candidate counts, and post-hoc same-label/cross-label candidate types across 1,792 deterministic synthetic fits (8 seeds × 7 separations × 4 noise levels × 8 learner thresholds). Proposals use only numeric geometry; hidden labels are scoring-only after proposal generation. Added bilingual docs and CI artifact upload. Production nca/concepts.py remains unchanged. Await exact-HEAD CI and artifact inspection. This experiment diagnoses candidate discovery; it is not a held-out generalization test.
