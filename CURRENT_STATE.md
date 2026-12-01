# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Latest research PR:** [PR #10 — NCA-1.5l checkpoint gossip](https://github.com/xinghunbuxiu/nca/pull/10), open/unmerged  
**PR #10 base:** `research/nca-1-5k-persistent-ledger` (stacked, incremental diff)  
**Latest research branch:** `research/nca-1-5l-checkpoint-gossip`  
**NCA-1.5l verified implementation HEAD:** `c0111a1ffbc46639d6024be31e6fa2d8a378b82b`  
**NCA-1.5l CI:** [Run #155 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46651970260), 196 unit tests; all historical experiments and NCA-1.5l evaluation passed  
**NCA-1.5l artifact:** `nca-1-5l-checkpoint-gossip-results`, ID `15489769517`  
**NCA-1.5k verified HEAD:** `d0f3c3034d97db5d8cc843931c6377b2c121c6b8`; [Run #151 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46649697897), 189 tests  
**Last verified main HEAD:** `66299643fe96305dad263df5dca4a4f519fde7cd`; [Run #78 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46626457840)  
**Research PRs #1–#10:** all open and unmerged; no merge action has been taken  
**Repository:** https://github.com/xinghunbuxiu/nca

## NCA-1.5l — Cross-node checkpoint gossip (implemented; CI passed)

- Module: `nca/checkpoint_gossip.py`.
- Tests: `tests/test_checkpoint_gossip.py` (7 adversarial mechanism tests).
- Evaluator: `experiments/evaluate_checkpoint_gossip.py`.
- Bilingual protocol: `docs/NCA_15L_CHECKPOINT_GOSSIP.md`, `docs/NCA_15L_CHECKPOINT_GOSSIP.zh-CN.md`.
- CI evaluates checkpoint gossip and uploads `nca-1-5l-checkpoint-gossip-results`.
- Run #155 on exact implementation HEAD c0111a1 passed: 196 unit tests and all historical evaluation steps.
- Evaluator outcomes: matching views = CONSISTENT; same-sequence split view = EQUIVOCATION; older peer view = STALE_OR_BEHIND.
- The older-view result explicitly keeps `rollback_proven=False`; every report keeps `independence_proven=False`.

### Protocol outcomes

- Same ledger + same sequence + different signed head: `EQUIVOCATION`.
- Lower latest peer sequence: `STALE_OR_BEHIND`, not proven rollback.
- A retainer's own signed receipt history regresses: `RECEIPT_REGRESSION`.
- Missing/unexpected peer: `INCOMPLETE_PEERS`.
- Invalid receipt chain or checkpoint binding is rejected.

### Known limits

Receipt signatures authenticate retention declarations, not actual durable storage. Embedded checkpoint signature verification does not reconstruct the full checkpoint-authority history chain. Different source IDs do not prove real-world or administrative independence. Same-sequence conflicting views do not establish which view is correct. A lower peer view may be caused by offline state, delay, partition, or rollback. No network transport, peer discovery, consensus, quorum finality, Byzantine fault tolerance, automatic repair, trusted timestamp, durable global replay store, or FactMemory integration.

## Immediate next research task

**NCA-1.5m — independently anchor and exchange retainer receipt-log heads.** Determine whether receipt-log rollback can be detected when a peer later presents an older signed receipt chain. Distinguish:
1. a valid but stale prefix;
2. a missing suffix due to incomplete synchronization;
3. a retainer's newly signed regression;
4. equivocation across peers;
5. malicious or forged acknowledgements.
Do not call stale/incomplete data a proven rollback. Do not claim consensus or real-world independence.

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
