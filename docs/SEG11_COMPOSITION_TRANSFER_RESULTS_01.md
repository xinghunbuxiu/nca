# SEGMENTATION-11 Composition Transfer — Results 01

Status: **SUCCESSFUL CONTROLLED DEVELOPMENT TEST — NOT NATURAL-LANGUAGE EVIDENCE**

## Reproducibility

- Repository: `xinghunbuxiu/nca`
- Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
- Code/data commit used by run: `fb85746f32cb9a3c24dba3d859d02094484ae797`
- GitHub Actions run: `50825993015` — SEGMENTATION-11 Sequence Dependence, completed success
- Artifact ID: `17448428064`
- Artifact SHA-256: `ace887698735b94fc536d81b6738f03c8c325ae8459ccfad8fa5a016cdd010c6`
- Fixture SHA-256: `c5a649a273eb3c923042f2844d06a8e885383e6ce461546f89cfe2066578eebe`
- Input manifest SHA-256: `844721dc5ee5fbcab8306d93452372b05e597316b8b0f60d1976782cbe92ffb7`

## Frozen setup

- Training observations/source families: 12 / 12
- Held-out target observations/source families: 4 / 4
- Train/target source-family overlap: 0
- Generator inputs: opaque observation IDs and raw sentence strings only.
- Source-family IDs, target labels, and boundary annotations were not passed to the proposer.
- Candidate length: exactly 2 Unicode code points.
- Minimum total occurrences: 3.
- Minimum distinct training observations: 3.
- Minimum left/right context diversity: 2.
- Candidate cap: 64.
- Null controls: 32 deterministic within-observation lexical-run shuffles.

## Observed results

| Measure | Observed | Null min | Null median | Null max |
|---|---:|---:|---:|---:|
| Candidates retained | 4 | 0 | 0 | 2 |
| Multi-codepoint candidates | 4 | 0 | 0 | 2 |
| Target candidate surfaces | 4 | 0 | 0 | 2 |
| Target candidate occurrences | 8 | 0 | 0 | 4 |
| Adjacent target candidate pairs | 4 | 0 | 0 | 2 |
| Unseen adjacent target pairs | 4 | 0 | 0 | 2 |
| Targets with no proposal | 0 | 2 | 4 | 4 |

All four discovered candidates occurred six times each in six distinct training observations, with four distinct left contexts and four distinct right contexts:

| Candidate | Training occurrences | Distinct observations | Left contexts | Right contexts |
|---|---:|---:|---:|---:|
| 云港 | 6 | 6 | 4 | 4 |
| 星桥 | 6 | 6 | 4 | 4 |
| 白石 | 6 | 6 | 4 | 4 |
| 青禾 | 6 | 6 | 4 | 4 |

The frozen candidate inventory projected to all four target observations. Each target contained one adjacent candidate pair not seen adjacent in any training observation:

- `青禾 + 星桥`
- `白石 + 云港`
- `星桥 + 青禾`
- `云港 + 白石`

All source offsets were verified against exact target substrings. No forced non-overlapping segmentation was applied.

## Interpretation

The controlled test succeeded at its narrow engineering objective: the proposer recovered four recurring two-codepoint surface hypotheses from training-only text and projected them into four held-out target combinations whose ordered adjacency pairs were absent from training. The observed transfer counts exceeded the maximum of the 32 frequency-preserving null replicates.

This is a pipeline and method sanity check on an intentionally authored fixture. The fixture was designed to contain repeated units and unseen pairings, so the result is not independent evidence of natural-language discovery. It does not establish wordhood, morphemes, semantic composition, human agreement, or generalization to naturally occurring Chinese text.

## Next step

Do not tune this fixture further. Preserve it as a regression test. The next research stage needs an independently authored, broader structural fixture with:
- variable segment lengths and nested/overlapping candidates;
- several context regimes, including misleading repeated substrings;
- multiple held-out composition patterns and explicit negative/abstention cases;
- separate authoring and evaluation manifests;
- unchanged proposer parameters and null protocol.

P2 remains blocked pending natural-source provenance, rights, derivative/reviewer permissions, split identity, and independent reviewer access.
