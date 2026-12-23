# SEGMENTATION-11 versioned path competition

## Purpose

This audit projects accepted hypothesis assignments onto immutable hypothesis
versions and then evaluates path compatibility among the assignments that are
current at the audited lineage snapshot.

It is a governance and combinatorial compatibility check, not a linguistic
adjudicator. Controlled fixtures establish only the implementation contract.

## Current versus historical assignments

1. An accepted identity association must have exactly one explicit immutable
   version binding, as required by
   `NCA-SEG11-HYPOTHESIS-VERSION-BINDING-01`.
2. A version marked `active_leaf=true` by the validated lineage audit is
   eligible for the current projection.
3. Accepted bindings to non-leaf versions remain in
   `historical_assignments`; they are not copied to descendants and do not
   enter current competition.
4. Split, merge, and restructure targets receive no assignments unless a new
   accepted association explicitly binds occurrences to the target version.
5. A revision retains its logical hypothesis ID. Historical and current
   versions of that same logical hypothesis are not treated as competing
   hypotheses.
6. Competition edges identify both logical hypothesis IDs and immutable
   version IDs.

## Integrity checks

The versioned audit re-runs the version-binding auditor from its explicit
binding rows and rejects a supplied binding projection that differs. It checks
that each accepted association's bound version exists and has the same logical
hypothesis ID. It reconstructs the current identity projection from explicit
accepted associations on active leaves before invoking the path-competition
auditor.

## Deliberate limits

- The lineage audit is treated as a validated input; this module does not
  independently reconstruct transition history from untrusted raw events.
- `active_leaf` is a snapshot property, not a claim that a hypothesis is
  linguistically correct or globally preferred.
- Candidate arcs can remain in the accepted path lattice even when their
  hypothesis assignment is historical. Such arcs still affect path-space
  counts; they simply do not create current hypothesis-competition edges.
- No winner, preferred path, automatic rejection, evidence inheritance, or
  independent evidence is produced.
- All current tests are project-authored controlled fixtures. Natural-language
  validation remains blocked pending a separately approved and audited P2 corpus.

Claim boundary:
`VERSION_SCOPED_PATH_COMPATIBILITY_ONLY_NOT_LINGUISTIC_VALIDITY`.
