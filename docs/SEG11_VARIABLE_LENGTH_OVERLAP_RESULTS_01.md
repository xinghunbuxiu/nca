# SEGMENTATION-11 Variable-Length and Overlap — Development Results 01

**Status:** controlled development experiment completed; not P2 qualification.  
**Evidence class:** project-authored fixture only.  
**Claim boundary:** surface-candidate discovery and exact source projection only; no claim about linguistic wordhood, natural-language segmentation accuracy, semantic understanding, or generalization to natural corpora.

## Frozen fixture and configuration

- Fixture: `data/seg11_variable_length_overlap_fixture_v1.jsonl`
- Training observations: 16
- Held-out target observations: 3
- Train/target source-family overlap: 0
- Candidate lengths: 2–3 Unicode code points
- Minimum occurrences: 4
- Minimum distinct training observations: 4
- Minimum left/right context diversity: 2 each
- Candidate cap: 64
- Null controls: 32 within-observation lexical-run code-point shuffles
- Candidate generation receives only opaque observation IDs and raw training strings. Target strings are used only for projection.

## Observed candidate inventory

| Candidate | Code-point length | Training occurrences | Distinct observations | Left contexts | Right contexts |
|---|---:|---:|---:|---:|---:|
| 青石桥 | 3 | 4 | 4 | 4 | 4 |
| 云舟 | 2 | 4 | 4 | 4 | 4 |
| 舟港 | 2 | 4 | 4 | 4 | 4 |

The context-fixed decoy `雨云` was excluded. The inventory retained two 2-codepoint candidates and one 3-codepoint candidate.

## Held-out projection

- Target candidate occurrences: 6
- Adjacent candidate pairs: 2
- Adjacent pairs not observed in training: 2
- Targets with no proposal: 0

The target `云舟港` retained both overlapping hypotheses:

- `云舟`: [0, 2)
- `舟港`: [1, 3)

These spans overlap at the code point `舟`; neither was removed to force a single non-overlapping segmentation.

Two other targets projected unseen adjacent combinations:

- `云舟` + `青石桥`
- `青石桥` + `舟港`

Every reported span is an exact substring of its target observation. This is a mechanical alignment check, not a linguistic correctness judgment.

## Comparison with 32 shuffled controls

| Measure | Observed | Null min | Null median | Null max |
|---|---:|---:|---:|---:|
| Candidates retained | 3 | 0 | 0 | 1 |
| Multi-codepoint candidates | 3 | 0 | 0 | 1 |
| Target candidate surfaces | 3 | 0 | 0 | 0 |
| Target candidate occurrences | 6 | 0 | 0 | 0 |
| Adjacent target pairs | 2 | 0 | 0 | 0 |
| Unseen adjacent target pairs | 2 | 0 | 0 | 0 |
| Targets with no proposal | 0 | 0 | 3 | 3 |

The null ranges are descriptive for this fixed, authored fixture. They are not a formal significance test, and no p-value or inferential claim is made.

## Interpretation

This run establishes that the existing substring proposer can, under this controlled setup:

1. retain candidates at more than one code-point length;
2. preserve overlapping candidate hypotheses in a held-out target instead of coercing them into one path;
3. project candidate spans with exact source offsets; and
4. project two deliberately unseen adjacent combinations.

It does **not** establish that these candidate strings correspond to real linguistic units. The fixture deliberately repeats the intended motifs with varied one-character contexts. The null control also tests a narrow order-destruction condition, not all plausible alternative explanations.

## Reproducibility

- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
- Code/workflow commit: `8ca71e1b35c4266e27fdc90e17c6f9b4749fe43a`
- Workflow run: [SEGMENTATION-11 Sequence Dependence #13](https://github.com/xinghunbuxiu/nca/actions/runs/50829670903)
- Workflow conclusion: success
- The workflow ran the SEG-11 sequence-dependence unit tests, the prior frozen P1/composition diagnostics, and this variable-length/overlap runner; result artifacts were uploaded.

P2 remains blocked. No external corpus was acquired or evaluated in this experiment.
