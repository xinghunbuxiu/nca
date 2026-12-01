# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Current research branch:** `research/nca-2-0a-unsupervised-concepts`  
**Latest research PR:** [PR #13 — NCA-2.0a unlabeled concept formation](https://github.com/xinghunbuxiu/nca/pull/13), open/unmerged  
**PR #12 base:** `research/nca-1-5m-receipt-head-anchors` (stacked incremental diff)  
**Latest validated implementation HEAD:** `50e4bb45b37c8714412684ec526c6f68fa6343df`  
**NCA-1.5n PR CI:** [Run #199 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46659122380)  
**NCA-1.5n push CI:** [Run #198 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46659110751)  
**NCA-1.5n tests:** 222/222 unit tests; all historical evaluators and NCA-1.5n evaluator passed  
**NCA-1.5n artifact:** `nca-1-5n-finite-trust-root-results`, ID `15493432537`  
**Latest documentation/log commit before this handoff refresh:** `65d288608de837a35a9aeb5f434343e2c49e506d`  
**PRs #1–#12:** all open and unmerged; no merge action has been taken.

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

NCA-1.5n establishes a finite trust boundary. Do not keep adding witness layers unless a concrete deployment failure justifies it. The next research phase should move from trustworthy evidence storage toward the minimum cognitive loop:

1. Raw observations as input, without manually supplied feature labels where possible.
2. Candidate concept formation and stable concept identity.
3. Relation discovery from examples, with explicit counterexamples.
4. Competing hypothesis generation and complexity control.
5. Prediction on unseen observations.
6. Verification, contradiction handling, and revision of internal knowledge.
7. Active selection of the next observation or experiment.

Start with a tiny controlled environment and measure concept accuracy, relation precision/recall, held-out prediction, coverage, sample efficiency, CPU time, and memory. No pretrained foundation model and no external LLM API. Do not call correlations causal discoveries or narrow synthetic success general intelligence. Do not build a chat interface first.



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
