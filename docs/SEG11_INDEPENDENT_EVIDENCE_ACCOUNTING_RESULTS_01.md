# SEGMENTATION-11 Independent Evidence Accounting — Results 01

## Evidence boundary

This is a project-authored controlled fixture used to validate event-lineage accounting. It is not a natural-language corpus and does not establish linguistic validity, segmentation accuracy, semantic understanding, or P2 qualification. No external corpus was downloaded.

## Design separation

The occurrence archive and independent-evidence accounting are deliberately separate:

- Every occurrence record is preserved, including duplicates and derived records.
- A repeated `event_id` is one event, even if it appears in multiple occurrence records.
- `derived_from_event_id` or `derived_from_event_ids` links a copied or derived event to one or more parent lineages. The multi-parent form preserves a provenance DAG rather than forcing all derivations into a single chain.
- A derived chain contributes the root event once, not one independent event per derivative.
- A missing parent remains unresolved and contributes no independent root support.
- Cyclic lineage and conflicting parent assignments are rejected.
- If one root event has conflicting source-node identities, its source identity is marked ambiguous and is not counted as independent source diversity.

This does not delete, merge, or rewrite archive records. It only changes how support is accounted for.

## Controlled fixture result

| Measure | Result |
|---|---:|
| Occurrence records preserved | 6 |
| Unique event IDs | 5 |
| Independent root events | 2 |
| Unresolved events | 1 |
| Independent source nodes | 2 |

For candidate `motif-cloud-boat`:

- 6 occurrence records remain visible.
- 5 unique event IDs are present.
- `evt-A` is a root event.
- `evt-B` derives from `evt-A`, so it does not add an independent root.
- `evt-C` is a separate root event.
- `evt-D` points to a missing parent and remains unresolved.
- `evt-E` has two parents (`evt-A` and `evt-C`) and therefore retains both root lineages without becoming a new independent root.
- Independent support is therefore 2 root event lineages, not 6 occurrences or 5 event IDs.

The artifact preserves each event's occurrence IDs, observation IDs, source-node IDs, candidate IDs, parent event, root event, and lineage status.

## Source identity ambiguity guard

A further adversarial test supplies two records with the same root event ID but conflicting source-node IDs. The accounting does not count both as independent sources. It reports that root event under `independent_source_identity_ambiguous_root_event_ids` and excludes it from the independent source count.

This is conservative: ambiguous provenance is not silently promoted to independent evidence.

## Verification

- Twelve evidence-accounting tests pass, covering duplicate events, derived chains, independent roots and sources, missing parents, cycles, conflicting parents, conflicting source identities, and duplicate occurrence IDs.
- The SEG-11 Sequence Dependence workflow passed on the current research head and uploaded JSON and Markdown artifacts.
- No winner, composite score, or segmentation path is produced.

## Remaining limitations and next step

The current lineage contract supports one or multiple explicit parent event IDs and resolves a directed acyclic provenance graph. It does not yet model signed origin attestations, external checkpointing, or a complete authenticated copy/forwarding history. Those must be explicit evidence fields rather than inferred from repeated text or timestamps.

Next, test multi-parent provenance and partial source conflicts while preserving the original event graph. Do not collapse the archive to one representative record.
