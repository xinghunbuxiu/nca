# NCA-2.0k — Independent-view evidence and abstention

## Research question

Can a second, separately generated observation view falsify a concept-merge candidate without being mistaken for proof that two fragments share one identity?

NCA-2.0j showed that geometric and auxiliary signals can agree and still merge overlapping distinct groups. NCA-2.0k therefore separates **contradictory evidence**, **observable overlap**, and **absence of contradiction**. It deliberately does not treat agreement as a positive identity certificate.

## Protocol

- Four synthetic scenarios × eight deterministic seeds (31–38).
- Each observation has two aligned views with the same observation ID.
- The primary view alone creates the initial ConceptLearner partition using complete-link distance threshold 1.0 (0.015 in the deliberately tight primary-overlap contradiction control), then mutual-nearest merge candidates at normalized gap threshold 5.0 (permissive candidate-recall setting). The lower learner threshold deliberately exposes fragmented candidate groups; it is fixed across scenarios and does not use hidden labels.
- The secondary view is not used to create candidates. It reports normalized cross-group gap and cross-neighbor bridge ratio (k=3; bridge threshold 0.08).
- Evidence statuses:
  - `CONTRADICTED_BY_SECOND_VIEW`: secondary gap ratio exceeds 1.5.
  - `NON_IDENTIFIABLE_OVERLAP`: secondary gap ratio is at most 1.5 and cross-neighbor bridge ratio is at least 0.08.
  - `NO_CONTRADICTION_BUT_NOT_PROOF`: secondary gap ratio is at most 1.5 but bridge support is lower.
  - `UNRESOLVED_MISSING_VIEW`: the aligned evidence cannot be computed.
- Hidden synthetic labels are used only after candidate generation and evidence statuses are fixed, for pairwise scoring.
- Policies are counterfactual comparisons; no merge policy is integrated into production.

## Scenarios

1. One elongated latent concept, independently observed in both views.
2. Two tightly overlapping primary-view groups (centers ±0.01, noise σ=0.004) that remain separate under a stricter complete-link threshold 0.10, but are widely separated in the secondary view.
3. Two distinct concepts overlapping in both views.
4. Two different hidden labels with identical observable distributions in both views, an explicit non-identifiability control.

## Interpretation boundary

A second view can contradict a candidate if it independently separates the groups. A second view that does not separate them cannot prove sameness: overlapping distinct concepts and truly identical observable distributions remain ambiguous. The experiment measures whether this distinction is useful; it does not assume that a view is statistically independent merely because it is stored separately.

No production change to `nca/concepts.py`. No semantic, causal, or general-intelligence claim.

## Child-facing analogy

Imagine checking two puzzle pieces using two different maps. If the second map clearly puts them in different countries, it tells us not to join them. If the second map is blurry and shows them in the same area, that does not prove they belong to the same country. Sometimes the maps simply do not contain enough information, so the honest answer is “not sure.” This is an analogy, not the NCA mechanism.

## Questions for the next experiment

- Does a second view reliably catch false merges across different noise levels and missing-view rates?
- How correlated can the two views become before contradiction checks lose value?
- Can a genuinely new relational observation distinguish overlap from identity, or is the data fundamentally non-identifiable?


## Candidate-generation failure and method correction (2026-12-02)

The original contradiction assertion required the ConceptLearner-generated primary-view candidate set to contain a pair in the separated-view control. Repeated exact-HEAD CI runs showed zero such candidates, so the secondary-view contradiction branch was never reached. Changing synthetic geometry and learner thresholds did not reliably repair candidate generation. Those attempts are retained in commit history and are not counted as successful evidence.

The test has therefore been split into two claims:

1. **Candidate discovery:** the evaluator reports the learner's actual candidate count, including zero. It does not fabricate candidate pairs to make a scenario pass. This phase currently has no demonstrated candidate-recall result for the contradiction control.
2. **Evidence classification:** a dedicated controlled unit test supplies an explicit candidate pair to the classifier and verifies that a sufficiently large secondary-view gap yields CONTRADICTED_BY_SECOND_VIEW. This tests the classifier in isolation; it does not show that the learner naturally discovers that pair.

The evaluator no longer asserts that learner-generated candidates exercise contradiction or non-identifiability in every control. Scenario inclusion is not the same as successful exercise. NCA-2.0k remains a research prototype, not a validated end-to-end merge pipeline. The next research step must investigate candidate generation independently before claiming multi-view end-to-end value.


## Exact-HEAD results (2026-12-02)

Both Push run 46820837567 and PR run 46820844029 passed on commit a6821b10064f2a597a6d9ad9cab24e4ce9d39b62. The uploaded artifact nca-2-0k-multiview-evidence-results (artifact 15575268099; 8,557 bytes) was downloaded and parsed. All eight evaluator assertions passed; the experiment covered four scenarios × eight seeds.

| Scenario | Primary geometry F1 | Secondary non-contradiction filter F1 | Naive overlap merge F1 | Naive merge false-positive pairs |
|---|---:|---:|---:|---:|
| Elongated single concept | 0.278 | 0.172 | 0.257 | 0 |
| Primary overlap / secondary separated | 0.903 | 0.714 | 0.903 | 123 |
| Overlap in both views | 0.722 | 0.493 | 0.722 | 131 |
| Identical observables / distinct hidden truth | 0.429 | 0.310 | 0.426 | 1,806 |

Important caveats:

- The separated-view control produced zero CONTRADICTED_BY_SECOND_VIEW candidate diagnostics. Thus the natural candidate-generation pipeline did not exercise the intended contradiction path. The isolated classifier test verifies only the classifier when a candidate pair is supplied.
- The identical-observables control produced nine NON_IDENTIFIABLE_OVERLAP diagnostics and one NO_CONTRADICTION_BUT_NOT_PROOF diagnostic, but a naive policy that merges on overlap incurred 1,806 false-positive pairs. Observational agreement cannot identify hidden truth when both views have identical observable distributions.
- The secondary non-contradiction filter reduced false-positive pairs in the two overlap controls (123→46; 131→58) but also reduced mean F1/recall substantially. In the non-identifiable control it reduced false positives (1,851→1,077), but did not solve identifiability.
- In the elongated single-concept control, candidate merge proposals were not false positives, but the conservative secondary filter proposed no merges on average and reduced recall.

Conclusion: the experiment validates conservative reporting and the danger of treating cross-view overlap as identity evidence. It does not validate end-to-end second-view contradiction detection or a production merge policy. Keep the learner unchanged and do not integrate automatic merging.
