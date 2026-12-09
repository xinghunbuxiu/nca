# NCA Pre-adjudication Annotation Agreement v0.1

This module compares two independently validated records before adjudication.
It does not choose a winner, infer the true interpretation, or replace the
third-reviewer adjudication process.

## Alignment contract

Claims align only when their complete normalized evidence-span sets match
exactly. Claim IDs are annotator-local and are never used to align records.
Near-overlapping spans remain disagreements; the implementation does not
silently merge claims or hide segmentation differences.

## Reported dimensions

- Claim evidence-span precision/recall/F1.
- Exact ClaimFrame agreement and per-field agreement on aligned claims.
- Argument-role set precision/recall/F1 on aligned claim spans.
- Attribution agreement on aligned argument nodes.
- Directed argument-link precision/recall/F1. Endpoint claim spans, direction,
  link kind, and link evidence spans must all match.

Undefined denominators are reported as null, not silently converted to 1.0.
The report records both annotator identities and the source digest.

## Interpretation limits

High agreement does not prove that either annotation is true or complete.
Low agreement may reflect ambiguous source text, unclear annotation rules,
or annotator error. The adjudicator must inspect disagreements against the
source and preserve unresolved cases rather than mechanically averaging them.
Agreement is a diagnostic signal, not a quality certificate.
