# SEG-11 Cross-Context Overlap Profiles — Run 01

Evidence: project-authored controlled fixture only.

## Measured result

| Measure | Result |
|---|---:|
| Input occurrences | 8 |
| Overlap edges | 4 |
| Exact geometry profiles | 1 |
| Contexts represented | 3 |
| Occurrence pairs supporting the shared geometry | 4 |

The fixed fixture contains two overlapping candidate hypotheses, `云舟` and `舟港`. Their spans overlap by one codepoint, with relative start offset 1. This exact geometry is observed in two chat observations, one document observation, and one meeting observation.

The result establishes recurrence of this exact occurrence-level overlap geometry across the three authored context groups. It does not establish that either surface is a word, that the pair has a semantic relation, or that the overlap is a correct segmentation.

## Validation and limitations

The SEG-11 Sequence Dependence workflow passed on commit `0a99e042c7af868b884f4ba30ffa79a62afaa18d`; its artifact contains the machine-readable JSON and Markdown output. The JSON artifact exposed a trailing literal newline escape in the runner output; the runner is being corrected so the generated JSON is directly parseable.

All occurrence rows and endpoint provenance remain preserved. No winner, canonical alignment, or segmentation path is produced. Synthetic fixture only; P2 remains blocked.
