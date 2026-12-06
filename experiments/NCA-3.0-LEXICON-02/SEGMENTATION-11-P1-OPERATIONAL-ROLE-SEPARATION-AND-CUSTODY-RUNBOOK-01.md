# SEGMENTATION-11 P1 operational role separation and custody runbook — 01

Status: OPERATIONAL REQUIREMENTS; NOT YET EXECUTED. This document does not claim that the current local prototype enforces these roles.

## 1. Required identities

A real pilot must assign distinct, named human identities before any candidate sees a task package.

| Role | May access | Must not access before freeze |
|---|---|---|
| Package and answer-key custodian | Source manifest, candidate package, answer key, package-generation procedure | Raw candidate submissions or candidate identity mapping |
| Intake custodian | Candidate package digest, submission intake endpoint/store, raw submissions, receipts | Answer key, evaluator scoring output |
| Candidate | Candidate-visible package and own submission receipt | Answer key, other candidates' submissions, evaluator reports before release |
| Evaluator | Frozen manifest, frozen submissions, answer key after authorized unseal | Candidate identity mapping until scoring is complete, unless identity is essential to scoring |
| Independent witness (recommended) | Freeze manifest digest, event-chain head, custody attestations | Answer key and candidate responses unless separately authorized |

Minimum separation: candidate, intake custodian, and evaluator must be different people; answer-key custody must be separate from intake custody. The evaluator must not be the candidate. For confirmatory work, use an independent witness who retains freeze evidence outside the intake host. If staffing cannot satisfy these constraints, classify the activity as an internal engineering rehearsal, not a blinded pilot.

## 2. Separation of duties and access timing

### Before candidate release
1. Package/key custodian freezes the source manifest, generation version, candidate package, answer key, and their digests.
2. Candidate package is copied to candidate-readable storage. Answer key is stored outside the public repository and outside candidate-readable storage.
3. A second person verifies the candidate package contains no answer fields and records the package digest.
4. Intake custodian opens a unique run and verifies the package digest. Candidate identity mapping, if needed, is stored separately from submission IDs.

### During intake
1. Candidate receives only the candidate package and submission schema.
2. Intake custodian receives raw submission bytes and stores them with receipt; no scoring or answer-key access occurs.
3. Candidate identity is not embedded in the evaluator-facing submission envelope. Any mapping is held by a separate custodian.
4. Intake custodian records every accepted or rejected attempt. Rejected/partial attempts are preserved with their reason; no silent deletion or replacement.

### Freeze
1. Intake is stopped at the agreed deadline by the custodian.
2. The run is frozen. The frozen manifest binds package digest, submission IDs, raw submission digests, receipt digests, and event-chain position.
3. Intake custodian exports the exact manifest bytes, event ledger, and final event-chain head to an independent witness or separately controlled storage.
4. Witness confirms the exported digests and records the transfer receipt. This external copy is essential because a local hash chain alone cannot prevent an administrator from rewriting the entire chain.

### Evaluation and unseal
1. Only after freeze evidence is retained does the evaluator receive the answer key and frozen submission package.
2. Evaluator verifies the package digest, frozen-manifest digest, receipt/submission digests, and event-chain head against the witness copy.
3. Evaluator scores with a pinned evaluator version and emits a new immutable report bound to all input digests.
4. Candidate identity mapping remains sealed until scoring is complete and the evaluator report is committed.
5. Any correction uses a new report/event; no prior artifact is overwritten.

## 3. Storage boundaries

- Public Git repository: source code, schemas, synthetic fixtures, protocol documentation, and non-secret reproducibility metadata only.
- Candidate distribution: candidate-visible package only.
- Intake storage: raw submissions, receipts, rejection records, and run event ledger; no answer key.
- Key custody storage: answer key and source-generation provenance; no candidate submissions.
- Evaluator workspace: receives the exact frozen input set and answer key only after unseal.
- Witness storage: externally retained manifest bytes, event-chain head, and custody transfer receipts.

Do not commit answer keys, identity mappings, private source text, or real candidate submissions to the public repository. A digest does not conceal low-entropy content and is not proof of authorship or authenticity.

## 4. Access-control evidence required before a real pilot

Record and verify all of the following:
- distinct account identities and role assignments;
- separate storage locations and access-control lists;
- who can read, write, export, and delete each location;
- MFA and account recovery policy for custody accounts;
- audit-log retention and who can administer those logs;
- encrypted transfer method and key-rotation/revocation procedure;
- independent witness and exact retained evidence;
- candidate identity mapping custodian and release condition;
- incident procedure for accidental key exposure, submission disclosure, or integrity mismatch.

If any answer-key exposure occurs before freeze, mark the run BLINDING_COMPROMISED. Do not repair or relabel it as blinded; preserve it as a compromised run and create a new run with a new package/run ID if appropriate.

## 5. Current implementation gap

The repository prototype does not create accounts, enforce ACLs, isolate machines, authenticate roles, encrypt key material, create secure timestamps, or provide WORM storage. CLI labels and operator-supplied evaluator identity are not authentication. A single operator with filesystem/repository access can bypass the intended separation. Concurrent intake/freeze is also not protected by an inter-process lock. These limitations prevent this prototype from being used as a real blinded human pilot without independent operational controls.

## 6. Pilot authorization gate

A real-text/human pilot remains BLOCKED until:
1. rights and privacy review is complete;
2. source sampling and corpus manifest are frozen;
3. four distinct identities (candidate, intake custodian, key custodian, evaluator) are assigned and access tested;
4. an independent witness has a separate evidence-retention location;
5. candidate package and answer key are confirmed separated;
6. freeze/unseal rehearsal succeeds with mutation and unauthorized-access attempts;
7. sample size, precision/power, stopping rules, and any threshold rationale are preregistered.

No threshold, qualification assignment, natural-language accuracy claim, or Final Held-out access is authorized by this runbook.
