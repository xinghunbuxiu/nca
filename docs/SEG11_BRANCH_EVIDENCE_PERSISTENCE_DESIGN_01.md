# SEG-11 Branch Evidence Persistence — Design 01

## Question

When an exact three-candidate structural branch recurs across observations, what is repeated: the structural instance, the event, the independent root, or the source?

## Design

- Enumerate every connected three-candidate motif instance using the existing occurrence-level triad audit.
- Group comparable instances by exact ordered candidate identities, normalized spans, and edge topology. Grouping does not merge instances.
- Resolve each member event through the existing multi-parent lineage accountant.
- Count unique root event IDs once per structural profile.
- Count source diversity only from roots with one unambiguous source identity.
- Preserve instance IDs, observations, context, timestamp, occurrence IDs, event IDs, root IDs, and full member provenance.
- Keep missing-parent lineage unresolved; do not promote it to independent support.
- Do not infer disappearance from absence in a later observation.

## Explicit distinctions

1. Repeated observation with one shared root: recurrence, not independent replication.
2. Derived replay: inherits root support and adds no independent root.
3. New root event from the same source: increases independent event count, not source diversity.
4. New root event from a different source: increases both independent event and source counts.
5. Different normalized geometry or edge topology: separate structural profile.

## Claim boundary

The fixture validates structural grouping and lineage-aware accounting mechanics only. It does not establish wordhood, semantic validity, segmentation accuracy, or P2 evidence.
