# NCA — Current State and Session Handoff

**Last updated:** 2026-12-01  
**Latest research PR:** [PR #10 — NCA-1.5l checkpoint gossip](https://github.com/xinghunbuxiu/nca/pull/10), open/unmerged  
**Current milestone branch:** `research/nca-1-5m-receipt-head-anchors`  
**NCA-1.5m base:** NCA-1.5l final handoff HEAD `4bb9b587b1571fefd4bc4864dc39f8362abae82f`  
**NCA-1.5l verified CI:** [Run #158 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46652134930), 196 tests and all historical experiment steps  
**NCA-1.5l artifact:** `nca-1-5l-checkpoint-gossip-results`, ID `15490840219`  
**Last verified main HEAD:** `66299643fe96305dad263df5dca4a4f519fde7cd`; [Run #78 — success](https://github.com/xinghunbuxiu/nca/actions/runs/46626457840)  
**Research PRs #1–#10:** open and unmerged before NCA-1.5m; no merge action has been taken  
**Repository:** https://github.com/xinghunbuxiu/nca

## NCA-1.5m — Independent retainer receipt-head anchoring (implementation submitted; CI pending)

- Module: `nca/receipt_head_anchors.py`.
- Tests: `tests/test_receipt_head_anchors.py` (9 mechanism tests).
- Evaluator: `experiments/evaluate_receipt_head_anchors.py`.
- Bilingual docs: `docs/NCA_15M_RECEIPT_HEAD_ANCHORS.md`, `docs/NCA_15M_RECEIPT_HEAD_ANCHORS.zh-CN.md`.
- CI now runs the evaluator and uploads `nca-1-5m-receipt-head-anchor-results`.
- Branch starts from NCA-1.5l verified handoff HEAD `4bb9b587b1571fefd4bc4864dc39f8362abae82f`.
- PR #10 remains open/unmerged; NCA-1.5m PR should stack on the NCA-1.5l branch to avoid repeating prior work.
- No NCA-1.5m Actions result has yet been verified.

### Protocol outcomes

- `MATCHES_ATTESTED_HEAD`: presented receipt head exactly matches witness-retained envelope.
- `BEHIND_PREVIOUSLY_ATTESTED_HEAD`: presented valid chain is older than a previously attested receipt head. Does not prove why.
- `UNANCHORED_NEW_HEAD`: current chain is newer than supplied witness attestations.
- `RETAINER_EQUIVOCATION`: two different valid retainer-signed receipt envelopes exist at the same sequence.
- `WITNESS_VIEW_REGRESSION`: a witness later signs an observation of a lower retainer receipt sequence.
- Missing witness and invalid witness evidence have separate statuses.
- All reports retain `rollback_proven=False` and `independence_proven=False`.

### Known limits

Witness signatures authenticate declarations, not durable storage. An older presented prefix may be caused by incomplete transfer, offline recovery, delay, or physical rollback. Same-sequence signed conflicts do not identify which version was first served without trusted ordering evidence. A newer head is unanchored, not invalid. Witness public-key enrollment and real-world identity remain trusted inputs. No transport, peer discovery, durable backend, consensus, quorum, Byzantine fault tolerance, trusted timestamp, or FactMemory integration.

## Immediate next steps

1. Create NCA-1.5m PR with base `research/nca-1-5l-checkpoint-gossip`.
2. Verify Actions on exact final HEAD, full unit suite, historical experiments, evaluator, and artifact.
3. Fix actual failures and preserve failed run evidence.
4. After CI success, update this handoff with exact HEAD/run/artifact.
5. Next research question: how to independently anchor witness attestation logs without unbounded recursive attestation chains; explicitly define the finite trust root and external storage assumptions.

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
