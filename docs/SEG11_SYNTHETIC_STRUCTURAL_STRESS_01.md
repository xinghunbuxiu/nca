# SEGMENTATION-11 Synthetic Structural Stress Diagnostic 01

Status: **SYNTHETIC CONTROLLED METHOD-DISCRIMINATION DIAGNOSTIC — NOT P2**

Runner: `experiments/run_segmentation11_synthetic_structural_stress.py`  
Tests: `tests/test_segmentation11_synthetic_structural_stress.py`

## Purpose

The NCA-1.5a development run produced identical A/B inventories on six small
targets. That result is retained as a reproducibility observation, but the
fixture had limited structural discrimination. This separate, predeclared
synthetic fixture probes the known behavioral distinction between:

- A: frequency-trained greedy longest-match projection, which emits a
  non-overlapping path;
- B: SEGMENTATION-03 evidence proposals projected as all occurrences,
  preserving overlapping, nested, and crossing hypotheses.

## Frozen fixture design

The fixture is authored in the runner as fixed training and target mappings,
with fixed configuration. It contains:

- repeated multi-code-point substrings;
- varied left and right contexts;
- nested candidates (one span contained in another);
- crossing candidates (overlap without containment);
- punctuation-attached target text, while the lexical-surface gate excludes
  punctuation and whitespace;
- an unseen target retained with an explicit empty inventory.

The runner hashes the canonical fixture object and uses the same canonical
training/target manifest for both methods. Training and target IDs are
disjoint. No gold annotations or human judgments are inputs.

## Predeclared checks

The run fails if any of these structural expectations are absent:

1. A has no overlapping output pairs.
2. B preserves at least one nested pair.
3. B preserves at least one crossing pair.
4. B emits at least one multi-code-point candidate.
5. Candidate surfaces contain no whitespace or punctuation.
6. The unseen target remains present as an explicit no-proposal result.
7. Both methods use the same frozen input manifest and all targets remain
   represented.

These checks validate fixture discrimination and implementation invariants.
They are not expected linguistic labels and do not measure candidate quality.

## Interpretation

A/B output differences are expected because their projection objectives differ.
A greedy path suppresses overlapping alternatives by construction; B exposes
the inventory of supported overlapping hypotheses. Candidate counts therefore
must not be compared as if they were segmentation accuracy or token quality.

This synthetic experiment does **not** establish natural-language correctness,
accuracy, precision, recall, F1, reviewer agreement, method superiority, or a
winner. It is not natural-source material, is not eligible for P2, and must not
be sent to the blind reference panel as if it were an adjudicated corpus.

## Next research gate

After confirming the structural behavior, the next meaningful step is not more
infrastructure. It is to obtain a rights-reviewed, source-diverse natural corpus,
freeze source-family-aware train/target sampling, and then use the multi-hypothesis
blind-review protocol with independent reviewers. Until that material exists,
this stress fixture remains a software/experimental-method diagnostic only.

## Recorded execution 01

The first frozen run completed on the research branch at commit
`def0e36f1e073392296c30d2898671e13e1f85b7`.

- JCS workflow run: `50748928695` — SUCCESS.
- Synthetic fixture SHA-256:
  `ce6aaf98f9a6a7eb67bd757957789beb21fcceaef3ac8b941fe5edcb8432dc0e`.
- Artifact: `seg11-synthetic-structural-stress-diagnostic`
  (workflow artifact ID `17415097498`).

Observed inventory:

| Target | Method A | Method B |
|---|---|---|
| `stress-te-01` | `山海风中` | `山海`, `山海风`, `山海风中`, `海`, `海风`, `海风中` |
| `stress-te-02` | `山海风` | `山海`, `山海风`, `海`, `海风` |
| `stress-te-03` | no proposal | no proposal |

Aggregate structural observations:

- A: 2 spans; 0 overlapping pairs.
- B: 10 spans; 17 nested pairs and 4 crossing pairs.
- B: 8 multi-code-point spans.
- Both methods preserve the explicit no-proposal target.
- Punctuation/whitespace exclusion and all eight predeclared checks passed.

This is the intended discrimination of projection behavior: A emits a greedy
non-overlapping path, while B preserves a broader hypothesis inventory. The
result does not support a quality comparison or method ranking.

