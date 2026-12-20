# SEG-11 P1 External Monotonic Anchor Protocol Contract

Status: protocol/client reference implementation; no remote service is deployed or claimed.

## Purpose and trust boundary

The SQLite checkpoint database is a local transactional adapter. It cannot be its own rollback anchor. This protocol defines the separate authority that stores the current checkpoint digest and provides an atomic compare-and-swap (CAS) operation.

The external anchor must run under an independently administered trust boundary. It must not share the SQLite database, writable host, credentials, backup administrator, or signing private key with the evaluator host. A service hosted by the same compromised machine is not an independent anchor.

The client implementation is experiments/segmentation11_p1_external_monotonic_anchor.py. Its transport is an injected AnchorTransport protocol. No HTTP, RPC, Cloudflare Worker, database backend, authentication mechanism, or remote service is implemented by this change.

## Signed response envelope

The service returns exact UTF-8 bytes containing canonical JSON followed by exactly one LF, plus a detached RSA/SHA-256 signature. The public-key DER SHA-256 fingerprint and anchor_id are pinned independently by the client.

Exact fields:
- schema: NCA-SEG11-P1-EXTERNAL-MONOTONIC-ANCHOR-01
- anchor_id: provisioned immutable anchor identity
- revision: positive integer incremented exactly once per committed head transition
- sequence: current SEG-11 trust-policy sequence
- checkpoint_sha256: current monotonic checkpoint digest
- status: HEAD, COMMITTED, or CONFLICT
- operation_id: null for HEAD; 32 lowercase hexadecimal characters for CAS receipts

The client checks canonical bytes, exact field set, schema, anchor identity, positive counters, digest shape, RSA signature length, detached signature, and the independently pinned signing-key fingerprint. read() additionally requires the caller's expected revision, policy sequence, and checkpoint digest; a valid old signed response is not accepted as current state.

## Atomic compare-and-swap

A CAS request binds expected anchor revision, expected policy sequence, expected current checkpoint digest, next policy sequence (must equal current sequence + 1), next checkpoint digest, and caller-generated operation ID.

The service must compare all expected fields and update the head in one durable atomic transaction. A successful transition increments anchor revision by exactly one and returns a signed COMMITTED receipt bound to the operation ID and new state. A failed comparison returns a signed CONFLICT receipt describing the actual current head; the client fails closed with AnchorConflict.

### Idempotency and uncertain outcomes

The service must durably store (operation_id, canonical request digest, signed receipt) in the same transaction as the head update. Repeating an identical request with the same ID returns the original receipt. Reusing the ID with different request bytes is rejected. The idempotency record must survive process restart and disaster recovery.

If the client loses the response after sending CAS, it must retry with the exact same operation ID and request. It must not generate a new ID merely because the response timed out. A recovered COMMITTED receipt proves that operation committed; the client must then perform a fresh independently pinned read before treating the returned state as the current head, because later operations may already have advanced it.

## Service authentication and key custody

A valid service signature authenticates the response, not the caller. The transport must separately authenticate and authorize writers (for example, mutually authenticated TLS plus narrowly scoped client credentials). Read and CAS permissions should be distinct. All CAS requests must be authorized against an operator-controlled policy; the service must not accept arbitrary unauthenticated checkpoint updates.

The anchor signing key must be held outside the evaluator host, preferably in HSM-backed custody. Private-key export should be disabled where possible. Key rotation requires a separately authenticated transition ceremony with dual control; this client currently supports one pinned signing key and does not implement rotation.

## Bootstrap, recovery, and availability

Initial anchor_id, revision, sequence, checkpoint digest, and signing-key fingerprint must be provisioned through an authenticated out-of-band ceremony. The protocol client deliberately has no self-service bootstrap method.

Service backups must preserve the head and idempotency records consistently. Restoring a backup behind a previously published independent anchor state must be detected by the client's exact revision/sequence/digest pin and must fail closed. A service unable to prove its state must refuse writes; availability must never be recovered by silently resetting revision or sequence.

If local SQLite commits a new checkpoint but external CAS fails or its outcome remains unknown, the system enters reconciliation-required state. It must not roll back SQLite, unseal an evaluator, or create a new operation ID. Retry the exact operation ID, obtain the signed receipt, then read and reconcile the external head. If the external anchor advanced but the local database did not, restore/rebuild local state from independently verified policy artifacts and the anchor chain; do not lower the anchor.

## Scope of current implementation

Implemented here:
- signed envelope verification and independent signing-key pin
- strict canonical JSON and schema validation
- exact expected-state checks on reads
- one-step sequence and revision checks on committed CAS receipts
- signed conflict handling
- operation-ID validation and retry contract
- test-only in-memory atomic service model

Not implemented:
- a real independent remote service or transport
- service-side durable CAS, idempotency storage, backup/restore, consensus, or high availability
- client authentication, authorization, rate limiting, audit operations, or key rotation
- atomic cross-system transaction spanning local SQLite and remote anchor
- integration of the anchor client into witness registration, policy advance, or evaluator unseal

The test fake is a protocol test double only. Passing its tests demonstrates client-side protocol checks against that model; it does not demonstrate an independently operated trust service, production security, or distributed consensus.
## Evaluator release must be serialized at the anchor

A signed read followed by a local unseal is NOT sufficient: a remote revocation CAS could commit between the read and the local release decision. The external service must therefore expose a future atomic release-decision operation (not implemented by the current client).

The required operation must atomically compare the exact anchor revision, policy sequence, and checkpoint digest; bind the run ID, frozen manifest digest, witness identity, witness key fingerprint, and decision type into an append-only decision record; and return a signed receipt containing the new anchor revision and the bound decision digest. Policy advancement/revocation CAS and release-decision append must serialize on the same service-side transaction/consensus order.

Ordering semantics: if revocation commits first, the release-decision request against the old revision must conflict and unseal is denied. If the release-decision append commits first, the release is ordered before the later revocation; the signed decision receipt is durable evidence of that order. The local process must verify this receipt before the evaluator key is released. A timeout must be retried with the same idempotency key, never guessed as success or failure.

Do not implement this as a time-limited client-side lease unless the service provides durable fencing tokens, expiry semantics, renewal, crash recovery, and CAS enforcement of every token. A client-held HTTP connection or local SQLite transaction does not lock the remote anchor.

Until this operation exists and is integrated through the actual evaluator-key release boundary, the external anchor client is not sufficient for production unseal authorization.

## External atomic release-decision client contract (reference implementation)

The client now exposes `ExternalReleaseDecisionClient.append_release_decision()`. The transport operation binds:
- expected anchor revision, policy sequence, and checkpoint digest;
- unique run ID and exact frozen-manifest SHA-256;
- witness identity and witness public-key DER SHA-256 fingerprint;
- fixed decision type `EVALUATOR_KEY_RELEASE`;
- caller-generated 32-hex operation ID.

A committed receipt is canonical UTF-8 JSON plus one LF and a detached RSA/SHA-256 signature. It binds every request identity field, the committed anchor revision, unchanged policy sequence/checkpoint, and a decision digest recomputed by the client from the exact decision fields. The committed decision increments anchor revision by exactly one. A signed conflict is fail-closed. The client independently pins the anchor ID and signing-key fingerprint and checks exact fields, signature length, canonical bytes, request binding, counters, checkpoint, and decision digest.

**Server obligations are stronger than the client checks:** the service must evaluate ACTIVE status from its own authoritative, signature-verified policy state, not from a client-provided `active=true` assertion. The release append and policy revocation/advance CAS must share one durable transaction or consensus serialization order. The server must persist the append-only decision record, idempotency key/request binding, and signed receipt atomically. Same-ID/same-request retries return the original receipt; same-ID/different-request reuse is rejected.

Ordering: revocation first means the old expected revision conflicts and no release is authorized. Release decision first means the decision is durably ordered before a later revocation. The caller must verify the committed receipt before crossing the actual evaluator-key release boundary. After a timeout, retry the exact same operation ID and request; do not mint a new ID or infer the outcome.

Crash recovery rule: if the service committed the decision but the caller crashed before local key release, recovery must query/retry the same operation ID and verify the original signed receipt. The receipt proves the decision's order, but this client does not itself recover or release key material. The evaluator integration must separately prove that the exact run/manifest/witness tuple matches the frozen local run and that the release operation is idempotent and cannot release a different key or run.

The service must authenticate/authorize the writer independently of response signing. The receipt signature authenticates the service response; it does not authenticate the caller. The service must also validate the witness identity/key against its authoritative active policy. This client sends identity and fingerprint only: it does **not** upload or independently verify the witness receipt, archive, or raw evidence. Unless the server separately verifies those artifacts, it must not claim independent verification of witness evidence.

Implemented in this repository:
- transport method contract for atomic release-decision append;
- client-side request validation and strict signed receipt verification;
- decision digest recomputation and exact request binding;
- test-only fake service model and tests for revocation-before-decision, decision-before-revocation, stale revision, idempotent retry, operation-ID misuse, receipt tampering, timeout-after-commit recovery, and concurrent ordering.

Still not implemented:
- real remote service, transaction/consensus backend, durable decision log or idempotency database;
- server-side authenticated writer identity, policy signature verification, authoritative witness registry, or service-side evidence verification;
- production transport, HSM custody, backup/restore, operational recovery;
- integration with local policy advance, witness registration, frozen-run lifecycle, or actual evaluator-key release.

The fake model is deliberately in-memory and process-local. Its lock demonstrates the intended ordering in unit tests only. It is not evidence of distributed linearizability, durable commits, service authentication, production security, or consensus.

## Lifecycle integration — reference implementation added

The external atomic release-decision client is now connected to the frozen-run lifecycle through \`unseal_for_evaluator_with_external_anchor()\`.

The call order is deliberately constrained:

1. Acquire the run lifecycle lock, then the local monotonic policy-head lease.
2. Re-verify the frozen manifest, every submission and intake receipt, witness archive, signed witness receipt, independent witness-key pin, signed trust policy, and local policy checkpoint.
3. Confirm that the witness identity and key fingerprint in the verified signed receipt match the recorded witness event.
4. Only after all local integrity checks pass, call the external atomic release-decision operation using the exact anchor revision, policy sequence/checkpoint, run ID, frozen manifest digest, witness identity/key fingerprint, and caller-supplied operation ID.
5. Verify the signed external receipt through \`ExternalReleaseDecisionClient\`.
6. Append \`EVALUATOR_UNSEALED\` with the external decision fields and the SHA-256 digests of the signed receipt and detached signature.

The remote request therefore occurs immediately before the local unseal event append, while the local lifecycle lock and local policy-head lease remain held. A remote conflict, timeout, invalid signature, wrong receipt binding, or local integrity failure produces no \`EVALUATOR_UNSEALED\` event.

The supported lifecycle CLI now requires an authenticated transport factory (\`module.path:callable\`), independently pinned anchor signing key and anchor ID, expected anchor revision, and a caller-generated operation ID. If a previous attempt recorded \`WITNESS_RECEIPT_VERIFIED\` but the remote response was lost, the CLI skips duplicate witness recording and retries the exact external operation using the same ID.

The old \`unseal_for_evaluator()\` API remains a local-checkpoint reference path for historical tests. It is not the externally anchored pilot path. New integrations should use \`unseal_for_evaluator_with_external_anchor()\` or the CLI with a separately implemented authenticated transport adapter.

### Validation boundary

The integration tests cover:
- successful external decision binding in the local unseal event;
- revocation committed first, which denies unseal;
- local frozen-input mutation, which prevents any remote release request;
- lost response after remote commit, followed by same-operation-ID recovery without a second decision.

This is still a reference integration, not a production key-custody deployment. The external service and authenticated transport are not deployed here; its durable idempotency, authoritative policy verification, writer authentication, backup/recovery and signing-key custody remain service-side obligations. The code appends a verified lifecycle unseal event; the answer key remains in out-of-band evaluator-controlled storage, so this does not claim that cryptographic key material is physically released by this repository.



## SEG-11 P2 — durable reference service transaction model (experimental)

The repository now contains `experiments/segmentation11_p2_durable_anchor_reference.py`. It is a single-host POSIX reference model intended to test service-side transaction obligations that the P1 in-memory fake could not establish.

The reference model:
- serializes writers across processes with an OS file lock;
- writes the head, witness registry, idempotency request digests, exact signed receipts, and append-only release-decision records into one canonical state image;
- commits by writing and fsyncing a temporary file, atomically replacing the state file, then fsyncing the containing directory;
- returns the original exact signed receipt after reconstruction/restart for a repeated operation ID and identical request;
- rejects reuse of an operation ID with different request bytes;
- persists conflict receipts, so a previously denied operation cannot become allowed merely because the head later changes;
- serializes witness revocation and release-decision append under the same cross-process lock.

Focused tests cover restart recovery, durable idempotency, different-request key reuse, revocation-first denial, release-first ordering, and two separate processes racing with different operation IDs.

**Boundary:** this is not a production anchor. The lock and state file are on one host and share one filesystem trust boundary; the private key is supplied by the test/operator and is not protected by HSM custody. The simplified witness registry is not a signed policy-verification subsystem. There is no authenticated network transport, writer identity, independent administrator, backup/restore protocol, consensus, HA, or evaluator-key release. It must not be treated as an authoritative remote anchor. SQLite is not used as the authority.


## P2 signed-policy enforcement at the service boundary

The durable reference service now accepts witness-registry changes only as root-signed trust-policy documents. It uses the existing P1 `verify_trust_policy` verifier rather than implementing a second signature or canonicalization protocol.

Service configuration must provide a policy-root public key and an independently pinned SHA-256 fingerprint. A policy installation verifies the exact policy bytes, signature, root fingerprint, schema, generation, sequence, witness uniqueness, and ACTIVE/REVOKED entries. Under the same cross-process transaction lock used by release decisions, the service rechecks the root-key pin, enforces a contiguous policy sequence (and at most one generation advance), updates the policy bundle and active-witness projection, and advances the anchor head.

On every state load, the persisted policy signature and root pin are reverified; the stored active-witness projection must exactly equal the ACTIVE entries in that signed policy. Direct unsigned `set_witness` and `revoke_witness` mutations are rejected. Policy installation and release-decision append share one serialization lock, so their durable order defines whether revocation or release wins.

This remains an experimental single-host reference implementation. It does not provide authenticated network writers, independent root-key custody, HSM/KMS protection, distributed consensus, high availability, backup/restore, or production trust-root administration.
