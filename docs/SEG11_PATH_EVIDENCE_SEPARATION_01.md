# SEG-11 Path / Evidence Separation 01

## Purpose

The candidate path lattice measures geometric compatibility of candidate spans over exact source offsets. It does not measure independent evidence and does not rank segmentation hypotheses.

This extension projects the existing lineage-aware evidence accounting over the exact archived occurrence set represented by lattice arcs.

## Separate dimensions

- **Path count:** number of complete offset-compatible candidate paths.
- **Independent root-event count:** unique root events after resolving derivation lineage.
- **Independent source count:** known, unambiguous source identities attached to root events only.
- **Observed source count:** all observed source identities, including derived events.
- **Lifecycle state:** adjudication status of candidate-support links; not a quantity of evidence.

Repeated occurrences from one root event remain archived but count as one independent root event. A derived event with a new source remains visible as a derived-event source and does not become an independent root source. Missing or ambiguous root-source identity remains unresolved.

## Invariants

The projection requires a one-to-one exact mapping between archived occurrences and lattice arcs. It does not mutate path counts or arc identity. Evidence accounting is delegated to the existing lineage-aware evidence auditor.

## Claim boundary

PATH_TOPOLOGY_AND_ROOT_EVENT_ACCOUNTING_ONLY_NOT_LINGUISTIC_VALIDITY

All current runner data remains a project-authored controlled fixture. This work does not validate natural-language token boundaries, semantics, or segmentation accuracy.
