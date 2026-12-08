# SEGMENTATION-11 — Golden Vector Corpus Design 01

Date: 2026-12-06  
Status: PROVISIONAL FIXTURE / NOT CROSS-RUNTIME VERIFIED

## 1. Scope

This experiment creates a small, repository-owned golden-vector seed for evaluating the proposed `NCA-JCS-SEG11-01` canonicalization profile.

It does not implement a canonicalizer, establish RFC 8785 conformance, freeze the profile, or modify SEGMENTATION-10. Expected canonical strings are explicitly stored so Python and Node implementations can be compared against identical bytes rather than each other’s self-generated output.

Fixture:
`experiments/NCA-3.0-LEXICON-02/fixtures/segmentation11/NCA-JCS-SEG11-GOLDEN-VECTORS-01.json`

## 2. Included positive vectors

| ID | Coverage |
|---|---|
| V001 | Empty object |
| V002 | Boolean and null |
| V003 | Chinese, astral-plane value, combining sequence |
| V004 | Control character, quote, line-feed, slash escaping |
| V005 | Array order preservation |
| V006 | Integers at and within the IEEE-754 safe-integer boundary |
| V007 | UTF-16 property-key ordering where astral U+1F600 sorts before BMP U+E000 |

The canonical JSON text, UTF-8 digest, and input representation are all recorded. The expected SHA-256 values were calculated over the literal canonical JSON UTF-8 bytes. They are fixture expectations, not runtime conformance evidence.

## 3. Raw source digest cases

The fixture separately includes:
- NFC `é` (UTF-8 `c3a9`);
- NFD `e + COMBINING ACUTE ACCENT` (UTF-8 `65cc81`);
- LF source text;
- CRLF source text.

These must remain byte-distinct. The source digest is computed over the exact source UTF-8 bytes; it is not the digest of a canonicalized JSON wrapper and must not normalize Unicode or line endings.

## 4. Negative vectors

The fixture includes inputs expected to be rejected:
- duplicate object property names;
- NaN and positive/negative Infinity;
- lone high and low UTF-16 surrogates;
- an integer outside the safe-integer range unless a schema explicitly encodes it as a decimal string.

Duplicate-key tests must operate at parse time. Once a generic object/dictionary parser has discarded one duplicate value, later canonicalization cannot detect the original ambiguity.

## 5. Important limitations and follow-up corrections

This is a seed corpus, not a complete RFC 8785 conformance suite. It does not yet cover all ECMAScript number serialization edge cases, exponent formatting, negative zero, property names with more complex UTF-16 ordering, or every invalid I-JSON input.

During fixture preparation, initial expected digests for several canonical strings were found not to match the final stored canonical property order. The fixture was corrected in a subsequent append-only commit before this record was finalized. The earlier incorrect fixture commit remains in Git history as a preparation error; it must not be silently erased. The current fixture file is the corrected version.

The expected digests were recalculated over the exact stored canonical strings. Before calling them authoritative JCS vectors, independently verify each canonical string against at least one established RFC 8785 implementation and then require a second independent runtime to match. If a reference implementation disagrees, preserve the disagreement and investigate the specification/fixture; do not change expected bytes without a new versioned fixture and explanation.

## 6. Required runtime test protocol

For each runtime:
1. Load the fixture without changing its string contents.
2. Parse valid inputs using a parser that rejects duplicate keys and invalid Unicode before materializing a map.
3. Canonicalize using an RFC 8785 implementation, not a local approximation.
4. Compare emitted canonical UTF-8 bytes byte-for-byte with `canonical_json`.
5. Compute SHA-256 over emitted bytes and compare with `sha256`.
6. Verify each invalid input is rejected for the declared reason class.
7. Hash raw source cases from their exact UTF-8 bytes and compare with the recorded digest.
8. Record runtime version, library name/version, OS/architecture, fixture file digest, per-vector output, and failure details.

Initial target runtimes: Python and Node.js. Add Java only if it materially broadens the intended node ecosystem. Library versions must be pinned for each recorded run; do not rely on a floating latest version.

## 7. Acceptance gate

The profile remains `PROVISIONAL` until:
- all positive vectors match exact bytes and SHA-256 in two independent runtimes;
- all negative cases are rejected as specified;
- independent RFC 8785 reference implementation agrees with the expected canonical bytes;
- raw-source normalization/line-ending distinction tests pass;
- a versioned result record captures runtime/library versions and the fixture digest.

A single runtime passing is not cross-runtime conformance. Matching hashes without matching canonical bytes is insufficient as a debugging result. A mismatch is preserved as a failed experiment and must not be averaged away.

## 8. Separation from cognition and prior evidence

No production cognition, candidate discovery, article learning, SEG-10 ledger, source reliability posterior, or Final Held-out data is used or modified. This experiment tests data interchange integrity only. It does not show that the model understands language, learns concepts, or identifies truth.
