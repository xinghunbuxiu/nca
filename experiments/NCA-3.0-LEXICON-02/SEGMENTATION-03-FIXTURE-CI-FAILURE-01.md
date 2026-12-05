# SEGMENTATION-03 fixture CI failure 01

Date: 2026-12-05
Classification: TEST-ORACLE / FIXTURE-AUDIT ASSERTION DEFECT

- Failing workflow: 47477295964
- Job: 145539680924
- Tested commit: 644262df62f0b184c8cde46e82519c78e9ce20b2
- 31 tests ran; 30 passed and 1 errored.
- Failure: audit_segmentation03_fixture searched for family IDs ending in "ambiguous-single" and "ambiguous-cross", but generated IDs are "ambiguous-validation-single" and "ambiguous-validation-cross". The audit suffix predicate was too specific and raised StopIteration before checking the intended ambiguity property.
- Classification: fixture-audit test assertion defect. The failure does not establish a defect in candidate discovery or evaluator scoring.
- Preserve this failed run permanently. Correct only the family suffix selectors to "-single" and "-cross"; do not change fixture content or gold spans.
- A passing rerun must be tied to the corrected exact commit.
