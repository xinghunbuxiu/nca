# NCA Evidence Provenance Grouping v0.1

## Contract

`nca/evidence_provenance.py` accepts evidence descriptors containing exactly:

- `evidence_id`: unique evidence identifier;
- `provenance_root`: declared root source or origin identifier;
- `derived_from`: zero or more evidence IDs used to produce this item.

Evidence sharing a declared root is grouped. Evidence connected by any
transitive derivation path is also grouped, even if its immediate declared
roots differ. Unknown parents, duplicate IDs, duplicate parent references,
self-dependencies, and cyclic derivation graphs are rejected.

## Interpretation

The output distinguishes:

- `SHARED_PROVENANCE`: multiple evidence items are known to share a declared
  root or derivation lineage;
- `DECLARED_SEPARATE_UNVERIFIED`: no shared root or explicit dependency was
  declared in the supplied graph.

The second status does NOT mean the evidence is actually independent. Hidden
shared sources, copied data, common training corpora, or undisclosed upstream
model dependence cannot be inferred by this deterministic module.

Group counts are lineage diagnostics only. They are not evidence weights,
truth probabilities, or a basis for automatically accepting a claim. The
principle remains: multiple channels agreeing is not equivalent to independent
evidence.

## Boundaries

This v0.1 module does not yet create Evidence knowledge records, verify
provenance declarations, inspect document similarity, inspect model lineage,
or integrate evidence adjudication into the bounded Learning Cycle. Those are
separate follow-on tasks.
