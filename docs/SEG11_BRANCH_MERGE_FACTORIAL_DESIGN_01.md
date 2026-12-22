# SEG-11 Branch/Merge Factorial — Design 01

## Question
Does the lineage audit preserve all candidate-overlap hypotheses through repeated split, cross-branch reconvergence, re-split, and re-merge without selecting a winner or multiplying independent evidence?

## Controlled topology
Six ordered snapshots contain ten motif instances:
- A0 splits to A1 and A2.
- A1 branches to B1 and B2; A2 branches to B2 and B3. B2 is an intentional cross-branch reconvergence.
- B1, B2, and B3 all overlap C0.
- C0 splits to D1 and D2.
- D1 and D2 both overlap E0.

The expected adjacent-snapshot edge set is predeclared as fourteen edges. Candidate overlap, not a hidden label, induces each edge.

## Evidence lineage
All motif events after A0 explicitly declare derivation from their structural parents. The entire motif DAG therefore has one independent root event, event-A0, despite multiple paths. The experiment asserts exact path multiplicity and exact root-event accounting separately.

## Assertions
- Retain all ten motif instances and all fourteen expected edges.
- Preserve the path counts at cross-branch join B2 and subsequent joins C0/E0.
- Retain the complete ancestor union at each merge.
- Keep eight final structural paths distinct from independent evidence count.
- Be invariant to input row order.

## Scope
This is a project-authored structural bookkeeping fixture. It cannot establish natural-language word boundaries, semantic validity, causal ancestry, or P2 performance. Natural corpus evaluation remains blocked pending licensing and annotation-boundary review.
