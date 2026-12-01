# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Latest research PR:** NCA-1.5l cross-node checkpoint gossip (PR creation / CI validation pending)  
**Latest research branch:** `research/nca-1-5l-checkpoint-gossip`  
**NCA-1.5l base:** verified NCA-1.5k HEAD `d0f3c3034d97db5d8cc843931c6377b2c121c6b8`  
**NCA-1.5k verified CI:** [Run #151 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46649697897), 189 tests; all historical experiments passed  
**NCA-1.5k artifact:** `nca-1-5k-ledger-results`, ID `15489661927`  
**NCA-1.5k branch HEAD:** `d0f3c3034d97db5d8cc843931c6377b2c121c6b8`  
**Last verified main HEAD:** `66299643fe96305dad263df5dca4a4f519fde7cd`; [Run #78 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46626457840)  
**Research PRs #1–#9:** open and unmerged before NCA-1.5l; no merge action has been taken  
**Repository:** https://github.com/xinghunbuxiu/nca

## Current milestone — NCA-1.5l (implementation submitted; CI pending)

- New module: `nca/checkpoint_gossip.py`.
- New tests: `tests/test_checkpoint_gossip.py` (7 adversarial mechanism tests).
- Evaluator: `experiments/evaluate_checkpoint_gossip.py`.
- Bilingual protocol: `docs/NCA_15L_CHECKPOINT_GOSSIP.md`, `docs/NCA_15L_CHECKPOINT_GOSSIP.zh-CN.md`.
- CI runs evaluator and uploads `nca-1-5l-checkpoint-gossip-results`.
- Branch starts from verified NCA-1.5k HEAD d0f3c30. PR and matching Actions run are not yet verified.

### Protocol outcomes

- Same ledger + same sequence + different signed head: `EQUIVOCATION`.
- Lower latest peer sequence: `STALE_OR_BEHIND`, not proven rollback.
- A retainer's own signed receipt history regresses: `RECEIPT_REGRESSION`.
- Missing/unexpected peer: `INCOMPLETE_PEERS`.
- All reports keep `rollback_proven=False` and `independence_proven=False`.

### Known limits

Receipt signatures authenticate retention declarations, not actual durable storage. Embedded checkpoint signature verification does not reconstruct the full checkpoint-authority history chain. No network transport, peer discovery, consensus, quorum finality, Byzantine fault tolerance, automatic repair, trusted timestamp, durable global replay store, or FactMemory integration.

## Immediate next steps

1. Create/verify PR for `research/nca-1-5l-checkpoint-gossip`.
2. Inspect matching Actions run, unit tests, evaluator, and artifact.
3. Correct actual CI failures without deleting failed-run history.
4. If verified, update this file with exact HEAD/run/artifact and only then mark NCA-1.5l complete.
5. Next research question: independent anchoring/gossip of the retainer receipt-log heads, while preserving the distinction between stale peers and proven rollback.

## Start here at every new session

1. Read this file.
2. Read `docs/DEVELOPMENT_MEMORY.md`.
3. Read the newest entries in `docs/DEVELOPMENT_LOG.md`.
4. Inspect source, tests, result artifacts, open PRs, and Actions.
5. Verify the current branch HEAD before changing code.

## Core research boundaries

- One central NCA cognitive core owns reasoning and final decisions. Storage, retrieval, compute, and execution nodes are subordinate resources.
- First phase uses no pretrained foundation model and no external LLM API.
- CPU-first, deterministic, auditable experiments.
- Keep facts, memory, concepts, learned rules, model parameters, and compute resources distinct.
- Unknown is valid. Preserve evidence and uncertainty.
- Do not claim general Chinese understanding, causal discovery, or general intelligence from narrow synthetic experiments.
- Do not claim distributed consensus, source independence, physical observation, or claim truth without separate evidence.
- Public GitHub repository; no license has been selected. Do not add one without explicit decision.
