# SEG-11 Candidate Support Link Lifecycle — Design 01

- Occurrences and original candidate ownership are immutable.
- Associations begin PROPOSED; only ACCEPTED links count as active support.
- REJECTED, RETRACTED and SUPERSEDED links remain in history.
- Events must name the exact preceding state; stale/illegal transitions fail closed.
- Split/merge never transfers support implicitly. A child needs an explicit link. derived_from_link_id records provenance only and does not inherit state.
- Retraction changes association state, never deletes an occurrence or changes event lineage.
- Controlled fixtures validate bookkeeping only, not linguistic validity or P2 readiness.
- Distributed concurrent ordering and signed reviewer receipts remain deferred.
