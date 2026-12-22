# SEG-11 Context Pooling Sensitivity — Run 01

Evidence: project-authored controlled fixture only.

## Measured result

| Measure | Result |
|---|---:|
| Pooled candidate count | 1 |
| Chat-local candidate count | 0 |
| Document-local candidate count | 0 |
| Union of local candidates | 0 |
| Pooled-only candidate count | 1 |
| Local candidates missing from pooled inventory | 0 |

The candidate **山海风** has four occurrences across four observations: two in chat and two in document. Each local context alone fails the configured minimum occurrence threshold of three. The pooled inventory meets the threshold, while preserving two distinct observations and left/right context diversity of two in each context.

This is a concrete threshold-pooling effect, not evidence of cross-context linguistic transfer. It does not establish that 山海风 is a word, that the two contexts share a semantic unit, or that the proposer has generalized.

## Invariants verified by the run

- Every locally qualified candidate remains in the pooled inventory under the uncapped monotone configuration.
- The pooled-only candidate retains all four occurrence positions and their context provenance.
- Overlapping hypotheses are not adjudicated into a single segmentation.
- No winner or segmentation path is produced.

The SEG-11 workflow completed successfully on commit `afd2cc14b227db1b11ac8819344f9d151783debc`. Machine-readable result and Markdown report are in the workflow artifact.

Synthetic fixture only; no linguistic or semantic validity claim. No external corpus downloaded; P2 remains blocked.
