# SEGMENTATION-11 Adversarial Composition Transfer — Development Run 01

**Status:** completed controlled development diagnostic.
**Evidence class:** project-authored fixture only; not natural-language evidence or P2 qualification.

## Fixture design

The training split contains 16 observations from 16 distinct source families:
- Three recurring two-codepoint motifs: `岚川`, `星港`, and `木桥`.
- Each motif occurs four times with varied one-codepoint left and right contexts.
- A context-fixed decoy `雨云` occurs four times but always has the same immediate left context. It should fail the minimum left-context diversity criterion.

The held-out split contains four observations, each composing two motifs in an adjacency not present in training. Train and target source-family IDs are disjoint. The candidate generator receives only opaque observation IDs and raw training text; it does not receive source-family metadata, target text, or gold boundaries.

## Frozen configuration

- Candidate length: exactly 2 code points.
- Minimum occurrences: 4.
- Minimum distinct training observations: 4.
- Minimum left and right context diversity: 2 each.
- Candidate cap: 64.
- Null control: 32 deterministic within-observation lexical-run shuffles.

## Observed result

| Measure | Observed |
|---|---:|
| Candidate count | 3 |
| Multi-codepoint candidates | 3 |
| Target candidate occurrences | 8 |
| Target adjacent candidate pairs | 4 |
| Target pairs unseen as adjacent in training | 4 |
| Targets with no proposal | 0 |

Candidate inventory:
- `岚川`: 4 training occurrences, 4 distinct observations, left/right context diversity 4/4.
- `星港`: 4 training occurrences, 4 distinct observations, left/right context diversity 4/4.
- `木桥`: 4 training occurrences, 4 distinct observations, left/right context diversity 4/4.

The context-fixed decoy `雨云` was not retained.

## Frequency-preserving null comparison

| Measure | Observed | Null min | Null median | Null max |
|---|---:|---:|---:|---:|
| Candidate count | 3 | 0 | 0 | 3 |
| Multi-codepoint candidates | 3 | 0 | 0 | 3 |
| Target candidate surfaces | 3 | 0 | 0 | 2 |
| Target candidate occurrences | 8 | 0 | 0 | 5 |
| Adjacent target candidate pairs | 4 | 0 | 0 | 1 |
| Unseen adjacent target pairs | 4 | 0 | 0 | 1 |
| Targets with no proposal | 0 | 0 | 4 | 4 |

Across 32 controls, the null median was zero for every positive transfer measure, while the observed run retained all three deliberately recurring motifs and projected all four held-out unseen adjacent pairs. The null maximum did occasionally recover partial structure; this is not a formal significance test and no p-value is claimed.

## Interpretation and limits

This result is stronger than the previous minimal recombination fixture in one narrow way: the proposer rejects a repeated but context-fixed decoy while retaining recurring motifs with diverse contexts, and the retained inventory transfers to held-out adjacency combinations.

However, the fixture deliberately encodes the motifs and their distribution. It tests whether the implemented statistical proposer obeys its recurrence/context criteria and projects the resulting surface hypotheses. It does **not** show autonomous discovery of linguistic units, semantic understanding, a general segmentation ability, or natural-language accuracy.

The next useful development test should vary motif lengths, include overlapping candidate hypotheses and nonuniform frequencies, and include cases where the context-diversity heuristic is misleading. Natural-source evaluation remains blocked pending provenance, rights, raw-text and independent-reviewer clearance.

## Reproducibility

- Fixture: `data/seg11_adversarial_composition_fixture_v1.jsonl`
- Runner: `experiments/run_segmentation11_composition_transfer.py`
- Test: `tests/test_segmentation11_composition_transfer.py`
- Workflow: `.github/workflows/segmentation11-sequence-dependence.yml`
- Artifact: [SEGMENTATION-11 Sequence Dependence run](https://github.com/xinghunbuxiu/nca/actions/runs/50828802167)
