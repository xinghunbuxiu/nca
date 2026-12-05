# SEGMENTATION-03 Maximum-Overlap Inquiry Policy — Baseline 01

Date: 2026-12-05  
Status: IMPLEMENTED; CI RESULT PENDING

## Policy

`nca/segmentation03_inquiry_policy.py` implements one deliberately simple policy:

1. Enumerate registered candidate occurrences from the current hypothesis store.
2. Ignore occurrences with decisive local feedback (`SUPPORTED_HERE` or `REJECTED_HERE`).
3. Count overlapping candidate occurrences in the same observation.
4. Require at least two competing hypotheses and at least one local evidence ID.
5. Select the occurrence with the greatest overlap count.
6. Break ties deterministically by opaque observation ID, start, end, and candidate ID.
7. Return an `Inquiry` proposal only; it never generates a teacher answer.
8. Abstain with an explicit reason when there are no candidates, no competing overlaps, no local evidence, or all occurrences are decisively reviewed.

The policy does not inspect gold labels, fixture family/split metadata, validation, or final-heldout.

## Tests and runner

Tests cover maximum-overlap selection, insertion-order-independent tie-breaking, skipping decisively reviewed occurrences, no candidates, no competing overlaps, missing evidence, complete local review, and invalid inquiry IDs. The controlled runner demonstrates one ASK and one ABSTAIN case.

## Limits

This is a deterministic selection baseline, not a learned question policy. It selects *where* to ask; it does not establish that the question is semantically useful or that the teacher response is correct. No adaptive question generation, semantic learning, or lexical grounding is claimed. Final-heldout remains sealed.

## Evaluation still required

After CI passes, evaluate the selected inquiry against the controlled interaction fixture and measure ambiguity reduction per answer, duplicate/unnecessary inquiries, correct abstention, and cross-context contamination. Compare against no-inquiry. Do not count more questions as improvement.
