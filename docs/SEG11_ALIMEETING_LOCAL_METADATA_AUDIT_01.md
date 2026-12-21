# SEGMENTATION-11 — AliMeeting Local Metadata Audit Utility 01

Date: 2026-12-21  
Branch: research/nca-3-0-segmentation11-adjudicator-qualification  
Status: **IMPLEMENTED AGAINST SYNTHETIC FIXTURES ONLY — NO ALIMEETING DATA ACQUIRED**

## Purpose

The reconnaissance found three unresolved source-integrity questions: raw TextGrid text whitespace, filename/tier speaker identity, and possible recording/TextGrid duration mismatch. This utility provides a local, read-only first-pass audit once an authorized custodian has placed the corpus in a local directory.

Files:
- `experiments/segmentation11_alimeeting_source_audit.py`
- `experiments/test_segmentation11_alimeeting_source_audit.py`

## What it checks

- Parses Praat long-format TextGrid metadata and distinguishes `IntervalTier` from `TextTier`; point records are counted separately and are not treated as intervals.
- Audits interval chronology within each IntervalTier: negative-duration records, source-order reversals, overlapping interval pairs (including non-adjacent and nested pairs), uncovered time gaps, and exact duplicate intervals are counted separately. Source order is checked as written; overlap and gap geometry is evaluated after sorting a separate copy by time, without changing source data. Checks are scoped to individual tier instances (not tier names), so repeated tier labels cannot create false cross-tier findings. These are structural findings for review, not automatic proof of bad alignment; gaps may be intentional and the audit does not infer linguistic boundaries.
- Recognizes near-field names of the form `R####_M####_[MF]_SPK####` and far-field names of the form `R####_M####`.
- Extracts speaker IDs from TextGrid tier names and flags filename/tier mismatches.
- Reports split/view counts and detects far/near views associated with the same meeting key. These are views of one session, not independent samples.
- Builds speaker-to-split presence from TextGrid tier IDs and reports speaker IDs appearing in more than one of Train/Eval/Test.
- Builds a meeting–speaker bipartite graph, computes transitive meeting connected components, and reports components spanning multiple splits. Meeting node identity is scoped to `(split, room_id, meeting_id)` because filename-derived room/meeting numbers are not assumed globally unique across splits; speaker IDs provide the cross-split edges.
- Counts declared interval records, text-bearing intervals, malformed records (missing text or time bounds), malformed quoted text values, multiline text values, empty intervals, intervals containing internal whitespace, and inline markers. Praat-style doubled quotes are handled; multiline quoted values are read with a 256-line bound. Unquoted values and trailing non-whitespace after a closing quote are rejected as malformed. Unknown marker payloads are aggregated under `<unknown>` and are never copied into the report.
- Checks global TextGrid bounds and interval bounds for structural anomalies, including per-tier chronology. Temporal comparisons are scoped to each IntervalTier and preserve source order; the utility does not sort or repair intervals.
- Optionally reads WAV headers using Python's standard-library `wave` module to compare duration metadata. It does not decode audio samples.

## Privacy and non-interference

- Transcript text is never included in the report or diagnostic messages.
- The report includes only file basenames, split/view, IDs, timing, aggregate counts and finding codes.
- Source files are opened read-only and are never rewritten.
- No corpus is downloaded, uploaded, copied into the repository, or used by CI.
- CI uses only tiny synthetic TextGrid fixtures authored in the test file.
- The optional WAV check reads container metadata only; compressed WAV codecs may be unsupported by the standard-library reader and will be reported as unreadable.

Example:

```bash
python -m experiments.segmentation11_alimeeting_source_audit /path/to/authorized/alimeeting \
  --audio-root /path/to/authorized/audio \
  --output alimeeting-metadata-audit.json
```

The expected local layout for optional duration matching is `<audio-root>/<Split>/<view>/<same-stem>.wav`, where split is Train/Eval/Test and view is far/near. If the provider's actual directory structure differs, map it explicitly before interpreting missing-WAV findings; do not silently infer matches by loose filename prefixes.

## Limits

This is a screening utility, not proof that:
- a TextGrid belongs to the intended recording;
- speaker IDs are globally stable across the release;
- a file's source rights permit the intended use;
- transcript content is an untouched character stream;
- timestamps are semantically aligned or corrected;
- all split leakage is absent (missing or unstable speaker IDs can hide leakage);
- connected components represent true independent source families (the graph only captures relationships exposed by the released speaker IDs); meeting IDs are split-scoped filename keys, not provider-verified global identifiers.
- a corpus split is independent by speaker/source-family connected component.

In particular, the parser intentionally does not normalize text, strip inline markers, tokenize Chinese, or emit sample text. The internal-whitespace count is a flag for inspection, not a decision that whitespace is erroneous. Unknown marker payloads are suppressed and counted only as `<unknown>`. The parser is a conservative reader for Praat long-format TextGrid. It supports bounded multiline interval text values and doubled-quote escaping, but this is not a substitute for validation against the complete Praat format corpus; nonstandard encodings, unusually long text values, and unusual tier metadata remain outside the verified fixture coverage.

## Gate decision

The tool is implemented and its synthetic tests are wired into a dedicated GitHub Actions workflow. Until the actual release's authorized raw TextGrid samples, source manifest, rights scope and speaker/session linkage are verified, AliMeeting remains **HOLD** and SEGMENTATION-11 P2 remains **BLOCKED**.
