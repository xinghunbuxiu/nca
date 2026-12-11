# SEGMENTATION-11 — Record Digest Envelope Decision 01

Date: 2026-12-11
Status: PROPOSED CONTRACT — no runtime implementation, no profile freeze, no migration

## 1. Decision scope

Define one unambiguous digest boundary for new SEGMENTATION-11 structured records.

This contract does not change SEGMENTATION-10, does not redefine raw-source digests, and does not claim semantic correctness or adjudicator qualification. It is conditional on the proposed `NCA-JCS-SEG11-01` profile passing its cross-runtime acceptance gate and being explicitly frozen.

## 2. Keep three digest domains separate

1. **Raw source digest** — SHA-256 over the exact original source bytes. No JSON wrapping, Unicode normalization, newline conversion, whitespace rewriting, or decoding/re-encoding before hashing.
2. **Structured record digest** — SHA-256 over the JCS canonical UTF-8 bytes of the envelope in Section 3.
3. **SEGMENTATION-10 legacy digest** — preserve the existing `NCA-JSON-PYTHON-LEGACY-01` behavior and all historical values exactly. Never recompute old records using the SEG-11 envelope.

A digest field must identify its domain and algorithm through its record contract. A bare 64-character hex string is not a sufficient digest type.

## 3. Structured record envelope

The exact logical envelope is:

```json
{
  "canonicalization_profile_id": "NCA-JCS-SEG11-01",
  "digest_algorithm": "SHA-256",
  "domain": "NCA-SEGMENTATION-11-RECORD",
  "payload": {},
  "record_type": "ReferenceItem",
  "schema_version": "NCA-SEG11-REFERENCE-ITEM-01"
}
```

Rules:

- The envelope has exactly these six keys. Unknown or missing keys are rejected.
- `domain` is the fixed literal shown above for this record family. It is not caller-selectable.
- `canonicalization_profile_id` must equal the profile actually used to canonicalize the envelope.
- `digest_algorithm` is fixed to `SHA-256` in this version.
- `record_type` and `schema_version` are explicit and validated against the payload schema registry.
- `payload` contains the record's business fields only.
- The envelope is serialized once using the frozen JCS profile; the digest is SHA-256 over those exact UTF-8 bytes.
- The stored `record_digest` is outside the envelope and MUST NOT be included in its own payload.
- No ambiguous string concatenation, implicit separators, or pre-hash normalization is permitted.

The digest value is represented as lowercase hexadecimal in storage. When another record refers to this record, it carries both the stable record ID and the digest, plus the digest domain/profile where the referring schema requires explicit verification context.

## 4. Payload and self-reference rules

- Payload fields are defined by the versioned record schema; this envelope does not make arbitrary payloads valid.
- A record payload must not contain its own `record_digest`, canonical envelope bytes, or a field whose value is derived from its own digest.
- Cross-record references use stable IDs and the already-computed digest of the referenced record. The referenced record is finalized first.
- Cyclic digest dependencies are invalid. If two records need to refer to one another, introduce a separate relationship record that references both finalized records; do not create mutually dependent hashes.
- Optional fields must follow one schema-defined representation (present with null, or omitted). The same schema version cannot permit both forms for the same semantic state.
- Arrays preserve their declared order. If a field is mathematically set-like, its schema must define a deterministic ordering before envelope construction; the generic canonicalizer does not reorder arrays.

## 5. Event-chain records

An event is a structured record using the same envelope mechanism, with:

- `domain = NCA-SEGMENTATION-11-EVENT`;
- `record_type = <registered event type>`;
- `schema_version = <event schema version>`;
- `payload.previous_event_digest` equal to the prior event digest, or null only for the first event in a new chain.

The event digest is calculated over the envelope including `previous_event_digest`. The event digest itself is stored outside the envelope. This binds the event to the preceding digest without self-reference.

An event chain provides tamper evidence only relative to a separately retained trusted chain head. It does not authenticate the writer, establish trusted time, prevent full-chain rewriting by a privileged actor, or prove event truth.

Do not retrofit this envelope onto SEGMENTATION-10 event hashes.

## 6. Raw source binding

When a structured record refers to source material, the payload records:

- source artifact ID;
- raw source digest algorithm and value;
- exact byte length;
- declared decoding (initially strict UTF-8 where applicable);
- decoded-text coordinate system when spans are present.

The source digest is computed before decoding. Span offsets continue to use the existing zero-based, half-open Unicode code-point convention over the exact strictly decoded string. The structured record digest binds the source-digest metadata; it does not replace the raw source digest.

NFC/NFD and LF/CRLF source variants remain distinct raw artifacts even if a downstream display renders them similarly.

## 7. Minimal validation gate

Before implementation, tests must demonstrate:

1. Changing `domain`, `record_type`, `schema_version`, profile ID, or payload changes the structured digest.
2. Identical logical envelopes produce byte-identical canonical bytes and digest in the two accepted runtimes.
3. A record digest mistakenly included in its own payload is rejected by schema validation.
4. A reference to a nonexistent or digest-mismatched prior record is rejected.
5. Cyclic record references are rejected by the record-commit procedure.
6. First event accepts null previous digest; later events require the exact prior event digest.
7. Raw source NFC/NFD and LF/CRLF variants retain distinct raw digests.
8. SEGMENTATION-10 fixtures and historical digest values remain unchanged.
9. Unknown envelope keys, missing envelope keys, wrong field types, duplicate JSON keys, invalid Unicode, and unsupported numeric values are rejected before digest acceptance.
10. Re-encoding the same payload under a different profile ID cannot be mistaken for the same digest domain.

The test report records exact envelope bytes, SHA-256, runtime/library versions, and fixture-set digest. Hash equality without byte equality is insufficient for diagnosing conformance.

## 8. Rejected alternatives

- **Hash payload only:** rejected because identical payloads could be reused across record types, schema versions, or protocol domains without the digest binding those distinctions.
- **Concatenate domain strings and payload bytes:** rejected because variable-length concatenation requires a separate framing protocol and creates avoidable ambiguity.
- **Include record_digest inside the hashed object:** rejected as self-referential.
- **Use raw-source digest as record digest:** rejected because source identity and structured-record identity are different claims.
- **Migrate SEG-10 records:** rejected; historical evidence must remain byte-for-byte stable.

## 9. Implementation boundary and next gate

This proposal is not yet an authorization to add a production digest helper. First complete the JCS profile gate: independent RFC 8785 reference agreement, cross-runtime canonical-byte equality, negative-input rejection, and a versioned evidence report. Then implement this envelope as a small isolated helper with schema validation at the record boundary.

Do not build a general serialization framework, registry service, distributed ledger, or new custody infrastructure for this step. Reuse the existing record schemas and append-only experiment boundaries. No real corpus, human adjudication, qualification threshold, calibration update, or Final Held-out access is authorized by this document.

## 10. Bounded conclusion

SEGMENTATION-11 structured-record identity is proposed as SHA-256 over a JCS-canonicalized, six-field, domain-separated envelope. Raw source bytes and SEGMENTATION-10 historical records remain separate digest domains. The proposal becomes implementable only after the JCS conformance gate is formally accepted.
