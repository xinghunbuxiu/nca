# SEGMENTATION-11 NCA-1.5a Controlled Development Run 01

Status: CONTROLLED DEVELOPMENT DIAGNOSTIC — NOT P2

Runner: `experiments/run_segmentation11_nca15a_development_diagnostic.py`
Tests: `tests/test_segmentation11_nca15a_development_run.py`
Input: `data/nca_1_5a_corpus.jsonl`

## Purpose

Exercise the existing common-input A/B candidate generators on a repository
corpus with an explicit train/test split. This advances beyond hand-written
unit-test samples while preserving the distinction between development data
and eligible natural-source P2 material.

## Input gate

The runner requires stable unique IDs, non-empty sentence text, explicit
`train`/`test` split labels, a project-authored source declaration, and a
project-authored rights declaration. It hashes the exact corpus bytes before
processing.

Only `id`, `split`, and `sentence` are projected into the generator input.
Gold facts, gold status, phenomenon labels, and other annotations are not
passed to either method and are not copied into the result.

## Experiment

- Training observations: the corpus `train` split only.
- Target observations: the corpus `test` split only.
- Method A: frequency-trained greedy longest match.
- Method B: SEGMENTATION-03 evidence proposer with all overlapping occurrences.
- Both methods receive the same canonical input manifest.
- Output includes source-aligned candidate spans, per-target inventory
  differences, length-stratified status, and span-geometry summaries.

The runner writes a deterministic JSON result with the exact corpus SHA-256,
input-manifest digest, generator configurations and outputs, and descriptive
strata summary. It also emits a compact console summary for CI inspection:
per-method proposal/span totals, inventory-status counts, total symmetric
difference, and per-target span counts/Jaccard values. These are descriptive
inventory diagnostics, not quality scores.

## Interpretation limits

The NCA-1.5a corpus is a small, project-authored controlled evaluation corpus.
It is not naturally sourced P2 material and has not been independently
adjudicated as a segmentation corpus. This run is useful for reproducibility,
pipeline integration, and identifying concrete candidate differences. It
does not establish linguistic correctness, accuracy, reviewer agreement,
method superiority, or a winner. No P2 panel is prepared.

A future natural-source P2 run still requires the rights/provenance/source-family
intake gate and a frozen sample before candidate generation.
