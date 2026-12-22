# SEG-11 Branch Context Temporal Evolution — Design 01

## Objective

Join structural branch recurrence, context transitions, temporal snapshots, and lineage-aware support without collapsing these dimensions into one score.

## Method

1. Resolve the complete event-lineage DAG over all supplied occurrences before temporal partitioning. This permits a derived event in a later snapshot to inherit a root observed earlier.
2. Reuse the branch-evidence persistence audit to group exact candidate/span/edge signatures while preserving every motif instance.
3. Project each structural profile into timestamp snapshots.
4. Report three independent transition axes:
   - structural recurrence across snapshots;
   - context-set stability, expansion, contraction, or change;
   - new root-event and new source-node support.
5. Keep missing snapshots as unobserved, not deleted.

## Interpretation boundaries

A context migration does not create independent evidence. A derived replay does not create a root. A new root from an existing source increases root-event support only. A new root from a new source increases both. No winner, segmentation path, or linguistic truth is inferred.
