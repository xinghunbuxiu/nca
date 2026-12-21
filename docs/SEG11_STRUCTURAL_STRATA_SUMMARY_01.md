# SEGMENTATION-11 Structural Strata Summary 01

Status: DEVELOPMENT DIAGNOSTIC ONLY

Module: experiments/segmentation11_structural_analysis.py
Tests: tests/test_segmentation11_structural_analysis.py

## Purpose

Summarize existing per-target A/B structural profiles without adding another
candidate generator or changing the blind-review protocol. The summary answers
two narrow descriptive questions:

1. In which target-text length buckets do the two methods produce matching,
   partially overlapping, disjoint, or jointly empty inventories?
2. How do candidate counts and overlap/nesting/crossing geometry accumulate
   across those same target-length buckets?

## Output

- A target-length × inventory-status cross-tab.
- Per-method, per-length-bucket target counts, targets with proposals, total
  candidate spans, mean spans per 100 code points, and overlap/nested/crossing
  pair totals.
- Per-length-bucket symmetric-difference span totals and their share of the
  total observed symmetric difference.

The summary enforces exact coverage of target profiles and count types. A
zero total symmetric difference yields an undefined share (Python None)
rather than a fabricated zero or one.

## Interpretation boundary

These are descriptive counts on the supplied diagnostic. They do not measure
precision, recall, F1, segmentation accuracy, linguistic validity, or method
superiority. A high overlap-pair count can simply reflect a method emitting
many nested hypotheses. The output is explicitly marked as development-only
and carries no claim that the input is eligible natural-source P2 material.

Do not use this summary to select a winner or replace independent review.
Its purpose is to identify which length strata and target observations deserve
inspection in the next SEG-11 experiment.
