# NCA-2.0r — Lineage-aware attribute evidence

## Question

Can declared evidence lineage prevent copied publishers from being counted as multiple origins when structured attributes support a candidate, while preserving UNKNOWN for missing/unknown ancestry and refusing to equate declared origin diversity with proven independence?

## Protocol

- Eight synthetic scenarios × eight seeds (121–128) = 64 cases.
- Reuse the existing nca.lineage.EvidenceRecord and analyze_claim implementation; no production lineage or concept learner changes.
- Four structured fields: function, shape, material, usage.
- OBSERVATION declares a source root; COPY inherits its parent's declared roots; UNKNOWN ancestry is incomplete and is not counted as a new origin.
- A field with one declared root is SINGLE_ROOT_CANDIDATE; two or more declared roots are MULTI_DECLARED_ROOT_CANDIDATE; conflicting supported values are CONFLICT; missing and incomplete lineage remain UNKNOWN.
- Pair comparison requires at least three resolved fields. Conflict/provenance uncertainty/insufficient evidence causes explicit abstention.
- Hidden semantic labels and evaluator-only actual actor IDs are read only after decisions.

## Scenarios

1. Two declared observation roots agree.
2. Multiple publishers repost one observation through COPY edges.
3. Distinct declared roots provide conflicting values.
4. Evidence ancestry is UNKNOWN.
5. Only one observation root exists.
6. Two source IDs declare roots but evaluator-only metadata says they share one actual actor.
7. Two fields are missing.
8. Two entities have distinct supported profiles.

## Status semantics

MULTI_DECLARED_ROOT_CANDIDATE means only that the supplied lineage graph contains multiple declared OBSERVATION roots. It does not prove source identity, physical observation, or independence. A publisher can fabricate multiple source IDs or false OBSERVATION declarations; signatures authenticate declarations, not their truth. The spoofed-identity control intentionally demonstrates that the system cannot distinguish two real actors from one actor using two source IDs.

## Limits

All records and source/actor relationships are synthetic. This evaluator tests declared-lineage accounting and conservative abstention, not real-world source verification, semantic extraction, or truth. No candidate becomes a confirmed identity, and no automatic merge or production integration is authorized.

## Run

python -m unittest tests.test_lineage_aware_attribute_evidence -v

python -m experiments.evaluate_lineage_aware_attribute_evidence


## Exact-head results

- Exact implementation HEAD: 1c5de99d7611d6a82554d88615fb004b5c3d6693.
- Push CI Run #46850325583 and PR CI Run #46850339485 both passed on that exact SHA. Full suite: 328 tests; focused NCA-2.0r suite: 8 tests; evaluator assertions: 8/8 passed.
- Push artifact #15588703059 and PR artifact #15587748759 were downloaded and parsed; both reported 64 cases and identical summary counts.
- Decision statuses across 64 cases: SAME_CANDIDATE 32, DIFFERENT_CANDIDATE 8, UNKNOWN_CONFLICT 8, UNKNOWN_INSUFFICIENT 8, UNKNOWN_PROVENANCE 8.
- COPY repost control: three publishers per field but only one declared origin per field. Publisher count is not origin count.
- UNKNOWN lineage contributes zero declared origins and always returns UNKNOWN_PROVENANCE. Conflicting supported values always return UNKNOWN_CONFLICT. Missing fields return UNKNOWN_INSUFFICIENT.
- Spoofed source-ID control: two declared roots per field and SAME_CANDIDATE, while evaluator-only metadata maps the two IDs to one actual actor. This is observationally indistinguishable from the two-real-actor control to the decision procedure; independence_proven remains false.
- Production nca/lineage.py and nca/concepts.py were not modified.
