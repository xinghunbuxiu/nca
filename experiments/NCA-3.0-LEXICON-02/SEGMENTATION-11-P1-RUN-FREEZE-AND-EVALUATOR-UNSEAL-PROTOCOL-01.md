# SEGMENTATION-11 P1 run freeze and evaluator-unseal protocol — implementation note

Status: IMPLEMENTED AS A LOCAL-FILESYSTEM PROTOTYPE; NOT A SECURE CUSTODY SERVICE.

## Lifecycle

1. Open a unique run ID bound to one candidate-package SHA-256.
2. Store submissions in a run-dedicated intake directory. The CLI requires the opened run directory (`--run-dir`); it rejects package mismatch and rejects new submissions after a freeze event. The Python function retains an optional argument for isolated legacy unit fixtures, but the supported CLI cannot omit the run binding.
3. Freeze scans every immediate entry in the run's dedicated intake directory and refuses to proceed if any entry is a symlink, non-directory, partial submission, mismatched folder/receipt ID, wrong package, or receipt/submission digest mismatch. It verifies each raw submission against its receipt. It writes a frozen manifest containing the run ID, package digest, submission IDs, raw submission digests, exact receipt-file digests, byte lengths, and close-event sequence.
4. Transfer the frozen audit archive to an independent witness. The witness-side verifier validates it and signs a receipt with a witness-controlled RSA key. Intake-side verification checks the detached signature, public-key fingerprint, archive digest/length, run ID, frozen-manifest digest, and event-chain head.
5. Under the run lifecycle lock, the gate appends WITNESS_RECEIPT_VERIFIED, binding archive, receipt, detached-signature, public-key fingerprint, frozen-manifest, verifier ID/source digest, and frozen event-chain head.
6. Strict evaluator unseal accepts only OPENED→FROZEN→WITNESS_RECEIPT_VERIFIED, then appends EVALUATOR_UNSEALED after rechecking the frozen manifest and submission/receipt bytes. The old OPENED→FROZEN→UNSEALED path remains only in an explicitly named legacy helper for historical synthetic tests.

## CLI sketch

- Open: `python experiments/segmentation11_p1_run_lifecycle.py open --run-id pilot-001 --package-sha256 <digest> --root <run-root>`
- Intake: invoke `experiments/segmentation11_p1_intake.py` with required `--run-dir <run-root>/pilot-001` and a run-dedicated `--store`.
- Freeze: `python experiments/segmentation11_p1_run_lifecycle.py freeze --run-id pilot-001 --package-sha256 <digest> --intake-store <run-intake> --root <run-root>`
- Export the audit archive after freeze with segmentation11_p1_audit_export.py.
- Obtain the signed witness receipt out of band using the witness procedure below.
- Strict unseal (verifies and records the witness event before evaluator unseal): `python experiments/segmentation11_p1_run_lifecycle.py unseal --run-id pilot-001 --manifest-sha256 <manifest-digest> --evaluator-identity <operator-asserted-id> --intake-store <same-run-intake> --root <run-root> --archive <audit.zip> --witness-receipt <receipt.json> --witness-signature <receipt.sig> --witness-public-key <trusted-public-key.pem>`

The evaluator identity is an operator assertion, not authenticated identity. The answer key is not read by this module; it must remain in out-of-band evaluator-controlled storage.

## Append-only and failure behavior

Existing event files, manifests, receipts, and submissions are never intentionally overwritten. Duplicate run IDs, submission IDs, freeze events, and unseal events fail closed. A partial artifact after an I/O failure is preserved for forensic inspection; recovery requires a new run or an explicit later correction record, not silent cleanup.

## Explicit limits

- Use one dedicated intake directory per run; the freeze operation treats every receipt beneath that directory as belonging to that run.
- This prototype assumes a single serialized writer. It does not provide an atomic cross-process lock between intake and freeze; concurrent intake/freeze races are not solved.
- Hash chaining detects accidental or unauthorized edits only relative to a retained trusted copy of the chain head. It does not authenticate the writer or prevent an attacker with filesystem/repository control from rewriting the entire chain.
- Local filesystem permissions are best-effort, not enforced candidate/custodian/evaluator separation. Separate OS accounts, machines, or independent custodians are still operational requirements.
- Host timestamps are not independently attested. No WORM storage, remote trusted timestamp, identity proof, digital signature, secure audit service, or distributed consensus is implemented.
- A digest is not encryption, secrecy, authenticity, or proof of independent custody.

## Tests

Adversarial tests cover intake after freeze, duplicate freeze, unseal before freeze, post-freeze submission/receipt/manifest mutation, wrong package binding, duplicate submission ID, incomplete intake directories, directory/receipt ID mismatch, unknown lifecycle transitions, and event-chain tampering. CI runs this test module in the Python job.

Scope remains nine synthetic fixtures only. No real corpus, human candidate, qualification assignment, threshold, SEG-10/SEG-06 mutation, production cognition/learning change, or Final Held-out access.


## Frozen-run audit export (implementation; exact-head CI validated)

After freeze and before evaluator unseal, create a transportable audit bundle:

```bash
python experiments/segmentation11_p1_audit_export.py export \\
  --run-dir /secure/run-root/<RUN_ID> \\
  --intake-store /secure/intake/<RUN_ID> \\
  --output /secure/exports/<RUN_ID>-audit.zip
python experiments/segmentation11_p1_audit_export.py verify \\
  --archive /secure/exports/<RUN_ID>-audit.zip
sha256sum /secure/exports/<RUN_ID>-audit.zip
```

The bundle contains exact frozen-manifest and event-ledger bytes plus each frozen raw submission and intake receipt. Its inventory records each entry path, byte length, and SHA-256. The verifier checks ZIP path/type safety, duplicate names, exact inventory membership, entry digests, the event hash chain, manifest canonical digest, freeze-event binding, and submission/receipt bindings. Export accepts only the lifecycle state OPENED→FROZEN; perform it before unseal.

The bundle intentionally excludes the evaluator answer key, candidate identity mapping, evaluator identity, and private source metadata. Preserve the resulting archive SHA-256 and event-chain head with an independent witness outside the Intake host. The inventory is not signed; hashes are not authenticity, secrecy, trusted time, or WORM storage. A compromised host can fabricate a self-consistent bundle before export. This mechanism is an offline integrity/transport aid, not a secure custody boundary.


## Independent witness receipt (signed; prototype implementation)

The witness must receive the audit ZIP on a machine/account independent of the Intake host. The witness first runs the offline archive verifier, then signs a receipt with a witness-controlled RSA private key. The private key must never be stored in this repository, the candidate package, or the Intake host.

One-time key setup on the witness machine (protect and back up the private key under the witness organization's key-management policy):

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out witness-private.pem
chmod 600 witness-private.pem
openssl pkey -in witness-private.pem -pubout -out witness-public.pem
```

Receive the ZIP and verify it before signing:

```bash
python experiments/segmentation11_p1_audit_export.py verify --archive RUN-audit.zip
python experiments/segmentation11_p1_witness_receipt.py create \
  --archive RUN-audit.zip \
  --witness-identity "witness-organization-or-role" \
  --custody-reference "offline-vault:case-reference" \
  --private-key witness-private.pem \
  --receipt RUN-witness-receipt.json \
  --signature RUN-witness-receipt.sig
```

A verifier with the independently trusted public key checks the signature and all archive bindings:

```bash
python experiments/segmentation11_p1_witness_receipt.py verify \
  --archive RUN-audit.zip \
  --receipt RUN-witness-receipt.json \
  --signature RUN-witness-receipt.sig \
  --public-key witness-public.pem
```

Preserve the ZIP, receipt, detached signature, and public-key fingerprint in separate custody locations. Establish the public-key fingerprint through an authenticated channel independent of the archive; otherwise an attacker could substitute both key and signature. The signature authenticates that the holder of the corresponding private key signed the receipt; the human/organization identity is only as trustworthy as the external key-to-identity binding and operational separation.

The receipt binds run ID, archive byte length and SHA-256, frozen-manifest digest, event-chain head, witness identity label, public-key fingerprint, custody reference, and a host-reported UTC time. The timestamp is explicitly not a trusted timestamp. A custody reference is an operator-supplied locator, not proof that the referenced medium/vault exists or is immutable. This prototype does not implement key revocation, HSM integration, trusted timestamping, remote storage, WORM, or witness identity provisioning. OpenSSL CLI is required. The private key must remain outside all candidate and Intake access domains.


The witness verifier also enforces exact RSA signature byte length derived from the supplied public-key modulus before invoking OpenSSL. This rejects trailing bytes even where OpenSSL's digest-verification command accepts them. The witness receipt tests cover malformed signature length, wrong public key, archive substitution, receipt mutation, output-path collision, symlink output protection, and a valid signed round trip. Exact-head CI #47650377083 passed both Python and Node jobs; seven witness-specific tests passed. Earlier failing CI runs are preserved in the development log.

### Independent witness verifier

The witness utility does not call the exporter-side verifier. Its own verify_witness_archive() parser independently checks ZIP path/type safety, inventory hashes and membership, frozen manifest digest, event-chain continuity, OPENED→FROZEN state, run/package/freeze bindings, raw submission envelopes, intake receipt digests, and exact expected archive paths. Receipt creation and receipt verification both invoke this witness-side implementation.

Exact-head CI #47650807940 passed both Python and Node jobs; the independent witness test module passed 9/9, including cross-checking the exporter result and rejecting an unexpected path even when that path is added consistently to the inventory. The initial missing-ID-regex failure is retained in the development log.

This is code-path independence, not independent authorship or organizational separation. The witness should separately review or maintain its verifier and retain its source/build digest with the signed receipt. The same repository and protocol design can still contain common-mode assumptions.
### Witness verifier version binding

Each signed witness receipt records a stable verifier ID and the SHA-256 of the exact witness verifier source file used to create it. Verification checks that the recorded digest is well-formed and returns both the recorded digest and the currently running verifier digest, plus a match indicator. A mismatch does not invalidate an otherwise valid historical signature: it signals that the verifier version differs and the historical source/build should be retrieved and reviewed when exact reproduction is required.

This source digest is a traceability field signed into the receipt, not a software supply-chain attestation. The witness should preserve the exact verifier source/build and establish its provenance independently. The current verifier is still in the same research repository, so the witness should not treat repository presence alone as proof of trusted authorship.

## Mandatory witness gate

The supported `unseal` CLI now requires the frozen audit archive, signed witness receipt, detached signature, and trusted public key. It calls `record_witness_receipt()` before unseal. The gate acquires the run lifecycle lock, requires OPENED→FROZEN, independently verifies the audit archive and signed receipt, and checks run ID, frozen-manifest digest, and event-chain head against the local run. It appends `WITNESS_RECEIPT_VERIFIED` with SHA-256 bindings for archive, receipt, signature, public-key fingerprint, verifier ID/source digest, manifest, and frozen event-chain head. Strict unseal accepts only the witnessed transition and binds it to the requested manifest digest.

The old unwitnessed function remains as `unseal_for_evaluator_legacy()` for historical synthetic tests only; it is not exposed by the CLI. This remains a local prototype: the hash-chained ledger is not authenticated against a privileged filesystem writer, and witness key/identity binding remains out-of-band. No hardened custody or real pilot is claimed.


## Adversarial re-verification at evaluator release

The strict evaluator-unseal API and CLI require the same archive, canonical signed receipt, detached signature, and trusted public key used to record the witness event. Under the lifecycle lock, strict unseal re-runs the independent archive verifier and RSA receipt verification immediately before appending EVALUATOR_UNSEALED. It then compares the current archive, receipt, and signature SHA-256 values with the WITNESS_RECEIPT_VERIFIED event; checks the verified run ID and frozen-manifest digest; and checks the trusted public-key fingerprint and event-chain head. Missing, symlinked, substituted, or modified artifacts block evaluator release.

The event ledger itself remains a local hash chain, not an authenticated append-only service. A party able to rewrite the run directory and recompute the event chain can forge a local witness event; this prototype cannot defend against a privileged writer on the same host. External witness key custody, independent storage, and authenticated operator identity remain trust assumptions. A genuine signed receipt must be independently retained outside the run host.


Strict unseal also compares the witness-event's signed identity, verifier ID/source digest, custody reference, timestamp-trust label, and public-key fingerprint against fields recovered from the verified signed receipt. A regression test alters the witness identity in the event and recomputes that event's local hash; strict unseal rejects the mismatch against the signed receipt. This does not make the event ledger tamper-proof: a privileged writer can still rewrite the complete ledger, but cannot use altered event metadata to contradict the signed receipt while the receipt remains independently verified.


## Independent public-key pin is mandatory for evaluator release

A valid RSA signature proves only that the receipt was signed by the private key corresponding to the supplied public key. It does not establish that the key belongs to an authorized witness. The mandatory witness-record and strict-unseal APIs now require an independently authenticated expected public-key SHA-256 fingerprint and compare it with the fingerprint derived from the supplied public key. The supported unseal CLI requires:

~~~bash
openssl pkey -pubin -in witness-public.pem -outform DER | sha256sum
python experiments/segmentation11_p1_run_lifecycle.py unseal \
  --run-id RUN_ID \
  --manifest-sha256 FROZEN_MANIFEST_SHA256 \
  --evaluator-identity evaluator-role \
  --intake-store /secure/intake/RUN_ID \
  --root /secure/run-root \
  --archive RUN-audit.zip \
  --witness-receipt RUN-witness-receipt.json \
  --witness-signature RUN-witness-receipt.sig \
  --witness-public-key witness-public.pem \
  --expected-witness-public-key-sha256 AUTHENTICATED_OUT_OF_BAND_FINGERPRINT
~~~

The fingerprint value must be obtained through a channel independent of the audit archive, receipt, signature, and supplied public-key file (for example, a separately authenticated witness organization key ceremony). A missing, malformed, or mismatching pin fails closed before the witness event is appended; strict unseal repeats the comparison immediately before evaluator release. The generic receipt verify command checks cryptographic validity and archive bindings, but does not by itself establish authorization unless the caller independently compares the returned fingerprint with its trusted pin.

Key rotation procedure for this prototype: provision a new witness key through the witness organization's authenticated key ceremony; independently distribute and verify its new DER SHA-256 fingerprint; explicitly use that new fingerprint for new runs; retain old public keys and fingerprints to verify historical receipts. Do not silently replace the old key file while continuing to use the old pin. If a key is suspected compromised, stop new releases using it and communicate revocation through the independent trust channel. The current prototype has no machine-enforced revocation registry, validity intervals, HSM, certificate path, or authenticated key-to-person identity directory; a caller that deliberately supplies a revoked key's old fingerprint can still authorize it. Historical signatures are not rewritten by rotation or revocation.

Exact-head validation: code/test commit c7e96cf96759f3f7a87aeaf0f5d7d09aa72b6a22, Push CI #47661532175; Python and Node jobs SUCCESS. Tests cover missing pin, wrong pin at witness-record time, and a changed pin at final unseal after a witness event has already been recorded.
