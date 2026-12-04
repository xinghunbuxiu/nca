# ARTICLE-LEARNING-01 — RESULT-01

Status: implementation and validation in progress.

This result record is opened before exact-head CI completes. Do not claim success until the dedicated Push, dedicated PR, and full NCA CI are checked against the exact final branch HEAD. Append validation results without overwriting prior failure records.


## Implementation validation — 2026-12-04

- Exact code/test HEAD: `b2673b4817caa0372cd74e12bc6b958964ad1fdf` (article module includes Latin full-stop sentence boundary; tests include Chinese and basic English splitting).
- Dedicated Push run `47342146341`: success. Focused tests 8/8 passed; deterministic runner completed.
- Runner output: 2 raw articles, 5 sentence units, 14 surface candidates; target candidate “模型通过” occurred 4 times across 2 articles; checkpoint replay equality passed; no semantic understanding or truth verification claimed.
- Subsequent changes to this experiment were documentation/archive and state-log commits only; final branch HEAD is checked separately. Dedicated PR run `47342255371` and full NCA PR run `47342255714` were queued when this record was amended. Do not claim those final-HEAD checks have passed until they complete.
