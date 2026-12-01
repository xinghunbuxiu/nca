# NCA-2.0a — Unsupervised concept candidates from observations

## Research question

Can the NCA core form recurring concept candidates from raw numeric observations without receiving class labels or a requested number of groups?

This is the first narrow experiment after the NCA-1.5 trust-infrastructure boundary. It deliberately does not attempt language understanding, causal reasoning, or open-ended thought.

## Decision

Use deterministic complete-link agglomerative clustering as a transparent baseline. The learner receives only:
- an observation ID;
- a fixed-length tuple of finite numeric measurements.

It does not receive:
- class labels;
- semantic names;
- a target cluster count;
- hand-authored feature combinations.

Clusters are merged while their maximum cross-member Euclidean distance is at or below a configured threshold. Clusters smaller than minimum support remain unconfirmed. A concept candidate is represented by its member IDs, centroid, radius, support, and per-dimension bounds.

The clustering method is a known baseline, not a novel algorithm. The research question is whether this minimal observation-to-concept interface can become a reliable substrate for later relation discovery and hypothesis testing.

## Implementation

- Module: `nca/concepts.py`
- Tests: `tests/test_concepts.py`
- Evaluator: `experiments/evaluate_concepts.py`
- Concepts are created from unlabeled observations only.
- The number of concepts is not supplied to the learner.
- Canonical input ordering and deterministic tie-breaking make partitions invariant to input permutation.
- Small groups remain in `unassigned_observation_ids`; they are not promoted to concepts.
- Prediction returns `PREDICTED`, `UNKNOWN`, or `AMBIGUOUS`.
- The learner is bounded by `max_observations`; complete-link clustering has cubic worst-case work in observation count, so the current default is 128.

## Controlled synthetic experiment

The evaluator generates three hidden numeric groups, 20 training observations each, with four isolated outliers. It generates 30 additional held-out observations. The latent group labels are kept in the evaluator and are never passed to `ConceptLearner`.

| Property | Setting |
|---|---:|
| Measurement dimensions | 4 |
| Hidden groups (evaluator only) | 3 |
| Training observations | 60 |
| Isolated training outliers | 4 |
| Held-out observations | 30 |
| Gaussian noise standard deviation | 0.4 |
| Complete-link distance threshold | 2.5 |
| Minimum concept support | 3 |
| Requested cluster count | None |

The experiment reports pairwise cluster precision/recall, held-out concept assignment accuracy and coverage, order stability, outlier handling, and a trivial one-cluster baseline. Hidden labels are used only after fitting to score the resulting partition and map concept IDs for held-out evaluation.

## Interpretation

A successful result means that, on this deliberately separated synthetic geometry, the learner groups repeated observations without labels or a predefined cluster count and assigns held-out points to the corresponding learned groups.

It does not mean that:
- the learner discovered semantic concepts;
- the same threshold works for arbitrary measurement scales;
- concepts correspond to real-world categories;
- the model can understand raw Chinese text;
- the model has learned causal relations or general intelligence.

The dimensions are numeric measurement channels, not discovered words or semantic features. The synthetic groups are intentionally well separated. Real-world distributions may overlap, drift, have missing dimensions, or use incompatible units.


## Verified result

- GitHub Actions PR Run #212 and push Run #211 succeeded; all 236 repository unit tests passed.
- The evaluator passed all 11 assertions.
- The 60 labeled-only-for-evaluation training observations formed 3 concepts with support 20 each; pairwise precision=1.0 and recall=1.0 (570 true-positive pairs, zero false-positive merges, zero false-negative pairs).
- All 30 held-out observations were assigned correctly (accuracy 1.0, coverage 1.0).
- Reversed and shuffled input orders produced exactly the same partition.
- Four isolated training observations remained unassigned; a far novel observation returned UNKNOWN.
- The trivial one-cluster baseline had pairwise precision 0.3220 and recall 1.0, versus learned-partition precision 1.0 on this synthetic dataset.
- Result file: `experiments/results/nca_2_0a_unsupervised_concepts.json`; Actions artifact: `nca-2-0a-unsupervised-concepts-results`.

These metrics come from deliberately separated, same-scale synthetic numeric data. They validate only this clustering mechanism, not real-world semantic concept understanding.

## Limitations and next experiments

- Raw values currently use ordinary Euclidean distance without automatic scale normalization. The initial benchmark therefore assumes comparable measurement units.
- Complete-link clustering is batch-based, not a streaming update algorithm.
- Concept IDs are derived from the smallest member observation ID; membership changes can change the ID.
- No concept merge/split lifecycle, temporal drift model, memory consolidation, relation graph, prediction of missing dimensions, or active observation selection is implemented.
- A fixed distance threshold and minimum support are engineering parameters, not learned truths.
- The evaluator is synthetic and small. It is a mechanism baseline, not a representative real-world benchmark.

Next: test overlapping groups, scale changes, irrelevant dimensions, missing measurements, noise sweeps, and distribution shift. Compare with single-link, centroid threshold, and a simple nearest-neighbor baseline. Only after those tests should the project add stable concept identity and relations between concepts.

## Reproduce

```bash
python -m unittest tests.test_concepts -v
python -m experiments.evaluate_concepts
```

## Learning-story seed

A child receives many mystery blocks. A measuring table records four numbers for each block, but nobody tells the child which box the block belongs to. The child groups blocks whose measurements stay close together. A block far away remains “not sure,” and a block equally close to two groups is marked “ambiguous.”

Animation:
1. Show unlabeled blocks and four measurement dials.
2. Pair blocks with similar measurements.
3. Merge groups only while every cross-group pair remains within the distance limit.
4. Leave isolated blocks outside confirmed groups.
5. Test new blocks against the learned groups.
6. Show a new block equally close to two groups and ask the learner to keep uncertainty.

Question: If two blocks have similar measurements, does that prove they have the same meaning? No. This is a teaching analogy for geometric grouping, not a semantic understanding mechanism.
