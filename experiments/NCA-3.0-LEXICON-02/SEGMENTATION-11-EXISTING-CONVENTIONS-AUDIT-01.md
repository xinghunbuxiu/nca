# SEGMENTATION-11 — Existing Serialization and Span Convention Audit 01

Date: 2026-12-06  
Status: REPOSITORY INSPECTION — design findings only; no code changed

## 1. Scope

Inspected the current research-branch implementations:
- `nca/segmentation10_adjudication_ledger.py`
- `nca/cognition.py`
- `nca/candidate_discovery.py`
- `nca/article_learning.py`

This audit records existing behavior so SEGMENTATION-11 does not invent incompatible offsets or silently change SEGMENTATION-10 digest semantics.

## 2. Existing canonical serialization behavior

SEGMENTATION-10 currently computes digests using:

```python
json.dumps(
    value,
    ensure_ascii=False,
    sort_keys=True,
    separators=(",", ":"),
).encode("utf-8")
```

The resulting bytes are hashed with SHA-256.

Observed properties:
- object keys are sorted by Python's string ordering;
- non-ASCII characters are emitted directly rather than escaped;
- insignificant JSON whitespace is omitted;
- output bytes are UTF-8;
- raw input text digests are SHA-256 over exact UTF-8 encoding;
- no Unicode normalization is performed before hashing;
- the current helper does not explicitly reject NaN/Infinity;
- the current code does not declare a cross-language canonicalization standard or a canonicalization profile version.

**Compatibility boundary:** SEGMENTATION-10 hashes and manifests must retain their existing exact behavior. SEGMENTATION-11 must not silently replace or reinterpret those digests.

**Risk:** matching this Python helper in another language is not automatically guaranteed by the phrase "sorted compact JSON". Key ordering, number formatting, Unicode handling, duplicate-key parsing, and non-finite numbers need a versioned specification and test vectors.

Recommendation for the next protocol decision:
- give every digest an explicit `canonicalization_profile_id`;
- preserve SEGMENTATION-10's current profile as a named legacy profile;
- choose a separately specified cross-language profile for new SEGMENTATION-11 records only after testing implementations and golden byte vectors in at least two independent runtimes;
- reject duplicate object keys and non-finite numeric values at ingestion;
- avoid floating-point values in identity-bearing records where integer or decimal-string representation is sufficient;
- never normalize raw source text before computing its source digest; any normalized derivative must be a separate artifact with its own transform/version/digest.

This audit does not select a new canonicalization library or claim cross-language compatibility.

## 3. Existing span coordinate behavior

The current foundation consistently uses Python Unicode string indices:
- `Observation.content` is a Python string and its digest is SHA-256 over exact UTF-8 bytes.
- `Representation.start/end` are validated against `len(observation.content)` and Python slicing `content[start:end]`.
- `candidate_discovery.py` explicitly documents offsets as Python Unicode code-point indices.
- Candidate occurrences use integer `start/end` and preserve overlapping occurrences.
- `article_learning.py` uses Python string enumeration and carries sentence/article offsets by integer addition.

Therefore the established NCA text-span convention is:

**zero-based, half-open Unicode code-point offsets over the exact decoded source string**: `[start, end)`.

The convention is not UTF-8 byte offsets and not UTF-16 code-unit offsets.

Required safeguards for SEGMENTATION-11:
- add `span_coordinate_system = "UNICODE_CODE_POINT_ZERO_BASED_HALF_OPEN"` to every record carrying text spans;
- bind every span to the exact source-text digest and decoding/encoding contract;
- validate `source_text[start:end] == span_text`;
- preserve original raw bytes or a content-addressed byte artifact when source-byte identity matters;
- for JavaScript/Java/UTF-16 consumers, provide explicit conversion maps; never reinterpret code-point offsets as native string indices;
- include astral-plane characters, combining marks, CRLF, and mixed Chinese/Latin text in cross-runtime test vectors;
- do not normalize NFC/NFD or rewrite line endings before validating stored offsets.

A code-point span is a coordinate convention, not a claim that the span is a word, token, or semantically valid segmentation.

## 4. Decision status

| Question | Existing finding | SEGMENTATION-11 decision |
|---|---|---|
| SEG-10 digest behavior | Python compact sorted JSON, UTF-8, SHA-256 | Preserve exactly; no migration |
| New cross-language canonicalization | Not specified | Open; require versioned profile and golden vectors |
| Text span offsets | Python Unicode code-point indices, zero-based half-open | Adopt as compatibility default for text spans |
| Raw text normalization | None before source digest | Preserve exact source; normalized forms are separate derived artifacts |
| Multi-runtime offsets | No conversion contract observed | Add explicit adapters and test vectors before cross-runtime use |

## 5. Limits

This is a source-code convention audit, not a security audit. It does not prove every historical artifact followed the same rules, nor does it establish a canonical serialization standard for future distributed nodes. No code, schema migration, ledger rewrite, or CI run was performed.

SEGMENTATION-11 remains design-only. Final Held-out remains sealed.
