# Implementation 09 — Evidence review integrated into the learning cycle

Status: IMPLEMENTED; deterministic callback fixtures are CI-tested. No production search executor, evaluator, adjudicator, or reviewer qualification system is connected.

## Contract change

The action executor now returns only:
- observed action status, artifact types, evidence IDs, usefulness review, and actual cost;
- raw evidence candidate dictionaries tagged with the criterion they relate to.

It cannot return `CriterionAssessment` or `EvidenceLineage`. The controller validates candidate IDs and criterion scope before invoking the independent evidence-review callback.

## Claim boundary

Claim proposals are supplied separately through `CriterionClaimProposal`. They are not generated from the action's retrieved material. This prevents the executor from changing the proposition it is supposed to investigate.

## Review integration

The controller groups raw candidates by criterion, combines each group with its predeclared claim proposal, and invokes the injected reviewer. It validates:
- exactly one review per evidence-bearing criterion;
- assessment criterion is covered by the selected action;
- assessment evidence references are contained in that criterion's candidate set;
- returned lineage exactly matches the candidate set;
- evidence IDs are not reused across the learning cycle.

Only these reviewed outputs enter gap diagnosis. The iteration retains raw execution candidates and complete review outputs, while events record the verdict and policy identity/version.

## Trust and limitations

Injection is a separation-of-responsibility boundary, not proof of reviewer trustworthiness. Evaluator and adjudicator identity/version are retained by the existing review bridge; their calibration and independence remain unverified. Deterministic fixtures demonstrate wiring, not real semantic evaluation.

Review execution cost is not yet separately measured; the current budget accounts for action execution cost only. Knowledge acceptance remains disabled. A supported criterion still requires independent learner testing and transfer testing before claiming durable understanding.

## Validation

The updated controller tests cover the raw-evidence-only executor contract, independent reviewer invocation, criterion scoping, lineage completeness, no-evidence hold, permission enforcement, budget overrun, and no-op behavior when no gaps remain. No live search, LLM, NOAA article, or real-world evidence reviewer is used.
