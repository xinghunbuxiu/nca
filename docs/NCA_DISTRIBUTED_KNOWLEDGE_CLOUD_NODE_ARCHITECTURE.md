# NCA Distributed Knowledge and Cloud Node Architecture

Status: architecture decision / design baseline. This document does not claim that a production cloud node or distributed training system has been deployed.

## 1. Decision

NCA is designed as a distributed cognition and learning system. Local machines are replaceable workers and caches, not the authoritative home of all accumulated learning data.

- Do not build a local SQLite database as the authoritative NCA Anchor.
- Use portable, versioned JSON records for interoperable knowledge, learning events, checkpoints, manifests, and anchor state.
- Keep cloud coordination behind a provider-neutral Node API.
- Treat GitHub and Gitee as versioned repositories, replication/backup and review channels, not as the live transaction coordinator.
- Keep git-evo-agent as an Agent/execution host; NCA supplies cognition, learning, knowledge and memory services through explicit interfaces.

JSON is a data interchange and persistence format. It does not itself provide concurrency control, durability, authorization, or distributed consistency.

## 2. Separate data classes

Do not mix these classes into one ever-growing local training directory:

1. **Source materials**: user-provided documents, articles, code, web captures and their provenance metadata.
2. **Learning artifacts**: extracted concepts, relations, claims, examples, hypotheses, unresolved questions and correction records.
3. **Cognitive state**: current accepted/rejected/uncertain knowledge, conflict sets, evaluation status and pointers to supporting evidence.
4. **Model artifacts**: optional model weights, adapters, embeddings or training checkpoints, each with explicit format/version and reproducibility metadata.
5. **Operational evidence**: immutable event records, manifests, signatures, receipts and release decisions.

A learning artifact is not automatically a model parameter update. A successful parser or protocol test is not proof of understanding.

## 3. Logical node roles

- **Local Worker Node**: ingests assigned material, performs bounded processing, produces candidate learning artifacts and test results.
- **Knowledge Repository Node**: stores immutable, content-addressed source and learning objects; may be backed by Git/Gitee or object storage.
- **Cloud Coordinator Node**: authenticates writers, orders state transitions, performs compare-and-swap on the authoritative head, and commits idempotency records and decisions atomically.
- **Memory/Index Node**: maintains rebuildable indexes and retrieval projections. Indexes are caches, not the sole source of truth.
- **Agent Gateway**: exposes NCA capabilities to git-evo-agent without giving the Agent direct authority to rewrite trusted cognitive state.

One logical Anchor ID must have one authoritative serialization domain for policy changes and release decisions. Multiple replicas may serve reads, but must not independently accept conflicting authoritative writes.

## 4. Portable JSON object layout

A logical export package may contain:

```text
nca-export/
  export-manifest.json
  anchor/
    head.json
    policy.json
    decisions/
      <sequence>-<decision-id>.json
    operations/
      <operation-id>.json
    snapshots/
      <revision>.json
  knowledge/
    objects/
      sha256/<digest>.json
    learning-events/
      <event-id>.json
  evidence/
    <evidence-id>/manifest.json
    <evidence-id>/receipts/
  signatures/
    export-manifest.sig
    head.sig
    policy.sig
```

This is a logical interchange layout, not a commitment to a particular object-storage vendor or filesystem implementation.

- Content-addressed objects are immutable; their identifier is derived from the exact stored bytes under a declared digest algorithm.
- Decision and learning-event records are append-only. Corrections supersede or dispute prior records; they do not silently erase history.
- `head.json` is a small current-state pointer and is changed only through the coordinator's atomic conditional update.
- `operations/<operation-id>.json` preserves request binding and the original result for idempotent retry and crash recovery.
- Snapshots accelerate recovery but never replace the decision/event history needed to verify them.
- Signatures and private signing keys are not co-located as a trust assumption. Private keys remain in a separately controlled key service or signer.

## 5. Canonical bytes, hashes and signatures

Every signed JSON schema must define exact canonicalization, UTF-8 encoding, newline policy, allowed fields, schema version and digest domain. Do not label a serializer RFC 8785/JCS unless it implements that specification and passes its conformance tests.

Each manifest records object paths/IDs, byte lengths, digest algorithm and digests. Signatures cover explicitly defined canonical bytes or a domain-separated digest. Trust pins (Anchor ID, signing-key fingerprint, expected revision/sequence/checkpoint digest and policy digest) must be provisioned independently of the package being imported; a migrated package cannot authenticate its own freshness.

## 6. Coordinator transaction contract

The coordinator is the only authoritative writer for an Anchor ID. It must provide:

- authenticated and authorized caller identity;
- linearizable compare-and-swap on expected revision, sequence and checkpoint digest;
- atomic commit of head update, append-only decision record, idempotency record and signed receipt;
- same operation ID + same exact request returns the original result; same ID + different request is rejected;
- conflict responses bind the observed authoritative head;
- durable recovery after process restart;
- a single serialization order for policy revocation/advance and evaluator-key release decisions.

A release decision and a policy revocation must not race in separate storage paths. Both must be ordered by the same coordinator transaction boundary or equivalent consensus mechanism.

A signed response authenticates the server response; it does not authenticate the caller. Caller authentication and authorization are separate requirements.

## 7. Provider-neutral storage contract

The coordinator uses a storage adapter with explicit operations such as read-current-head, conditional-head-update, append-immutable-object, create-if-absent-idempotency-record, and atomic-commit. The adapter contract must state its consistency, atomicity, durability and failure semantics.

Do not assume that a generic object store, GitHub/Gitee API, or filesystem provides the required multi-object transaction or compare-and-swap semantics. If the selected provider cannot atomically commit the required records, add a transactional coordinator store or redesign the commit protocol; do not simulate atomicity with sequential file overwrites.

No cloud provider is selected by this architecture decision. Provider capabilities must be checked against current official documentation and verified with integration tests before implementation.

## 8. GitHub/Gitee and data growth

GitHub and Gitee are useful for:
- versioned source and schema definitions;
- reviewed knowledge bundles and reproducible learning experiments;
- immutable snapshots, export manifests and backup copies;
- distributed contribution and replication workflows.

They are not the live lock/CAS service for concurrent cognitive-state updates. A Git push, branch update or pull request is not automatically an atomic multi-object transaction for the Anchor protocol.

Large binary corpora, model weights and high-volume derived indexes should not be committed indiscriminately to ordinary Git history. Store them as content-addressed objects in an appropriate object store or artifact repository; keep manifests, metadata, hashes and selected small text artifacts in Git. Retention and replication policies must be explicit.

## 9. Cross-machine migration and recovery

A new machine must be able to continue without copying the old machine's entire working directory:

1. Authenticate to the same Anchor ID and obtain independently trusted pins/configuration.
2. Download a signed export manifest, current head, required snapshots and referenced immutable objects.
3. Verify schema versions, byte lengths, hashes, signatures, event/decision continuity and referenced-object availability.
4. Compare the imported revision/sequence/checkpoint with a fresh authoritative coordinator read. Reject stale or forked state.
5. Rebuild local indexes and caches from portable source objects and learning events.
6. Resume work using new idempotency operation IDs; for an uncertain prior operation, retry/query with the original operation ID.
7. Keep local caches disposable and bounded. Eviction must never delete the only authoritative copy of user data.

Migration must not trust a newer-looking timestamp inside the exported package as proof of freshness.

## 10. Retention and local storage policy

- Local workers keep only assigned inputs, active working sets, bounded caches and explicitly pinned offline bundles.
- Source material is deduplicated by content digest where lawful and appropriate; provenance and access controls remain attached.
- Derived artifacts reference source digests rather than repeatedly embedding full source documents.
- Rebuildable indexes and temporary intermediates have quotas and eviction policies.
- User deletion/retention requirements must be represented explicitly; immutable audit evidence must not become an excuse to retain personal content without a defined lawful basis.
- Backups are verified periodically by restore tests, not merely by successful upload logs.

## 11. Integration boundary with git-evo-agent

git-evo-agent calls NCA through versioned capabilities such as:
- ingest material and return a processing receipt;
- propose learning artifacts;
- retrieve relevant knowledge with provenance and uncertainty;
- submit evidence for contradiction/correction review;
- request a bounded learning/evaluation run;
- inspect cognitive-state and checkpoint status.

The Agent may orchestrate tasks and tools, but it cannot silently mark candidate knowledge as trusted or bypass NCA's evaluation and provenance rules. NCA must remain usable independently of any one Agent framework.

## 12. Non-goals and explicit limitations

- No authoritative local SQLite Anchor.
- No client-side direct writes to trusted head/policy/decision state.
- No Git push or Gitee push as a distributed lock or transaction coordinator.
- No mutable single JSON file as the entire knowledge store.
- No claim that JSON alone solves distributed consistency.
- No claim that the current external-anchor client or in-memory fake is a production cloud service.
- No claim that distributed storage itself creates cognition, understanding or model training.
- No requirement that all raw materials be retained forever or copied to every node.

## 13. Implementation sequence

1. Freeze this provider-neutral architecture and data-class boundaries.
2. Specify versioned JSON schemas and exact canonical-byte rules.
3. Implement portable export/import validation and content-addressed object references, using temporary directories only as test fixtures.
4. Define coordinator and storage-adapter conformance tests, including crash/retry/concurrency cases.
5. Select a cloud provider only after verifying required atomicity, consistency, authentication and durability capabilities.
6. Implement one remote coordinator and run multi-client integration tests.
7. Integrate NCA's ingest/learn/retrieve/correct API with git-evo-agent.
8. Demonstrate cross-machine recovery and bounded local-cache behavior.

Until steps 4–6 are implemented and verified, the cloud Anchor remains a design/protocol target, not a deployed service.
