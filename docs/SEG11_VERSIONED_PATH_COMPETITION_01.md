# SEGMENTATION-11 versioned path competition

The versioned path audit accepts raw hypothesis-version rows, explicit lineage
transition rows, and explicit accepted-association version bindings. It calls
the lineage auditor itself before constructing the current projection. A caller
cannot supply a precomputed `active_leaf` flag as authority.

Only explicitly accepted assignments bound to validated active-leaf versions
enter current path competition. Assignments bound to non-leaf versions remain
in the historical output. Revision keeps one logical hypothesis identity, so
its prior and current versions do not compete against one another. Split, merge,
and restructure targets receive no inherited occurrence assignments: each
target requires its own explicit accepted association and version binding.

The output includes both the validated lineage and version-binding audits,
current path competition, and historical assignment references. The accepted
candidate arcs remain part of the path lattice according to their lifecycle;
excluding a historical semantic assignment from current competition does not
rewrite or delete the underlying candidate arc.

This is a governance and combinatorial compatibility check, not a linguistic
adjudicator. Controlled fixtures establish only the implementation contract.
No winner, preferred path, automatic rejection, evidence inheritance, or
independent evidence is produced.

Claim boundary:
`VERSION_SCOPED_PATH_COMPATIBILITY_ONLY_NOT_LINGUISTIC_VALIDITY`.
