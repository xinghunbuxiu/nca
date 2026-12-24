# DIALOGUE-FOUNDATION-01 — bounded multi-turn dialogue shell

**Status: implemented prototype; not a general conversational-understanding claim.**

## Data flow
1. Append the exact user utterance as an immutable raw observation with a session-scoped turn ID.
2. Run the existing conservative intent gate.
3. Route supported questions to the evidence-backed cognitive cycle.
4. Route other utterances through existing fact ingestion. Unsupported, ambiguous, conditional, reported, and uncertain inputs remain raw observations and are not promoted to facts.
5. Produce deterministic responses distinguishing recorded facts, evidence-backed answers, conflicts, and unknowns.
6. Append the assistant response linked to the user turn.
7. Snapshot/restore turns, raw observations, facts, and cognitive event history together.

## Implemented scope
- Multi-turn local session and exact user-input preservation.
- Reuse of current fact parser and symbolic inference engine.
- Direct/derived answer, conflict, and unknown response states.
- Append-only turn sequence and reply linkage.
- Snapshot and local JSON save/load.

## Explicit limitations
- No open-domain semantic parser, general request execution beyond the narrow tasks in [DIALOGUE-TASKS-01](../DIALOGUE-TASKS-01/README.md), robust coreference resolution, or free-form generation.
- Questions outside the finite question grammar return UNKNOWN.
- The intent gate is not a general speech-act or task-understanding model.
- Response templates are presentation only, not evidence of understanding.
- Local in-memory prototype with JSON checkpointing; no concurrent/distributed store.
- No external LLM participates in the core path.

Initial tests cover raw-input retention, later-turn fact queries, unknown rejection, contradictory evidence, ambiguity/reporting, turn linkage, and checkpoint continuation. Passing them establishes only this bounded behavior.


## Structured historical references

The dialogue response exposes a bounded `reference_resolution` trace for explicit ordinal references (for example, "第二条记录") and exact immediate-prior references (for example, "刚才那条记录"). Resolution is performed against prior raw observations, excluding the current request. It returns provenance fields and linked fact/event counts. When explicitly asked for the record contents, the session replays the exact raw observation; a missing reference abstains instead of substituting a nearby record. It does not silently convert the referenced observation into a fact or select a fact within a multi-fact observation.
