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

The fixed fixture contains two overlapping candidate hypotheses, `云舟` and `舟港`. Their spans overlap by one codepoint, with relative start offset 1. This exact geometry occurs twice in chat, once in document, and once in meeting. Thus the same occurrence-level relation geometry recurs across all three authored context groups.

The machine-readable JSON was parsed successfully from the corrected CI artifact. The profile reports:
- chat: 2 occurrence pairs across 2 observations;
- document: 1 occurrence pair across 1 observation;
- meeting: 1 occurrence pair across 1 observation.

This establishes recurrence of this exact occurrence-level overlap geometry in the controlled fixture. It does not establish that either surface is a word, that the pair has a semantic relation, or that the overlap is a correct segmentation.

## Validation and limitations

The SEG-11 Sequence Dependence workflow passed on commit `8dbc086a4327541df1f84e7646f8cbe4d04900a8`; its artifact contains directly parseable machine-readable JSON and the Markdown report.

All occurrence rows and endpoint provenance remain preserved. Multiple geometries remain separate; no winner, canonical alignment, or segmentation path is produced. Synthetic fixture only; P2 remains blocked.
