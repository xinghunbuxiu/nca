# SEGMENTATION-11 Relationship Evolution — Results 01

## Scope

This experiment compares candidate relationship topology across timestamped observations. It is downstream of the existing occurrence relationship network and does not modify candidate generation, alignment, or evidence lineage.

## Protocol

- Build one relationship snapshot per observation using the existing relation-network implementation.
- Require one explicit-timezone timestamp per observation and unique timestamps across distinct observations.
- Track relation identity by relation type, candidate IDs, and exact endpoint surfaces; preserve spatial endpoint direction for partial-overlap relations.
- Distinguish first observation, consecutive observation, and re-observation after a gap.
- Report a relation absent from the next snapshot as `NOT_OBSERVED_IN_NEXT_SNAPSHOT`; absence is not proof of disappearance.
- Preserve changed surface variants as distinct relation signatures; retain full occurrence rows plus event/source/context provenance on relation evidence; no merge, winner, or segmentation path.

## Fixture coverage

The authored fixture includes a partial-overlap relation that recurs after a gap, a consecutive relation recurrence, changed endpoint surface, and later snapshots where earlier relations are not observed.

## Interpretation boundary

This tests temporal bookkeeping and observed topology transitions only. It cannot establish that a relation truly ceased to exist, that candidate surfaces are semantically equivalent, or that a segmentation is linguistically valid.

**Evidence class:** project-authored controlled fixture only. No natural-language corpus downloaded. P2 remains blocked.
