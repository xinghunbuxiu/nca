# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Latest research PR:** [PR #9 — NCA-1.5k persistent ledger and signed checkpoints](https://github.com/xinghunbuxiu/nca/pull/9)  
**Latest research branch:** `research/nca-1-5k-persistent-ledger`  
**NCA-1.5k latest verified implementation/handoff HEAD:** `d918d466404dcf9b7c7dac31b3b6c9d64f36021d`  
**NCA-1.5k CI:** [Run #150 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46649556049), 189 tests; all experiments passed  
**NCA-1.5k artifact:** `nca-1-5k-ledger-results`, ID `15488673204`  
**NCA-1.5j verified HEAD:** `a09516aeb00af399dadaab1bb66da7239e4be136`; [Run #146 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46646695037), 176 tests  
**NCA-1.5h final verified HEAD:** `54d5e5659f015d433a912fedf7d6e4c1964f10e2`; [Run #135 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46641611867)  
**Last verified main HEAD:** `66299643fe96305dad263df5dca4a4f519fde7cd`; [Run #78 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46626457840)  
**Research PRs #1–#9:** open and unmerged; no merge action has been taken  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Research phase:** CPU-first, no-foundation-model cognitive architecture experiments

## NCA-1.5j — Independent collection witnesses (implemented; CI passed)

- Branch: research/nca-1-5j-independent-witnesses, based on verified NCA-1.5i handoff HEAD 6ec9f25fe82c8a992ff429b55d2ae401b66d2a37.
- New module: nca/witness.py; tests: tests/test_witness.py; evaluator: experiments/evaluate_witness.py.
- Collection event binds event/evidence/claim IDs, collector and witness source IDs, observed_at, nonce, and method. Collector and witness sign the same event fields under distinct roles.
- Verification requires a valid NCA-1.5i signed-lineage report and a matching OBSERVATION record.
- Batch-local duplicate event IDs/nonces are rejected. This is not durable cross-batch replay prevention.
- New bilingual protocol: docs/NCA_15J_WITNESSES.md and docs/NCA_15J_WITNESSES.zh-CN.md.
- Final HEAD `9ab4547efbea2b0578e3ec45071b9a7412e35100` passed [Actions Run #143](https://github.com/xinghunbuxiu/nca/actions/runs/46646344101): 176 tests; all historical experiments and NCA-1.5j evaluator passed. Artifact ID `15486419696`.
- Measured cases: dual signature accepted; missing witness rejected; repeated event pair rejected as REPLAY_DETECTED. observations_proven, claim_truth_proven, and independence_proven remain false.

## NCA-1.5k — Persistent evidence ledger and external checkpoints (implemented; CI passed)

- Branch: research/nca-1-5k-persistent-ledger; PR #9 open/unmerged; based on NCA-1.5j HEAD a09516aeb00af399dadaab1bb66da7239e4be136.
- Module: nca/ledger.py. Tests: tests/test_ledger.py. Evaluator: experiments/evaluate_ledger.py.
- Ledger stores one signed Ed25519 envelope per JSONL line. Append validates the complete existing source chain, next sequence, previous hash, and current signing-key trust, then appends and fsyncs.
- Checkpoints are signed by a distinct enrolled authority source and bind ledger_id, ledger source, sequence, and prefix envelope hash. The checkpoint chain is kept in a separate file.
- Verification compares each signed checkpoint with the corresponding ledger prefix. Results distinguish ANCHORED, UNANCHORED_TAIL, CHECKPOINT_MISMATCH, NO_CHECKPOINT, and invalid ledger/checkpoint conditions.
- Final tested HEAD e7300509ba96d7dfe5708aba13ea431883029ba9 passed Actions Run #149: 189 unit tests and all experiments. Artifact nca-1-5k-ledger-results ID 15488817770.
- Evaluator: checkpointed head accepted; valid post-checkpoint append reported UNANCHORED_TAIL (one entry); rewritten history detected as CHECKPOINT_MISMATCH.
- Run #147 truncation-status mismatch and Run #148 malformed JSONL test-fixture newline are preserved in DEVELOPMENT_LOG; Run #149 passed after corrections.
- Important limits: single writer only; no consensus/replication; checkpoint store must be independently retained; checkpoint-log rollback is only exposed as an unanchored tail and is not proven without an independently retained latest checkpoint hash/gossip; no trusted timestamp or FactMemory integration.
- Bilingual docs: docs/NCA_15K_LEDGER.md, docs/NCA_15K_LEDGER.zh-CN.md, and scope record docs/NCA_15K_SCOPE.md.

## NCA-1.5i — Signed evidence-lineage declarations

- Module: `nca/signed_lineage.py`; tests: `tests/test_signed_lineage.py`, `tests/test_signed_lineage_evaluation.py`.
- Evaluator: `experiments/evaluate_signed_lineage.py`; CI artifact: `experiments/results/nca_1_5i_signed_lineage.json`.
- Signed NCA_LINEAGE_V1 payload binds evidence_id, source_id, claim_id, kind, and all parent_ids.
- Signature and public-key/source binding are checked before graph validation.
- Run #138 passed 166 tests and all previous experiment steps on implementation HEAD `299c5d21bf484066f49924ca4f05e3841e180d5f`.
- Evaluator: valid signed copy chain accepted; post-signing parent deletion rejected; a valid self-signed OBSERVATION remains an unproven declaration.
- Both `observations_proven` and `independence_proven` remain false.
- Run #136's two test-fixture failures and corrections are preserved in DEVELOPMENT_LOG.
- Limitations: no proof of physical observation, real-world identity, source independence, replay prevention, trusted timestamp, independent witness, semantic duplicate detection, or FactMemory integration.
- Bilingual protocol: `docs/NCA_15I_SIGNED_LINEAGE.md`, `docs/NCA_15I_SIGNED_LINEAGE.zh-CN.md`.

## Next research task

**Next: NCA-1.5l — cross-node checkpoint gossip and rollback detection.** Test how independent nodes retain and compare the latest checkpoint heads, how conflicting histories are detected, and what assumptions are needed to identify checkpoint rollback. Do not claim consensus or real-world independence without an explicit protocol and adversarial tests.

## Start here at every new session

1. Read this file.
2. Read `docs/DEVELOPMENT_MEMORY.md`.
3. Read the newest entries in `docs/DEVELOPMENT_LOG.md`.
4. Inspect the latest referenced source files, result artifacts, and GitHub Actions run.
5. Verify current main HEAD and CI before changing code.

## Core research boundaries

- One central NCA cognitive core owns reasoning and final decisions. Memory, learning, inference, and feature discovery are internal capabilities, not peer agents.
- First phase uses no pretrained foundation model and no external LLM API.
- CPU-first, deterministic, auditable experiments.
- Keep facts, memory, concepts, learned rules, model parameters, and compute resources distinct.
- Unknown is valid. Preserve evidence and uncertainty.
- Do not claim general Chinese understanding, causal discovery, or general intelligence from narrow synthetic experiments.
- Public GitHub repository; no license has been selected. Do not add one without explicit decision.

## Implemented milestones

### NCA-0.7 — Chinese fact memory
- `nca/facts.py`, `tests/test_facts.py`, `docs/NCA_07_SCOPE.md`.
- Finite sentence-pattern extraction and question templates; conflict/unknown handling and evidence/source retention.
- Not general Chinese understanding.

### NCA-0.8 — Bounded composition inference
- `nca/inference.py`, `tests/test_inference.py`, `docs/NCA_08_INFERENCE.md`.
- Limited IS_A transitivity and REQUIRES inheritance with evidence chains.
- Does not support unrestricted natural-language reasoning.

### NCA-0.9 — Single-feature rule induction
- `nca/learning.py`, `tests/test_learning.py`, `docs/NCA_09_LEARNING.md`.
- Supervised single-feature rules with support/precision thresholds and held-out evaluation.

### NCA-1.0 — Incremental rule revision
- `nca/revision.py`, `tests/test_revision.py`.
- Append-only examples, rebuild-based updates, rule state events, snapshot/restore schema v1.

### NCA-1.1 — Bounded conjunction learning
- `nca/combination.py`, `tests/test_combination.py`, `docs/NCA_11_COMBINATION.md`.
- Enumerates feature conjunctions up to a configured maximum; explicit UNKNOWN/CONFLICT and evidence IDs.

### NCA-1.2 — Automatic feature-combination discovery
- `nca/feature_discovery.py`, `tests/test_feature_discovery.py`, `docs/NCA_12_FEATURE_DISCOVERY.md`.
- Bounded candidate enumeration, complexity-adjusted ranking, redundant-superset pruning.
- Features and labels are still externally supplied.

### NCA-1.3 — Controlled comparison
- `experiments/compare_learners.py`, `tests/test_benchmark.py`, `docs/NCA_13_BENCHMARK.md`.
- Compared NCA-0.9/1.1/1.2 on the same fixed 90-row training and 60-row test partitions with 8 nuisance features at probability 0.35.
- Synthetic mechanism benchmark only; not broad evidence.

### NCA-1.4 — Multi-seed/noise robustness (implemented; experiment passed CI)
- Generator parameterization: `experiments/compare_learners.py`.
- Sweep: `experiments/robustness_sweep.py`.
- Tests: `tests/test_robustness_sweep.py`.
- Protocol and measured analysis: `docs/NCA_14_ROBUSTNESS.md`.
- Chinese report: `docs/NCA_14_ROBUSTNESS.zh-CN.md`.
- Exact 25-scenario JSON: `experiments/results/nca_1_4_robustness.json`.
- Five paired train/test seed pairs; nuisance probabilities 0.0, 0.2, 0.35, 0.5, 0.7; 90 training and 60 held-out rows per scenario.
- Shared thresholds: min_support=4, min_precision=0.8, max_features=2.

## NCA-1.4 measured results

GitHub Actions run #58 on implementation commit `237903e7dad968d2245601d42fcc59b326bdd19f` completed successfully. The job completed the standard-library tests, NCA-1.3 benchmark, and NCA-1.4 sweep. Later commits preserved the exact result artifact and added analysis/log documentation; verify the latest main run before the next implementation.

Across 25 scenarios:
- NCA-0.9 mean accuracy 0.6667; NCA-1.1 and NCA-1.2 mean accuracy 0.9347 (population SD 0.0750).
- NCA-0.9 mean coverage 0.6967; NCA-1.1 and NCA-1.2 mean coverage 0.9347 (population SD 0.0750).
- Combination learner accuracy exceeded NCA-0.9 in 25/25 scenarios.
- Combination learner coverage exceeded NCA-0.9 in 23/25 scenarios. Two regressions are preserved: seed pair 2101/3101 at noise 0.35 and 0.5, where combination learners abstained more, reducing coverage but improving accuracy.
- NCA-1.2 matched NCA-1.1 coverage and accuracy in 25/25 scenarios.
- NCA-1.2 rule count was no greater in 25/25 scenarios; mean rule count 3.92 versus 13.12 for NCA-1.1.
- These results support stability only within this synthetic generator family. They do not demonstrate generalization to natural language or unrelated tasks.

## Next research task

**NCA-1.5 — Separate language parsing from concept/inference learning.**

Start with a small, clearly scoped Chinese entity/relation corpus and explicit provenance. Measure:
1. sentence extraction precision/recall against manually labeled examples;
2. unknown/ambiguous sentence rejection;
3. entity and relation normalization errors;
4. held-out compositional queries after facts are loaded;
5. evidence-chain correctness.

Do not feed raw dictionary/encyclopedia text into the rule learner and expect open-ended answers. First determine whether the parser produces reliable structured facts. Use public-domain, CC0/CC BY, or user-owned materials only. Keep train/test facts and query templates separated where applicable.

## NCA-1.5a — Chinese fact corpus and parser baseline

- Corpus: `data/nca_1_5a_corpus.jsonl` (20 project-authored examples: 12 PARSED, 4 UNSUPPORTED, 4 AMBIGUOUS; fixed train/test split).
- Annotation/evaluator: `experiments/evaluate_chinese_corpus.py`; regression tests: `tests/test_chinese_corpus.py`.
- Protocols: `docs/NCA_15A_CORPUS.md` and `docs/NCA_15A_CORPUS.zh-CN.md`.
- This milestone measures extraction only; it does not modify parser rules or inference.
- Baseline (20 authored examples): precision 0.75, recall 1.00, unsupported rejection 0.50, ambiguous rejection 0.50. Exact result artifact: `experiments/results/nca_1_5a_parser_baseline.json`.
- Two held-out unsafe acceptances: reported-speech prefix in `有人说巴黎位于法国。` and causal question `猫为什么需要水？`; two generic-copula ambiguous acceptances occur in train.
- CI run #72 on HEAD `9549cafc1716be077eaf7debdef486579fad50d8` passed standard tests, NCA-1.3 benchmark, NCA-1.4 sweep, and Chinese corpus evaluation.
- Known design risk: generic copula `是` and substring-style regex matching can over-accept; preserve errors rather than relabeling examples.

## Next research task

Inspect the NCA-1.5a per-example errors, then design a bounded entity-normalization experiment. Keep the held-out test examples untouched. After parser evaluation stabilizes, test inference separately by supplying gold facts directly and asking held-out compositional questions.

## NCA-1.5b — Conservative Chinese utterance-intent gate

- Intent classifier: `nca/intent.py`; parser integration: `nca/facts.py`.
- New corpus: `data/nca_1_5b_intent_corpus.jsonl` (16 authored examples; 6 train, 10 held-out test).
- Evaluator: `experiments/evaluate_chinese_intent.py`; tests: `tests/test_intent.py`, `tests/test_chinese_intent.py`.
- Bilingual protocols: `docs/NCA_15B_INTENT.md`, `docs/NCA_15B_INTENT.zh-CN.md`.
- Run #77 success on HEAD `9a4f99e1aacb90a5ece36da7def54d4d513f8eb7`.
- NCA-1.5b corpus: precision/recall 1.0 (4/4), unsupported rejection 1.0 (10/10), bare-copula ambiguity rejection 1.0 (2/2); narrow authored-mechanism check only.
- Re-evaluated NCA-1.5a corpus: precision 0.9231 (12/13), recall 1.0 (12/12), unsupported rejection 1.0 (4/4), ambiguity rejection 0.75 (3/4). `苹果是红色的。` remains an ambiguous acceptance.
- A false rejection on `法国的首都是巴黎。` was fixed by protecting the explicit `首都是` relation. Run #77 includes the regression test.
- CI Run #74 failure and the subsequent test correction are documented in DEVELOPMENT_LOG.

## Next research task

NCA-1.5c: construct a separate contrast set for valid copular statements, property descriptions, class membership, identity, and relation-token overlap. Measure false rejection and ambiguity calibration before expanding the parser. Keep entity normalization and inference evaluation separate.

## NCA-1.5c — Copula boundaries (implemented on PR branch; CI passed)

- PR: [#1](https://github.com/xinghunbuxiu/nca/pull/1), branch: research/nca-1-5c-copula-boundaries.
- Candidate module: nca/copula.py; evaluator: experiments/evaluate_copula_boundaries.py.
- Independent corpus: data/nca_1_5c_copula_corpus.jsonl (24 original examples, 12 train / 12 held-out test).
- Bilingual protocols: docs/NCA_15C_COPULA.md and docs/NCA_15C_COPULA.zh-CN.md.
- Result artifact: experiments/results/nca_1_5c_copula.json.
- Actions Run #79 passed all implementation checks on code head 2c8236d2f7e4bcb617cb306fc8e1e99b63e9604a; Run #82 re-ran the full suite successfully on the latest PR head c97b922cf6c2926760830e1f9ce52f9807034b69, including the final bilingual notes, result artifact, and handoff updates.
- Current parser baseline: 22/24 correct (0.9167); held-out test 10/12. False accepts: “苹果不是蔬菜。” and “北京是中国的首都。”.
- Isolated candidate surface policy: 24/24 action labels matched (1.0); held-out test 12/12. It marks nominal positive/negative copulas as NEEDS_CONTEXT, recognizes terminal-的 property-shaped predicates as candidates, and delegates explicit relations.
- No parser integration was made. These are small authored examples and policy-label agreement, not general semantic understanding or truth validation.

## Next research task

NCA-1.5d: test whether explicit context can resolve nominal copulas. Use a new independent corpus with typed entity evidence and controlled contrasts for class membership, identity, and role relations. Compare no-context abstention with context-supported resolution; preserve UNKNOWN when evidence is absent or conflicting. Keep fact ingestion unchanged until the context policy passes held-out evaluation.

## NCA-1.5d — Context-supported nominal copula resolution (PR; CI passed)

- PR: [#2](https://github.com/xinghunbuxiu/nca/pull/2); branch: research/nca-1-5d-context-resolution.
- Isolated resolver: nca/context_resolution.py. No changes to nca/facts.py or fact-memory ingestion.
- Corpus: data/nca_1_5d_context_corpus.jsonl (14 original cases; 6 train / 8 held-out test).
- Evaluator: experiments/evaluate_context_resolution.py; tests: tests/test_context_resolution.py and tests/test_context_corpus.py.
- Bilingual protocols: docs/NCA_15D_CONTEXT.md and docs/NCA_15D_CONTEXT.zh-CN.md.
- Result artifact: experiments/results/nca_1_5d_context.json.
- Actions Run #85 passed all standard tests and all benchmark/parser/context evaluations on commit 82adfbb4117cef289ab0c32c2f0cb212b23ec9e0: https://github.com/xinghunbuxiu/nca/actions/runs/46628776975.
- No-context abstention baseline: 3/14 (21.43%); context candidate: 14/14 (100%); held-out candidate: 8/8.
- Resolution requires explicit typed entity evidence, explicit identity links, or exact role frames. Missing evidence returns NEEDS_CONTEXT; multiple relation candidates return CONFLICT; evidence source labels are retained.
- Evidence is supplied, not extracted or verified. Small mechanism-aligned corpus; no fact-memory integration or general language claim.

## Next research task

NCA-1.5e: adversarial and distribution-shift evaluation of context resolution. Build a new independently authored held-out set with paraphrases, partial/stale evidence, multiple possible classes, unrelated but superficially matching entity labels, contradictory role frames, and evidence-source reliability. Measure false resolution, abstention, conflict detection, and provenance preservation. Keep fact ingestion unchanged until false-resolution risk is characterized.
## Required end-of-session routine

Append the actual question decomposition, hypotheses, decisions, files changed, commits, tests, measured evidence, failures/corrections, limitations, next question, and child-friendly learning-story seed to `docs/DEVELOPMENT_LOG.md`. Update this file with the verified main HEAD and latest Actions result. Never mark CI successful until the workflow for the latest relevant commit has completed successfully.

 
## NCA-1.5e — Adversarial context evidence evaluation (in progress)

- Branch: research/nca-1-5e-adversarial-context.
- NCA-1.5d baseline remains unchanged in nca/context_resolution.py.
- New isolated policy: nca/adversarial_context.py; source must be registered trusted and not expired as of 2026-12-01.
- The policy detects incompatible type assignments and conflicting role frames including different objects under the same relation label.
- Corpus: data/nca_1_5e_adversarial_context.jsonl (16 authored cases; 4 train / 12 held-out test).
- Evaluator: experiments/evaluate_adversarial_context.py; tests: tests/test_adversarial_context.py and tests/test_adversarial_corpus.py.
- Bilingual protocol: docs/NCA_15E_ADVERSARIAL.md and docs/NCA_15E_ADVERSARIAL.zh-CN.md.
- CI step added; **results pending**. Do not claim the tests passed until the PR workflow completes on the latest head.
- Scope boundary: the trust registry is caller-supplied, validity is a coarse explicit date cutoff, and entity matching remains exact-string. No FactMemory integration or automatic source authentication.
- Next: inspect CI results and each case-level baseline/candidate difference; then assess signed provenance, validity intervals, and stable entity IDs as separate experiments.


 
## NCA-1.5e — latest verified result

- PR #3: https://github.com/xinghunbuxiu/nca/pull/3 (open; not merged).
- Latest implementation CI: Run #91 success on tested code/corpus HEAD 7f4299a5efcc588cee5c3be1579bc2ff830f933b: https://github.com/xinghunbuxiu/nca/actions/runs/46630901309.
- Full PR CI passed: 101 unit tests plus learner benchmark, robustness sweep, Chinese parser, intent gate, copula boundary, NCA-1.5d context, and NCA-1.5e adversarial evaluation.
- 16 authored cases (4 train / 12 test): baseline 9/16 correct, 7 false resolutions; candidate 16/16 correct, 0 false resolutions. Held-out: baseline 7/12 correct with 5 false resolutions; candidate 12/12 correct with 0 false resolutions.
- Candidate abstained on 6 total cases and marked 4 conflicts. This conservative behavior is intentional for the authored adversarial cases.
- Result artifact: experiments/results/nca_1_5e_adversarial_context.json.
- Run #90 failure is preserved in DEVELOPMENT_LOG; cause was malformed JSONL fields, corrected before Run #91.
- Current branch continues with documentation/results commits after the tested implementation commit; re-run CI on the final PR head before considering merge.
- Next research question: source authentication/signatures, richer validity intervals, and stable entity IDs must be separate tests; do not yet integrate this policy into FactMemory.

 
## Final verification — NCA-1.5e PR #3

- Latest branch HEAD before this handoff update: 3a787f25f8dddc6b3ffc9aa5ec265a5e0b74339d.
- GitHub Actions Run #94 succeeded on that exact HEAD: https://github.com/xinghunbuxiu/nca/actions/runs/46631130305. It passed all 101 unit tests and every experiment step, including the NCA-1.5e evaluator.
- Measured result artifact: experiments/results/nca_1_5e_adversarial_context.json.
- PR #3 is open and unmerged: https://github.com/xinghunbuxiu/nca/pull/3.
- PR #1 and PR #2 are also still open and unmerged. No merge action was taken.
- The documentation-only handoff commit now being created requires its own final PR CI check; verify it before treating the absolute latest branch HEAD as green.

 
## NCA-1.5f — Evidence provenance and key lifecycle (CI pending)

- Branch: research/nca-1-5f-provenance-ledger.
- Base: NCA-1.5e branch HEAD 37f613c3ab741faf07fac3a7f1dcbb52638e47ec; PR #1–#3 remain open and unmerged.
- New module: nca/provenance.py. It provides canonical JSON payload hashing, HMAC-SHA256 envelope authentication, sequence/previous-hash chaining, and source key activation/revocation/compromise policy.
- Tests: tests/test_provenance.py and tests/test_provenance_evaluation.py.
- Evaluator: experiments/evaluate_provenance.py (12 deterministic mechanism cases).
- Bilingual protocol: docs/NCA_15F_PROVENANCE.md and docs/NCA_15F_PROVENANCE.zh-CN.md.
- CI and README now include the provenance evaluator.
- Critical boundary: HMAC is a symmetric MAC, **not** a public-key digital signature and not non-repudiation. Verifiers need the shared secret. Ed25519/public verification is deferred; no dependency was added.
- Historical pre-revocation evidence can remain integrity-valid while current trust is withheld. Evidence issued after revocation or known compromise is rejected.
- CI status: pending; do not mark results as passed until final PR HEAD has a successful workflow.
- Next: review CI findings, record measured result JSON, then choose between a separate public-key-signature experiment and independent-source corroboration. Do not integrate with FactMemory yet.


 
## NCA-1.5f — measured result

- PR #4: https://github.com/xinghunbuxiu/nca/pull/4 (open; not merged).
- GitHub Actions Run #96 passed on tested HEAD 781caa24e76ae68443b80afbd9590ef748263e2a: https://github.com/xinghunbuxiu/nca/actions/runs/46632169444.
- All 12 provenance mechanism cases passed, along with the standard test suite and all previous benchmark/parser/context evaluations.
- Result artifact: experiments/results/nca_1_5f_provenance.json.
- Revocation behavior: pre-revocation evidence remains historically verifiable but loses current trust; evidence after revocation or known compromise is rejected.
- HMAC-SHA256 is a symmetric MAC, not a public-key digital signature or non-repudiation. No external dependency was added.
- Documentation/result commits after Run #96 require a new CI run on final branch HEAD.
- Next: investigate independent-source corroboration and chain-head anchoring; evaluate true public-key signing (e.g. Ed25519) separately, with explicit dependency and key-custody design. Do not integrate with FactMemory yet.


 
## Final verification — NCA-1.5f

- Latest tested branch HEAD before this handoff update: a47b0172f42a7fc29eea92be8ff5c72f837b3d01.
- GitHub Actions Run #99 succeeded on that exact HEAD: https://github.com/xinghunbuxiu/nca/actions/runs/46632318701.
- All 12 NCA-1.5f provenance cases passed. The standard test suite and all previous experiment steps also passed.
- Result artifact: experiments/results/nca_1_5f_provenance.json.
- PR #4 remains open and unmerged: https://github.com/xinghunbuxiu/nca/pull/4. PR #1–#3 also remain open and unmerged.
- This final documentation-only handoff commit requires its own PR CI run; verify that latest run before declaring the branch fully green.
- Next research: independently sourced corroboration and external chain-head anchoring; then a separate Ed25519/public-key signature experiment with explicit dependency and key custody analysis. No FactMemory integration yet.



## NCA-1.5g — Ed25519 public-key evidence signatures (implementation and handoff verified; current-state update CI pending)

- Branch: `research/nca-1-5g-ed25519-signatures`; PR #5: https://github.com/xinghunbuxiu/nca/pull/5 (open, unmerged; base main).
- Branch starts from NCA-1.5f final verified commit `2911f208534fcc7c96d4286a4cd81420dbde40bb`. Since PR #1–#4 remain unmerged, PR #5's base-main diff includes the preceding research stack. Do not merge or retarget automatically.
- Implementation: `nca/signatures.py`, using Ed25519 from maintained `cryptography` 47.0.0. No handwritten cryptography.
- Optional dependency: `requirements-signatures.txt`; ordinary core modules remain standard-library based. CI installs this optional feature dependency.
- Envelope signs canonical JSON containing source/key IDs, sequence, issue date, payload digest, and previous-envelope hash. Public-key verification does not require the publisher's private key.
- `PublicKeyRecord` models key activation, revocation, and known compromise. A single source chain can continue across key rotation.
- `ChainAnchor` compares a verified chain head to an independently retained checkpoint; it does not provide an anchor service or authenticate the checkpoint itself.
- Tests: `tests/test_signatures.py`, `tests/test_signature_evaluation.py`; evaluator: `experiments/evaluate_signatures.py` (12 deterministic mechanism cases).
- Cost experiment: `experiments/compare_signature_costs.py`; CI writes `experiments/results/nca_1_5g_signature_costs.json` and uploads artifact `nca-1-5g-signature-costs`.
- Bilingual protocol: `docs/NCA_15G_SIGNATURES.md` and `docs/NCA_15G_SIGNATURES.zh-CN.md`.
- GitHub Actions Run #105 passed on implementation HEAD `e15e95450fbf3529e7a2ea34dc92f11b57d86177`: https://github.com/xinghunbuxiu/nca/actions/runs/46637134884. It passed 134 unit tests, all previous experiments, 12 signature mechanism cases, the cost benchmark, and artifact upload. Final handoff-head Run #108 passed on `d7a890765dfe8cada6109cdfc71eab4459fe6075`: https://github.com/xinghunbuxiu/nca/actions/runs/46637397311. The corrected final state commit `ba379b4624537b99ff1ce5a52ca4bb23d647c149` also passed Run #111: https://github.com/xinghunbuxiu/nca/actions/runs/46637648793.
- Measured on one Python 3.11.18 / cryptography 47.0.0 Linux Azure runner: HMAC sign 1,203.1 ns/message; Ed25519 sign 26,702.7 ns; HMAC verify 1,248.0 ns; Ed25519 verify 88,310.6 ns. Ed25519 was about 22.2× slower for signing and 70.8× for verification in this run.
- Compact envelope sizes: HMAC 337 bytes; Ed25519 364 bytes (+27 bytes, about 8.0%). HMAC secret and Ed25519 public key were both 32 bytes. Binary signature sizes: 32 vs 64 bytes. Encoded signature sizes: 64 vs 88 bytes.
- Benchmark artifact ID: `15481852308`, uploaded by Run #105.
- Security boundaries: signatures prove private-key control, not claim truth or real-world identity. Public-key registry binding, trusted timestamps, private-key custody/recovery, independent checkpoint storage/authentication, and cross-source independence are unresolved. Caller-supplied dates can be backdated by a compromised signer. Do not integrate into FactMemory yet.
- The first benchmark draft's nested loop was corrected before accepting results; the HMAC comparison key was corrected from 33 to 32 bytes. Run #105 contains the accepted measurements.
- Latest research log includes decomposition, decisions, experiment, limitations, failure correction, and child-friendly story seed in `docs/DEVELOPMENT_LOG.md`.
- Next: NCA-1.5h should study evidence independence and lineage so repeated copies of one upstream claim are not counted as independent corroboration.



## NCA-1.5h — Evidence lineage and source-origin diversity (CI pending)

- Branch: `research/nca-1-5h-evidence-lineage`, created from the verified NCA-1.5g final commit `55ffe22b9708f4874a38def37b424f5cd696c75b`.
- Previous PR #5 remains open/unmerged; PRs #1–#4 also remain open/unmerged. No merge or retarget operation was performed.
- New isolated module: `nca/lineage.py`.
- Data model: `EvidenceRecord(evidence_id, source_id, claim_id, kind, parent_ids)`; kinds are OBSERVATION, COPY, DERIVATION, UNKNOWN.
- Validation: non-empty identifiers, unique evidence IDs, supported kinds, observation-without-parents, copy/derivation-with-parent, existing parent references, COPY claim identity consistency, no self-links, no duplicate parent links, and DAG cycle rejection.
- Analysis: trace declared ancestry to OBSERVATION roots; deduplicate by source ID; compare publisher count with declared origin-source count. Statuses: NO_EVIDENCE, SINGLE_ORIGIN, MULTIPLE_DECLARED_ORIGINS, INCOMPLETE_LINEAGE. UNKNOWN propagates through copy/derivation ancestry.
- Critical epistemic boundary: `independence_proven=False` always. Multiple roots mean multiple declared origins, not verified independent observations. Missing or dishonest lineage cannot be detected by this graph alone.
- Corpus: `data/nca_1_5h_lineage_cases.jsonl` (19 authored deterministic cases after adding explicit UNKNOWN ancestry).
- Evaluator: `experiments/evaluate_lineage.py`; tests: `tests/test_lineage.py`, `tests/test_lineage_evaluation.py`.
- Bilingual docs: `docs/NCA_15H_LINEAGE.md`, `docs/NCA_15H_LINEAGE.zh-CN.md`.
- CI now runs the lineage evaluator and uploads `experiments/results/nca_1_5h_lineage.json` as `nca-1-5h-lineage-results`.
- README includes both bilingual research links and the reproducible command.
- Final CI Run #128 passed 153 unit tests and 19/19 lineage cases on HEAD `5c0d82142bb8c43104faf049a82ecbceba1f401a`: https://github.com/xinghunbuxiu/nca/actions/runs/46641064443. Final handoff-head Run #132 also passed on `dafed47685f55c912900860654e635f40864e7c1`: https://github.com/xinghunbuxiu/nca/actions/runs/46641344575. Five valid cases show publisher-count over-counting; three cases preserve INCOMPLETE_LINEAGE; zero cases claim proven independence. Artifact `nca-1-5h-lineage-results` ID `15485597113`. Initial Run #113 (16/16) was superseded after adding UNKNOWN. Runs #121 and #124 exposed corpus/test expectation mismatches; corrections and their rationale are preserved in DEVELOPMENT_LOG.
- Limitations: caller-supplied claim IDs; no semantic duplicate/paraphrase detection; no source identity registry; no proof that declared observations happened or are independent; no FactMemory integration; no conversion to probability/confidence.
- Next: study adversarial lineage claims (omitted copy parent, falsely declared observation, source ID/key mismatch, and semantic paraphrases with distinct claim IDs). Define what can be authenticated by signed attestations and what must remain UNKNOWN without external witnesses.

