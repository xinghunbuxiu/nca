# Repair Episode Registry — Foundation 01

Status: integrated into DialogueSession as an append-only lifecycle archive. The legacy pending-repair field remains as a compatibility cursor for the currently selected episode; the registry is authoritative for episode identity, lifecycle, and pending count.

## Purpose

A single mutable pending repair cannot represent multiple independent correction cues. The registry gives each cue an independent episode identity and append-only lifecycle history.

## Evidence model

Each episode preserves:
- unique episode ID and immutable cue turn ID, text, and surface-cue trace;
- exact candidate target references supplied by the dialogue resolver;
- replacement turn ID and raw replacement evidence when completed;
- current status and IDs of all lifecycle events.

The registry does not infer intended targets, normalize propositions, or select a cue from temporal proximity. Those decisions must be grounded in explicit evidence or an explicit user selection.

## State model

OPEN -> TARGETS_IDENTIFIED | NEEDS_REPLACEMENT | AMBIGUOUS | NO_CHANGE | COMPLETED | ABANDONED

AMBIGUOUS and NO_CHANGE remain open and can transition again after clarification or a changed replacement. COMPLETED and ABANDONED are terminal.

Completion requires exactly one target reference plus replacement turn ID and evidence. Ambiguity requires at least two candidate references and stores no selected target.

## Dialogue integration

DialogueSession now:
- creates an episode for each validated incomplete correction cue;
- persists and restores the registry in session snapshots;
- validates episode cue text and cue trace against immutable user turns;
- records completion, ambiguity, and no-change transitions against the selected episode;
- refuses automatic association when multiple episodes are open and none is explicitly selected;
- supports deterministic selection with the command “选择第N个待处理纠错事件”;
- after one selected episode completes, automatically selects the sole remaining episode, but requires explicit selection again if multiple remain;
- closes a superseded legacy pending episode as ABANDONED;
- migrates older snapshots containing only the legacy pending-repair field into a one-episode registry.

When multiple episodes are open and none is selected, a replacement proposition remains in the raw Observation archive but is not promoted into facts and cannot revise knowledge.

## Integrity boundary

Snapshot restoration checks unique session-scoped episode and event IDs, contiguous event sequence, episode ownership, lifecycle event ordering, current status against the final event, and cue evidence against immutable dialogue turns. Completed episodes are additionally cross-validated against a one-to-one archived FactRevision mapping. The cue and replacement must both be immutable user turns, the cue must precede the replacement, and replacement evidence must equal the exact replacement-turn content. Reusing one revision for multiple completed episodes is rejected; a self-consistent but misbound episode/event projection is rejected.

This is structural integrity, not cryptographic tamper resistance. A caller able to rewrite the entire snapshot can rewrite both state and history.

## Tests

- `tests/test_repair_episodes.py`: multiple independent episodes, completion evidence requirements, ambiguity preservation and retry, lifecycle restore, terminal-state enforcement, event sequence tampering, state/history mismatch, and duplicate cue rejection.
- `tests/test_dialogue.py`: dialogue integration, snapshot restore, multi-episode abstention, explicit episode selection, sequential completion, ambiguity retry, no-change retry, immutable cue binding, topic switching with a selected repair, and archive correction while multiple repairs remain pending.

## Remaining work

- Continue adding adversarial interleaving tests for repair episodes, topic focus, and explicit archive corrections, including snapshot/restore boundaries.
- Continue to abstain when cue-to-replacement association is not uniquely established.

No natural-dialogue accuracy claim follows from this deterministic registry. Natural corpus qualification remains blocked pending lawful, independently reviewed data.
