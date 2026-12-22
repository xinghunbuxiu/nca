# SEG-11 Context Boundary Profiles — Run 01

Evidence: project-authored controlled fixture only.

## Measured result

| Measure | Result |
|---|---:|
| Candidate count | 1 |
| Candidate | 山海风 |
| Pooled occurrences | 4 |
| Active contexts | 2 |
| Exact boundary-pair union | 3 |
| Pair shared across all active contexts | 1 |

The candidate has two occurrences in chat and two in document. The exact immediate pair `(甲, 乙)` appears once in each context, so it is shared across both active contexts. The pairs `(丙, 丁)` and `(戊, 己)` occur only in chat and document respectively.

The occurrence positions and context IDs are preserved. This is a surface-level boundary recurrence observation only. It does not prove that 山海风 is a word, that the shared pair expresses semantic identity, or that the candidate generalizes to natural language.

## Validation

The SEG-11 Sequence Dependence workflow passed on commit `8140beceb793bdb0e11e061c9283355d9d060eed`. Its artifact contains the measured JSON and Markdown output. A subsequent spelling-only correction changed the interpretation label to `RECURRENCE`; its workflow validation is tracked separately.

Overlapping hypotheses remain unresolved. No winner or segmentation path is produced. Synthetic fixture only; P2 remains blocked.
