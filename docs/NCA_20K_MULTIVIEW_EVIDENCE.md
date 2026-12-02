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
