# COGNITION-FOUNDATION-02 — CI failure record 01

Date: 2026-12-04

## Trigger

Full repository PR workflow run **47291824068**, exact HEAD `4ca343df6a6aff35a57cbf1804c62dc242a62137`.

## Failure

`tests/test_nca3_candidate_discovery.py::test_context_statistics_are_surface_only`

The test configured `context_window=1` but expected two-character left/right context strings (`x-`, `z-`, `-y`, `-w`). The implementation correctly returned one character on each side. Full suite: 538 tests executed, 1 failure.

## Diagnosis and correction

This is a test fixture expectation/configuration mismatch, not evidence of semantic or candidate-discovery failure. The test is corrected to request a two-character context window, preserving the intended assertions.

## Evidence policy

This failed run and its exact failure remain archived. The fix is a new commit; no failed test or report is overwritten.
