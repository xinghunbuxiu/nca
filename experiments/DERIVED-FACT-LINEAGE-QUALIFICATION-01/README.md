# Derived Fact Lineage Qualification 01

This experiment introduces a separate archive for bounded symbolic derivations.
A derivation is not inserted into the user-asserted FactMemory.

## Scope

- Exact parent Fact references (all Fact fields, including evidence and source).
- Explicit rule IDs and versions for the two currently implemented inference rules.
- Restore-time validation that parents exist and structurally prove the declared conclusion.
- Reconciliation projections: ACTIVE, STALE, INVALIDATED, UNVERIFIABLE.
- Superseded parents yield STALE; absent parents yield UNVERIFIABLE.

## Limits

This is a local integrity mechanism, not cryptographic authenticity. It does not
prove that source statements are true, that the rule system is complete, or that
the system understands unrestricted natural language. Rule versions are currently
a small in-code registry, not a plugin or migration framework. Derivation records are persisted in DialogueSession snapshots and their status projections are
included in dialogue responses. The current inference engine still derives only from base
FactMemory facts; it does not yet consume earlier derivation records as premises.


## Rule registry and historical-version policy

The derivation archive now uses an immutable, version-addressed rule registry.
New derivations may only be created with the current registered version. Historical
versions remain auditable only while their exact validator definition is retained.
If a historical definition is retired, its records remain loadable with their
original rule identity but reconcile to `INVALIDATED`; they are never silently
reinterpreted under the current rule. Known historical validators are re-run on
restore. The registry is code-owned and immutable at runtime; this is version
governance, not a signed or remotely trusted rule-distribution mechanism.
