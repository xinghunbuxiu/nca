# SEGMENTATION-11 Candidate Identity Lineage — Results 01

## Question
When candidate structures split, merge, or undergo revision, can historical occurrences remain traceable without reassignment or duplication?

## Controlled fixture
Three occurrence records span two initial candidate identities. The transition graph contains one split and one merge. Occurrence records retain their original candidate IDs; later identities are connected through explicit transition edges.

## Expected invariants
- Historical candidate ownership is immutable.
- A split can make one historical candidate an ancestor of multiple later identities, without cloning its occurrence.
- A merge retains the ancestry of every input candidate.
- A merge following a split preserves the complete transition path.
- Candidate identity transitions do not create event roots or independent evidence.
- Event lineage and candidate identity lineage remain separate graphs.
- Cyclic transitions and invalid split/merge cardinalities are rejected.

## Claim boundary
Project-authored controlled fixtures only. This validates identity and provenance bookkeeping, not candidate quality, wordhood, semantic validity, or segmentation accuracy. No natural-language corpus was downloaded; P2 remains blocked.
