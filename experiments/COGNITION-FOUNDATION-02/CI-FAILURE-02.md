# COGNITION-FOUNDATION-02 — CI failure record 02

Date: 2026-12-04

## Trigger

Dedicated workflow runs **47292445822**, **47292463501**, **47292507167**, and **47292513984** failed after the independent-observation support sweep was introduced.

## Failure

`tests/test_cognition_foundation_02.py` could not import `CONFIG` from `experiments.run_cognition_foundation_02`. The implementation replaced the fixed module constant with `config_for_support()`, but the evaluator test retained the obsolete import.

## Diagnosis and correction

This is a stale test import caused by an intentional evaluator API change. The test must import only the current generator/scoring API and assert the support-threshold behavior explicitly.

## Evidence policy

These failed workflow runs remain preserved. The test correction is committed separately; no prior failure evidence is overwritten.
