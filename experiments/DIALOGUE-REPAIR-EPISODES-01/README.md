# Repair Episode Registry — Foundation 01

Status: integrated into DialogueSession as an append-only lifecycle archive. The legacy single pending pointer remains as a compatibility cursor; the registry is authoritative for counting open episodes and refusing unsafe automatic association.

## Purpose

The dialogue shell previously held one mutable pending_dialogue_repair value. That is sufficient for one outstanding cue, but it cannot safely represent multiple independent repair requests. This foundation introduces a registry whose episodes have independent identities and append-only lifecycle events.

## Episode evidence

Each episode preserves its unique episode ID and immutable cue turn ID/text/trace; exact candidate target references supplied by a caller; replacement turn ID and raw replacement evidence when completed; current lifecycle status and IDs of all lifecycle events.

The registry does not infer targets, normalize propositions, or decide which cue a later sentence belongs to. Those decisions remain the responsibility of the dialogue resolver and must be grounded in exact evidence.

## State model

OPEN -> TARGETS_IDENTIFIED -> NEEDS_REPLACEMENT -> AMBIGUOUS | NO_CHANGE | COMPLETED | ABANDONED

NEEDS_REPLACEMENT -> TARGETS_IDENTIFIED -> AMBIGUOUS | NO_CHANGE | COMPLETED | ABANDONED

Only COMPLETED and ABANDONED are terminal. AMBIGUOUS and NO_CHANGE remain open so a later explicit clarification or corrected replacement can continue the same episode. Completion requires exactly one target reference plus replacement turn ID and evidence. Ambiguity requires at least two candidates and deliberately stores no selected target.

## Integrity checks

Snapshot restoration checks unique, session-scoped episode and event IDs; contiguous event sequence and episode ownership; event-history ordering against each episode's event references; current episode state against its final event; and cue/replacement evidence field types.

This is structural integrity, not cryptographic tamper resistance. A caller that can rewrite the entire snapshot can rewrite both state and history.

## Tests

 tests/test_repair_episodes.py covers multiple independent episodes, completion evidence requirements, ambiguity preservation, lifecycle restore, terminal-state enforcement, event sequence tampering, state/history mismatch, and duplicate cue rejection.

## Remaining integration work

Before this registry can replace the legacy single pending field, the dialogue runtime must persist the registry in DialogueSession.snapshot/restore; create episodes from validated correction cues; resolve a replacement against all open episodes without selecting the most recent cue by default; abstain when multiple open episodes remain compatible; link each completion/ambiguity/no-change result to the exact episode and target/replacement evidence; and define an explicit user disambiguation path for multiple pending episodes.

No natural-dialogue accuracy claim follows from this deterministic registry. Natural corpus qualification remains blocked pending lawful, independently reviewed data.
