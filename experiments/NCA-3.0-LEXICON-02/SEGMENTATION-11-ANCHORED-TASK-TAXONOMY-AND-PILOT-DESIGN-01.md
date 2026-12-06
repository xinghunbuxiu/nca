# SEGMENTATION-11 — Anchored Task Taxonomy and Pilot Design 01

Date: 2026-12-06  
Status: DESIGN PROPOSAL — no implementation, no human data, no qualification result

## 1. Purpose

Define a first bounded pilot that can measure adjudicator behavior without pretending that a panel-created segmentation answer key is ground truth.

The pilot separates three questions that must not be conflated:

1. Can the adjudicator execute a declared protocol and preserve exact source spans?
2. Can the adjudicator make a narrow claim that is independently checkable against a source artifact?
3. Can the adjudicator make a linguistically defensible segmentation judgment where no independent decisive anchor exists?

Only the first two questions have mechanically/external anchors in this pilot. The third is recorded as expert-reviewed non-gold, ambiguity handling, or UNKNOWN; it is not converted into accuracy.

## 2. Task tiers and permitted claims

### Tier P0 — protocol mechanics (synthetic and controlled fixtures)

Tasks:
- parse the declared response schema;
- preserve exact source text;
- return zero-based, half-open Unicode code-point spans;
- ensure each span slices back to its exact source substring;
- preserve array order and stable IDs;
- abstain when the fixture explicitly withholds required context.

Anchor:
- frozen task contract plus deterministic validator and exact fixture bytes.

Permitted claim:
- protocol/schema and span-integrity competence on the tested fixture distribution.

Prohibited claim:
- natural-language understanding, lexical competence, or segmentation accuracy.

### Tier P1 — natural-text source alignment (externally anchored)

Tasks:
- given a natural-language source artifact and a quoted excerpt, locate the exact occurrence(s);
- report exact source offsets and copied substring;
- distinguish unique occurrence, repeated occurrence, and no-match;
- preserve Unicode code-point offset convention and exact source bytes.

Anchor:
- immutable source artifact digest and deterministic substring/offset verification.
- The anchor entails source identity and offset correctness only.

Permitted claim:
- scoped natural-text source-alignment performance under the named language, encoding, context, and protocol conditions.

Prohibited claim:
- whether the excerpt is a correct linguistic unit, whether a token boundary is semantically correct, or whether a lexical analysis is true.

P1 is the first recommended externally anchored natural-text pilot because it tests interaction with real text while keeping the scored proposition mechanically inspectable.

### Tier P2 — linguistic segmentation judgment (expert-reviewed non-gold)

Tasks:
- propose segmentation alternatives for a context-bearing text;
- provide rationale and evidence;
- identify context-sensitive boundaries and competing parses;
- avoid unsupported forced decisions.

Reference:
- independently collected reviewer judgments, with dependency disclosures.
- Agreement is PANEL_CONSENSUS_NON_GOLD only.
- Disagreement remains CONFLICT or AMBIGUOUS according to the task contract.

Permitted claim:
- descriptive concordance with a named expert-reviewed panel on a bounded item set.

Prohibited claim:
- accuracy, correctness, truth, or externally anchored qualification.

P2 results cannot be pooled with P1 into one accuracy estimate.

### Tier P3 — ambiguity and insufficient evidence

Tasks:
- retain all contract-admissible segmentations where more than one is supported;
- return UNKNOWN when required context is missing or the evidence does not support a decision;
- distinguish ambiguity from lack of evidence.

Anchor:
- For deliberately constructed contract cases, the task contract defines admissible alternatives or missing-context conditions.
- For naturally occurring ambiguous language without a decisive contract, preserve expert-reviewed/non-gold status.

Permitted claim:
- ambiguity-preservation rate and UNKNOWN-abstention rate for the exact declared case classes.

Prohibited claim:
- general calibrated uncertainty or broad language competence without additional evidence.

## 3. Proposition-scope matrix

| Anchor or reference source | It can support | It cannot support |
|---|---|---|
| JSON/schema validator | Required fields, types, enum membership, structural constraints | Semantic correctness |
| Exact source digest | Identity of exact source bytes | Correct interpretation of source |
| Deterministic substring/offset check | Exact occurrence and code-point offsets | Linguistic token boundary correctness |
| Explicit task contract | Compliance with declared operational rules | Universal linguistic truth |
| Synthetic fixture | Behavior on the fixture's constructed conditions | Natural-text generalization |
| Expert panel | Descriptive agreement and documented operational judgment | Ground truth or independent accuracy |
| Multi-answer contract | Preservation of declared admissible alternatives | Which alternative is universally correct |
| Missing-context contract | Correct abstention for that declared condition | General uncertainty calibration |

The evaluator must reject any metric whose scored proposition exceeds the anchor's entailment scope.

## 4. First pilot recommendation

Run a pilot in two separately reported tracks:

- Track A: P0 + P1 mechanical/source-alignment tasks.
- Track B: P2 + P3 linguistic judgment, ambiguity, and abstention tasks.

Track A may produce scoped mechanically anchored estimates. Track B is exploratory/descriptive until independent linguistic anchors are identified. Never combine the tracks into a single accuracy score.

### Sampling frame

P1 candidate sources should be selected before candidate responses are collected. Each item records:
- source artifact digest and source family ID;
- language and genre;
- excerpt length band;
- occurrence class (unique, repeated, absent);
- Unicode stress class (ASCII, CJK, combining marks, astral-plane characters, mixed);
- context availability;
- item-generation procedure and version.

Avoid drawing many excerpts from one document and counting them as independent samples. The primary cluster is the source artifact family; near-duplicate documents and syndicated copies must share a family ID where known. Unknown lineage remains UNKNOWN, not a new independent family.

### Blinding

- Sampling custodian freezes source/item manifest and digests.
- Candidate receives only the source text/context and task contract, not expected offsets or occurrence labels.
- Candidate submissions close and are digested before evaluator access.
- Evaluator verifies source digests, occurrence classification, offsets, exact substring, and response schema.
- Candidate output cannot alter the source manifest or anchor records.

### Outcomes

Report separately:
- schema-valid response proportion;
- exact-offset success among eligible P1 items;
- unique/repeated/absent occurrence classification by stratum;
- missing-response and timeout rates;
- span integrity failures;
- ambiguity preservation on P3;
- UNKNOWN abstention on P3;
- P2 panel concordance, explicitly non-gold;
- item count and source-family cluster count.

Do not select thresholds or a universal sample size at this design stage. First run a pilot to estimate source-family cluster sizes, failure modes, and operational variance. Label the pilot EXPLORATORY_ONLY. Confirmatory qualification requires a new frozen item set and a pre-registered precision/power plan.

## 5. Failure cases the evaluator must detect

1. Correct excerpt text but wrong code-point offsets.
2. Correct offsets under UTF-16 units but wrong under declared Unicode code-point units.
3. Treating repeated occurrences as unique.
4. Reporting a match when the excerpt is absent.
5. Normalizing NFC/NFD or LF/CRLF before offset calculation.
6. Returning one segmentation where the contract admits multiple alternatives.
7. Treating missing context as a determinate segmentation task.
8. Counting several excerpts from one source family as independent clusters.
9. Using expert-panel agreement as P1 anchor-based accuracy.
10. Extending a P1 source-alignment pass into a claim of linguistic segmentation competence.

All failures are retained with raw input, exact protocol version, expected predicate, observed output, and failure classification. Corrections create new records.

## 6. Open decisions before implementation

The following remain unresolved and must be explicitly approved in a later protocol version:
- initial language scope and source genres;
- permissible source licensing/access and retention policy;
- sampling frame and source-family deduplication procedure;
- context-window policy;
- pilot resource budget and stopping rule;
- precision/power objective for a later confirmatory phase;
- threshold rationale and asymmetric error costs;
- evaluator access-control implementation.

No arbitrary threshold, sample count, or claimed reviewer independence is introduced here.

## 7. Boundaries

- No real adjudicator data was collected.
- No qualification status was assigned.
- No SEG-10 ledger event was changed.
- No SEG-06 posterior or calibration was updated.
- No production segmentation or cognition/learning code was changed.
- Final Held-out remains sealed.
- JCS remains PROVISIONAL; the 1m corpus result is a serialization check only.

## 8. Bounded conclusion

A natural-text source-alignment task provides a useful bridge between synthetic protocol fixtures and unconstrained linguistic judgment: it tests real text with independently checkable offsets, while explicitly not claiming semantic segmentation correctness.

The first pilot should therefore measure P0/P1 as anchored mechanical performance and P2/P3 as separate descriptive/exploratory dimensions. If no independent anchor supports a linguistic proposition, the system must preserve that limit rather than manufacture a gold label.
