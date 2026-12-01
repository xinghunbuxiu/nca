# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Latest research PR:** [PR #11 — NCA-1.5m receipt-head anchors](https://github.com/xinghunbuxiu/nca/pull/11), open/unmerged  
**PR #11 base:** `research/nca-1-5l-checkpoint-gossip` (stacked, incremental diff)  
**Current research branch:** `research/nca-1-5m-receipt-head-anchors`  
**NCA-1.5m verified HEAD:** `7e4fdf660a00aa76d568f311c4869ab688f576e7`  
**NCA-1.5m CI:** [Run #164 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46653957447), 206 unit tests; all historical experiment steps and NCA-1.5m evaluator passed  
**NCA-1.5m artifact:** `nca-1-5m-receipt-head-anchor-results`, ID `15492146567`  
**NCA-1.5l verified HEAD:** `4bb9b587b1571fefd4bc4864dc39f8362abae82f`; [Run #158 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46652134930)  
**Last verified main HEAD:** `66299643fe96305dad263df5dca4a4f519fde7cd`; [Run #78 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46626457840)  
**Research PRs #1–#11:** open and unmerged; no merge action has been taken  
**Repository:** https://github.com/xinghunbuxiu/nca

## NCA-1.5m — Independent retainer receipt-head anchoring (implemented; CI passed)

- Module: `nca/receipt_head_anchors.py`.
- Tests: `tests/test_receipt_head_anchors.py` (10 mechanism tests).
- Evaluator: `experiments/evaluate_receipt_head_anchors.py`.
- Bilingual docs: `docs/NCA_15M_RECEIPT_HEAD_ANCHORS.md`, `docs/NCA_15M_RECEIPT_HEAD_ANCHORS.zh-CN.md`.
- CI evaluates the new protocol and uploads `nca-1-5m-receipt-head-anchor-results`.
- Run #164 passed on exact HEAD 7e4fdf6: 206 unit tests and all historical experiment steps.
- NCA-1.5m evaluator passed 3/3 assertions: matching attested head, valid prefix behind a previously attested head, and newer unanchored head.
- The evaluator explicitly keeps `rollback_proven=false` and `independence_proven=false`.

### Protocol outcomes

- `MATCHES_ATTESTED_HEAD`: presented receipt head exactly matches a witness-retained envelope.
- `BEHIND_PREVIOUSLY_ATTESTED_HEAD`: presented valid chain is older than a previously attested receipt head. This proves the presentation is behind that retained statement, not why.
- `UNANCHORED_NEW_HEAD`: current chain is newer than supplied witness attestations.
- `RETAINER_EQUIVOCATION`: two different valid retainer-signed receipt envelopes exist at the same sequence.
- `WITNESS_VIEW_REGRESSION`: a witness later signs an observation of a lower retainer receipt sequence.
- Missing witness and invalid witness evidence have separate statuses.
- A witness can maintain a single global attestation chain across multiple retainers; verifier validates the chain before filtering the target.

### Known limits

Witness signatures authenticate declarations, not durable storage. An older presented prefix may be caused by incomplete transfer, offline recovery, delay, or physical rollback. Same-sequence signed conflicts do not identify which version was first served without trusted ordering evidence. A newer head is unanchored, not invalid. Witness public-key enrollment and real-world identity remain trusted inputs. No transport, peer discovery, durable backend, consensus, quorum, Byzantine fault tolerance, trusted timestamp, or FactMemory integration.

## Immediate next research task

**NCA-1.5n — finite trust root and witness-log anchoring.** Avoid an infinite regress in which every witness attestation log needs another witness, whose log needs yet another witness. Compare explicit finite options:
1. operator-managed offline root checkpoint key;
2. a small fixed set of independently retained public checkpoint digests;
3. periodic public transparency publication;
4. cross-organization receipts with explicit trust assumptions.
Define threat model, recovery, key rotation/revocation, and what happens when all external anchors are unavailable. Do not call any option consensus unless implemented and tested.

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
