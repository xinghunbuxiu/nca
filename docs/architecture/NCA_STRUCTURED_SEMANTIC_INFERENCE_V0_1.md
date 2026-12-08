# Structured Semantic Inference Boundary v0.1

## Purpose

Introduce the first model/provider-neutral boundary that accepts structured semantic proposals and validates them before they enter the article interpretation pipeline.

## Contract

- `SemanticInferenceRequest` carries immutable article text and validated exact evidence spans.
- `StructuredInferenceBackend` is an injected protocol. A provider adapter implements `infer(request) -> JSON text`; NCA core has no vendor SDK dependency.
- `decode_claim_frames` strictly parses schema version 1, rejects duplicate JSON keys, non-finite values, unknown/missing fields, duplicate claim IDs, invalid ClaimFrame values, and evidence references outside supplied article spans.
- `run_semantic_inference` records backend identity/version and a SHA-256 digest of raw output. It fails explicitly when no backend is configured or a backend raises; there is no heuristic/fake fallback.
- All decoded frames remain proposals. This module does not assess truth, independently verify model reasoning, or promote knowledge.

## Deliberate limits

- No production model adapter, HTTP transport, credentials, retry policy, cancellation, or timeout enforcement is included.
- Focused tests use a fixture backend and prove contract behavior only, not natural-language understanding.
- `interpret_article_with_backend` now binds each decoded ClaimFrame to a `ClaimCandidate` using the exact same `claim_id` and evidence IDs. Candidate text is copied from the cited source excerpts, not generated as an unsupported paraphrase. Concepts and relations remain empty rather than being fabricated.
- The helper returns both the validated `ArticleInterpretation` and the `SemanticInferenceResult`, so callers retain the backend identity/version and raw-output digest for audit linkage.
- The archive projection accepts the resulting interpretation and persists ClaimFrames, but the raw-output digest is not yet written into a dedicated inference audit record; that is the next persistence increment.
- Model output is untrusted input. Evidence references establish traceability to supplied text, not interpretation correctness.


- `SemanticInferenceResult` now retains the exact raw backend JSON text as well as its SHA-256 digest. This is necessary for reproducible audit, not just a digest-only trace.
- `project_article_interpretation(..., inference_result=...)` verifies article identity, backend identity/version, raw-output digest, and frame-to-claim consistency before writing anything.
- When supplied, raw backend output is stored as a content-addressed archive object. A dedicated `evidence` record (kind `OTHER`, structured locator `semantic_inference.raw_backend_output`) records its digest and backend producer; the extraction `learning_event.result_ref` points to that record. The raw output object is therefore recoverable through the archive and linked to the source/extraction event.
- This is audit preservation, not truth validation or model correctness certification. Callers must explicitly pass the inference result to the projection API.

## Validation

```bash
python -m unittest discover -s tests -p "test_semantic_inference.py" -v
```
