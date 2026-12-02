# NCA — Current State and Session Handoff

**Last updated:** 2026-12-02  
**Repository:** https://github.com/xinghunbuxiu/nca  
**Active branch:** `research/nca-2-0u-correlated-evidence-stress`  
**Validated predecessor:** NCA-2.0t exhaustive fusion state-machine validation.  
**Current experiment:** NCA-2.0u correlated upstream evidence stress — exact-head validation passed.  
**PR:** #34 open/unmerged; exact-head Push and PR CI passed; artifacts matched.  
**PR policy:** keep research PRs open and unmerged unless explicitly asked to merge.

## Previous milestone: NCA-2.0p

Implementation HEAD `524157f00e29a85eb71ae76141bdbacdd11b011c` passed Push Run #46845447891 and PR Run #46845471424. Documentation/handoff HEAD `f814fd3ef804770d54872437ec5e83af8212c35f` passed Push Run #46846207063 and PR Run #46846215333. Artifact `15587570782` was parsed; all six assertions passed. On 64 held-out cases, the fixed density-gap rule still falsely split 14/32 pure cases (43.8%) and detected only 8/32 mixed cases (25.0%). A pure two-lobed bridge distribution was split in 7/8 cases. Conclusion: geometry alone cannot establish semantic identity. Production learner unchanged.

## NCA-2.0q question

Can independently observed structured attributes help compare candidate identity when geometry disagrees, while preserving UNKNOWN for missing, conflicting, or non-identifiable evidence?

## Implementation

- Pairwise geometry and structured-attribute channels are evaluated independently.
- Four fields: function, shape, material, usage; require at least three shared fields.
- Attribute status is SAME_CANDIDATE, DIFFERENT_CANDIDATE, UNKNOWN_INSUFFICIENT, or UNKNOWN_CONFLICT.
- Seven scenarios × eight seeds (101–108) = 56 datasets; 48 observations and 1,128 pairs per dataset.
- Includes one semantic group with two distant geometry modes, distinct groups with overlapping geometry, attribute collision, missing fields, conflicting profiles, and noisy attributes.
- Hidden labels post-hoc only; production `nca/concepts.py` unchanged.
- Added evaluator, seven tests, bilingual docs, CI step and artifact.

## Validation status

Implementation, protocol, and metric-aggregation regression test committed. Exact docs/test HEAD `58f0b19a97bb1df8bf254042a01552011e45fede` passed Push Run #46848545873 and PR Run #46848555218. Full suite: 320 tests; NCA-2.0q focused suite: 8 tests. Artifacts 15587034420 and 15588075867 were downloaded and parsed; all 6 evaluator assertions passed. See the bilingual protocol for per-scenario results and retained failure history.

## Measured result

Across 56 datasets / 63,168 pairs, attributes corrected the two designed geometry-disagreement controls (1.0 accuracy and coverage) but failed completely on attribute collision (0.489 accuracy despite 1.0 coverage). Missing fields correctly produced 0 coverage and undefined accuracy. Noisy attributes produced 0.915 decided accuracy at 0.834 coverage. All results remain synthetic; production learner unchanged.

## Next step

Do not fuse channels by majority vote. The next research stage should test conflict-aware evidence fusion with explicit provenance, missingness, collision/non-identifiability, and UNKNOWN outcomes; any fusion result remains a candidate proposal, never a final identity assertion.



## NCA-2.0r — lineage-aware attribute evidence

### Question

Can declared evidence lineage prevent copied publishers from being counted as multiple origins, while preserving UNKNOWN for missing/incomplete ancestry and refusing to equate declared origin diversity with proven independence?

### Implementation

- Reuses nca.lineage.EvidenceRecord and analyze_claim; no production lineage or ConceptLearner modification.
- Eight synthetic scenarios × eight seeds (121–128) = 64 cases.
- Tests independent declared roots, COPY reposts, conflicting origins, UNKNOWN lineage, single origin, spoofed source IDs, missing fields, and distinct profiles.
- Hidden semantic labels and evaluator-only actual actor IDs are post-hoc only.

### Validation

Implementation and bilingual protocol committed. Exact-head Push/PR CI and JSON artifact inspection pending. No results may be claimed until both CI runs complete and the artifact is parsed.

### PR

PR #31 (open/unmerged): https://github.com/xinghunbuxiu/nca/pull/31



## NCA-2.0r validation result

Exact HEAD 1c5de99d7611d6a82554d88615fb004b5c3d6693 passed Push Run #46850325583 and PR Run #46850339485. Full suite: 328 tests; NCA-2.0r focused suite: 8 tests; 8/8 evaluator assertions. Push artifact #15588703059 and PR artifact #15587748759 were downloaded and parsed. 64 cases yielded 32 SAME_CANDIDATE, 8 DIFFERENT_CANDIDATE, and 24 explicit UNKNOWN outcomes (8 each conflict, insufficient, provenance). COPY reposts produced 3 publishers but 1 declared origin per field. Spoofed source IDs showed 2 declared roots while evaluator-only metadata mapped them to one actual actor; independence remains unproven. Production lineage and concept learner unchanged. PR #31 remains open/unmerged.

## Next step

NCA-2.0s should test conflict-aware evidence fusion across geometry, structured attributes, and declared lineage. A channel disagreement, copied-source ambiguity, incomplete lineage, or attribute collision must not be resolved by majority vote. Preserve provenance and explicit UNKNOWN; no final identity or production merge.



## NCA-2.0s — conflict-aware evidence fusion

### Question

Can geometry, structured attributes, and declared lineage be combined conservatively without majority voting, while making channel disagreement, missingness, provenance uncertainty, and non-identifiability explicit?

### Implementation

- Reuses NCA-2.0q geometry/attribute comparators and NCA-2.0r lineage analysis.
- 11 synthetic scenarios × 8 seeds (141–148) = 88 cases.
- Candidate output requires complete declared lineage and geometry/attribute agreement. Disagreement -> EVIDENCE_CONFLICT; incomplete evidence -> UNKNOWN.
- Includes paired independent-root and spoofed-source-ID controls with identical observable declarations but different evaluator-only actual actors/hidden labels.
- Production modules unchanged; no automatic merge.

### Validation

Implementation and bilingual protocol committed. Exact-head Push/PR CI and artifact inspection pending.

### PR

PR #32 (open/unmerged): https://github.com/xinghunbuxiu/nca/pull/32



## NCA-2.0s exact-head result

Exact implementation HEAD 62c4a9ed41a810422e27b62c2098b5527a1dcdb2 passed Push Run #46851794864 and PR Run #46851817204. Full suite 337 tests; focused suite 9 tests; 9/9 evaluator assertions. Push artifact #15589237169 and PR artifact #15589151834 were downloaded and parsed. Across 88 cases, fusion issued 48 candidates (54.5% coverage) with 32/48 correct (66.7% accuracy), 16 false SAME and zero false DIFFERENT. The system abstained on channel disagreement, unknown lineage, conflicts, missing fields, and undecided geometry. Attribute collision and spoofed source IDs each caused 8/8 false SAME candidates. Identical observable declarations with different hidden realities produced identical decisions. Production modules unchanged; PR #32 open/unmerged.



## NCA-2.0t — exhaustive fusion state-machine validation

### Question

Does the NCA-2.0s fusion function implement the written decision policy for all geometry/attribute/lineage status combinations?

### Implementation

- Exhaust 3 geometry × 4 attribute × 4 lineage states = 48 combinations.
- Compare against an independent decision-table specification.
- Run 1,000 seeded fuzz combinations for candidate invariants.
- Add focused tests, bilingual protocol docs, README, CI evaluator/artifact.
- No production fusion or learning code changes.

### Validation

Exact-head Push/PR CI and artifact inspection pending.

### PR

PR #33 (open/unmerged): https://github.com/xinghunbuxiu/nca/pull/33



## NCA-2.0t exact-head result

Exact HEAD 53be721b66da16de159b7ee3e4c4ce7f42581a63 passed Push #46853052947 and PR #46853084990 (73/73 steps each), full suite 345 tests, focused suite 8 tests. Exhaustive matrix 48/48 matches; 1,000 seeded fuzz cases pass; all 8 assertions pass. Push artifact #15589847386 and PR artifact #15590248463 were downloaded and matched. Production fusion/learning modules unchanged. This validates the finite decision policy, not truth or independence of upstream evidence. PR #33 remains open/unmerged.



## NCA-2.0u — correlated upstream evidence stress

### Question

Can agreement-based fusion remain reliable when geometry and attribute errors become correlated while their marginal error rates stay fixed?

### Protocol

- 10 seeds × 5 correlation parameters × 2,000 pairs = 100,000 synthetic pair cases.
- Fixed 12% marginal error rate per channel, 5% missingness per channel.
- Shared-error mixture varies joint error frequency while preserving channel marginals.
- Complete declared lineage is supplied; actual source dependency is hidden and not falsely asserted as known.
- Hidden pair truth is used only after decisions for evaluation.

### Implementation

Evaluator, 8 focused tests, bilingual docs, README, CI artifact, state/log/memory updates. Production fusion and learning modules unchanged.

### Validation

Exact-head Push/PR CI #46856008292 and #46856014830 passed on implementation HEAD; artifacts #15591626113 and #15591876160 were parsed and matched.

### PR

PR #34 is open/unmerged: https://github.com/xinghunbuxiu/nca/pull/34


## NCA-2.0u exact-head validation result

- Branch: `research/nca-2-0u-correlated-evidence-stress`
- Exact tested HEAD: `a4d4ccd6d05029fad940a8feb280ec8968029748`
- Push CI #46856008292 and PR CI #46856014830 both succeeded. Each passed 353 full tests, the 8-test NCA-2.0u focused suite, and all 8 evaluator assertions.
- Push artifact #15591626113 and PR artifact #15591876160 were downloaded, parsed, and byte-matched (SHA-256 `16b98929912a9a66bd12f353ca576e7c0d7316de155ceb6e9c647329678b1cde`).
- False consensus rate by rho: 0.00=1.250%, 0.25=3.805%, 0.50=6.025%, 0.75=8.405%, 1.00=10.910%. The increase is 8.73× from independent to fully shared errors.
- Marginal geometry/attribute errors remain near 12%; candidate coverage rises 71.09% to 90.37%, while candidate accuracy falls 98.24% to 87.93%.
- This is synthetic sensitivity evidence only, not a real-world dependence estimate. Production fusion and learning modules remain unchanged. PR #34 remains open/unmerged.

## Next research boundary

Investigate whether observable provenance or collection metadata can detect shared upstream causes without reading hidden evaluator truth. Include indistinguishable-observable controls where actual dependence differs; if outputs cannot differ, preserve UNKNOWN and independence-unproven rather than inventing a dependency signal.


## NCA-2.0v — observable provenance and independence identifiability

- Branch: research/nca-2-0v-observable-provenance-identifiability
- PR #35 (open/unmerged): https://github.com/xinghunbuxiu/nca/pull/35
- Exact validated HEAD: d3d1da6077a93b8eb79e5ea1cf59a2ef5c7132de
- Push CI #46873917231 and PR CI #46873926887 both passed, 77/77 workflow steps each.
- Both workflows passed 363 full tests and 10 focused NCA-2.0v tests; all 13 evaluator assertions passed.
- Push artifact #15599656694 and PR artifact #15599312797 were downloaded, parsed, and byte-matched (JSON SHA-256 aa60a024f57f00aeb80c0d2d80ce6055a37f428e48d8605c4b868d1a04afc9fe).
- One 3,740-byte observable packet (SHA-256 e0d0e87b6ccec28171862913a26594839faeafcbc4c2eca4d83ae299641fdc7e) was reused in three hidden worlds. Actor counts were 2/1/2 and upstream counts 2/1/1, but every world returned UNKNOWN_INDEPENDENCE.
- Both signed declarations and both dual-signed collection events verified. The system still did not prove observations, claim truth, or independence.
- Declared copy chain: 3 publishers -> 1 declared origin. UNKNOWN ancestry stayed incomplete. Missing witness, replay, tampered signature, and unknown key controls were rejected.
- Production modules unchanged. This is a deterministic identifiability result, not a real-world independence detector.
- PR #35 remains open and unmerged.
