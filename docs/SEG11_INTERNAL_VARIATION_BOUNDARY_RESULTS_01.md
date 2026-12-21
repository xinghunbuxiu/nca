# SEGMENTATION-11 Internal Variation Boundary — Development Results 01

**Status:** controlled development experiment completed; not P2 qualification.  
**Evidence class:** project-authored fixture only.  
**Claim boundary:** exact-surface transfer under context variation and controlled internal edits; no morphological, semantic, or linguistic generalization.

## Frozen setup

- Fixture: `data/seg11_internal_variation_fixture_v1.jsonl`
- Training observations: 8
- Held-out target observations: 5
- Train/target source-family overlap: 0
- Candidate lengths: 2–3 Unicode code points
- Minimum occurrences and distinct observations: 4 each
- Minimum left/right context diversity: 2 each
- Null controls: 32 within-observation lexical-run code-point shuffles
- The generator receives raw training text and opaque observation IDs only. Target strings are used only for exact substring projection.

## Frozen candidate inventory

The proposer retained exactly two candidate surfaces:

- `云舟` (2 code points)
- `青石桥` (3 code points)

## Results

| Perturbation | Targets | Targets with exact candidate | Exact occurrences |
|---|---:|---:|---:|
| Context changed; internal surface intact | 2 | 2 | 2 |
| Internal insertion | 1 | 0 | 0 |
| Internal substitution | 1 | 0 | 0 |
| Internal deletion | 1 | 0 | 0 |

Held-out targets:

| Target | Text | Exact candidate projection |
|---|---|---|
| Context only | `新云舟旧` | `云舟` |
| Context only | `前缀青石桥后缀` | `青石桥` |
| Internal insertion | `青石新桥` | none |
| Internal substitution | `青石梁` | none |
| Internal deletion | `青桥` | none |

## Interpretation

The current proposer transfers an unchanged candidate surface into new left/right contexts. It does not transfer the candidate when its internal code-point sequence is changed by insertion, substitution, or deletion.

This is an expected and important boundary of the current exact-substring mechanism. It prevents us from overstating the previous context-transfer result as general structural understanding. It also does not imply that the edited strings lack reusable structure; this experiment's generator has no edit alignment, morphological model, or semantic inference mechanism.

No fuzzy matching was added. A future edit-tolerant structural hypothesis must be specified separately, preserve multiple competing alignments, and be evaluated against adversarial controls before integration.

## Reproducibility

- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
- Experiment/workflow commit: `493c439c7c8bb7cb58142b19feb3a250f20338d7`
- Workflow: [SEGMENTATION-11 Sequence Dependence #16](https://github.com/xinghunbuxiu/nca/actions/runs/50830644730)
- Workflow conclusion: success
- Unit tests for the boundary fixture passed; JSON and Markdown artifacts uploaded.

This is an authored fixture, not natural-language evidence. P2 remains blocked.
