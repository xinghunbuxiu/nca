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


## Bounded conversational focus across follow-ups

The session may carry one explicitly resolved subject across consecutive, supported anaphoric questions. The focus is created only when the preceding resolution identified exactly one subject from active facts, and is cleared when an intervening turn does not establish a new unique subject or resolve through that focus. The focus and its anchor turn ID are included in session snapshots.

This is a narrow continuity mechanism, not general coreference resolution. It does not infer a subject from arbitrary prose, preserve a focus through unrelated turns, resolve plural/multiple candidates, or claim human-level discourse understanding. The raw utterance remains unchanged; the normalized subject-bearing query is used only for the bounded evidence lookup.


### Focus provenance validation

A restored or carried focus is accepted only when its anchor ID identifies an actual user turn in the same session and an active fact from that exact source turn still supports the same subject. A stale focus is cleared and the anaphoric question returns to clarification rather than borrowing superseded evidence. Snapshot restoration rejects a focus whose anchor cannot be validated. This remains a single-subject, source-linked continuity rule, not general discourse memory.


## Explicit topic recall (bounded)

The session supports explicit topic selection with exact known subject names using commands such as `回到植物` or `继续说猫`. A selection is accepted only when that exact subject occurs in active facts and a user-turn source can be found for the active evidence. The selected focus is then used for the next supported anaphoric follow-up, allowing a user to switch between previously recorded subjects and return to an earlier one. Unknown subjects are rejected without creating facts or focus.

This is not automatic topic segmentation, semantic similarity search, or general long-term discourse tracking. It requires an explicit subject name and an existing active fact; it does not infer aliases, synonyms, or implicit topic transitions. The session also keeps a subject-keyed registry of previously visited topic focuses, including explicit selected-fact or selected-object state. Switching back to an exact topic restores that topic's still-valid focus; snapshot restoration validates every registry entry against active evidence, and corrections prune only entries whose evidence has actually become stale. This is explicit topic-state persistence, not automatic topic discovery.

A successful topic-selection trace also returns the active fact evidence attached to the selected source turn (relation, object, polarity, source ID, and original evidence text). Superseded evidence is excluded. This makes the focus auditable and allows snapshot-restoration tests to verify that the selected topic is grounded in the currently active evidence rather than merely in a historical mention.

The carried topic focus now stores exact fact references (subject, relation, object, polarity, source, and original evidence) rather than only a subject/turn pair. The same reference shape is returned in the topic-selection trace. Snapshot restoration validates every stored reference against the active fact archive; forged, stale, or mismatched references invalidate the focus. Legacy schema-1 snapshots that contain only the subject and anchor remain readable and are validated against active subject evidence.

Topic evidence is aggregated across all active facts for the exact subject, including facts learned in separate user turns. The anchor remains the most recent user turn that contributed active evidence, while the fact-reference set preserves each fact's own source. Snapshot validation requires an exact set match with all currently active facts for that subject: omitted, duplicated, forged, stale, or extra references invalidate the focus.

A selected topic also supports explicit topic-local ordinal lookup using forms such as “主题内第 2 条事实是什么？”. Ordinals are evaluated against that topic's active fact archive order, not the global fact archive. The lookup returns source evidence and preserves the selected topic for subsequent scoped queries. If no valid topic is selected, it returns NEEDS_TOPIC_CONTEXT; if the ordinal is outside the topic's active set, it returns TOPIC_FACT_REFERENCE_NOT_FOUND and never falls back to a global ordinal.

Within a selected topic, a user may explicitly select one fact with “选择主题内第 2 条事实”. The exact fact identity is stored in the topic focus and can be referenced by “这条事实的原文是什么？”. The selected reference is validated against active evidence during snapshot restoration; forged or superseded references invalidate the focus. This is explicit fact-level disambiguation, not automatic semantic resolution of ambiguous pronouns or entities.

A topic object can also be selected explicitly with “选择主题内对象地球”. This selects an exact object value appearing in an active fact whose subject is the current topic. “这个对象有哪些事实？” then returns the active topic facts with that object value. Unknown objects are not approximated. The object focus stores the exact supporting fact references and snapshot restoration validates the complete active evidence set; this remains exact string matching rather than entity linking or open-domain coreference. Snapshot boundaries deep-copy nested turn, correction, and focus state so edits to an exported snapshot or its restore input cannot mutate a live session. Fact selection and object selection are mutually exclusive focus modes. Restored turn logs must contain complete user/assistant pairs, alternate speakers, use unique turn IDs, keep user `reply_to` empty, and link each assistant turn to the immediately preceding user turn; malformed reply graphs are rejected rather than repaired. Each user turn must also retain byte-for-byte-equivalent text to its immutable raw observation, and its ID must match the session/sequence namespace; a valid observation hash alone cannot authorize altered dialogue text.
