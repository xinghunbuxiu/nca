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
- Current output returns ClaimFrames only. A subsequent increment must bind frames to existing `ClaimCandidate` objects and article-to-archive projection, preserving claim identity and evidence-subset checks.
- Model output is untrusted input. Evidence references establish traceability to supplied text, not interpretation correctness.

## Validation

```bash
python -m unittest discover -s tests -p "test_semantic_inference.py" -v
```
