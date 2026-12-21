# SEGMENTATION-11 — Candidate Generator Feasibility Report 01

Date: 2026-12-21
Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
Audited HEAD: `8e4f9004ba0156816682c3f9eb599b36490b513e`
Status: METHOD AUDIT COMPLETE / REAL P2 A-B GENERATION NOT READY

## 1. Decision

Do not prepare or submit a P2 blind A/B panel from the current SEGMENTATION-01/02/03 artifacts.

The repository contains multiple implementations, but they do not yet constitute two sufficiently distinct, input-compatible, source-provenanced candidate generators for the SEGMENTATION-11 pair contract. SEGMENTATION-01 and SEGMENTATION-03 are close variants in the same raw-substring/context-diversity heuristic family. SEGMENTATION-02 reuses SEGMENTATION-01 candidate induction and changes only downstream interval selection and a count-based abstention rule; its own validation report is negative/inconclusive. Treating these as independent A/B generators would overstate methodological separation.

No real natural-source P2 corpus, rights-reviewed item set, or human review outcomes are established by this audit.

## 2. Implementation comparison

### SEGMENTATION-01

Implementation: `nca/segmentation01_candidate_discovery.py`

- Learner input: training and held-out `PublicDataset` records (opaque observation ID + raw text).
- Enumerates raw substrings over a configurable length range (default 1–5 code points).
- Filters by total occurrences, distinct observations, and left/right context diversity.
- Ranking score combines distinct-observation support, minimum left/right diversity, left/right context entropy, and occurrence count.
- Projects selected candidates into held-out text and preserves overlapping spans.
- The output contains both a candidate inventory and per-observation span predictions.

Interpretation: a statistical substring candidate discovery method. It is not a semantic model, tokenizer, or natural-language segmentation system.

### SEGMENTATION-02

Implementation: `nca/segmentation02_candidate_discovery.py`

- Calls SEGMENTATION-01's `discover_expression_candidates()` with the same induction family and fixed 1–5 code-point window.
- Adds a weighted interval scheduling selector to force a non-overlapping subset of candidate spans.
- Adds a separate abstention threshold based on the number of selected multi-codepoint spans.

Existing validation result: NEGATIVE / INCONCLUSIVE. Exact-span F1 fell from 0.561 (SEGMENTATION-01) to 0.364; recall fell to 0.500. The count threshold recovered both UNKNOWN cases only while falsely rejecting multiple known cases. The report explicitly rejects this as an improvement.

Interpretation: SEGMENTATION-02 is a downstream projection/abstention hypothesis over SEGMENTATION-01 candidate induction, not an independent candidate-generation baseline. It must not be relabeled as a second generator.

### SEGMENTATION-03

Implementation: `nca/segmentation03_candidate_proposer.py`

- Accepts a mapping of opaque observation IDs to raw text.
- Enumerates raw substrings and records occurrence-level evidence.
- Filters by occurrence count, distinct observation count, and left/right context diversity.
- Ranks using distinct-observation support × minimum context diversity plus a small occurrence-count term.
- Emits a candidate inventory with stable candidate IDs, occurrence offsets, and evidence IDs.
- Preserves overlapping/contained candidate hypotheses instead of choosing one non-overlapping segmentation.

Interpretation: a better evidence-preserving proposal interface, but its induction statistics remain closely related to SEGMENTATION-01. The score omits SEGMENTATION-01's entropy term and uses a different ranking formula; that alone is not enough to claim a robustly independent method family.

## 3. Compatibility and pairing issue

The SEGMENTATION-11 intake/panel contract expects each pair to contain:
- one immutable source item and exact context;
- candidate A and candidate B as text spans within that same source item;
- identical source/context input for both generator runs;
- generator revision, configuration digest, input manifest digest, and output digest.

The existing algorithms produce inventories and/or sets of spans, not one naturally paired A/B text candidate per source item. A mapping layer would have to define a pre-registered occurrence-level proposal policy (including what happens when one generator abstains, emits multiple overlapping hypotheses, or proposes no span). Selecting the top span after inspecting outputs or reviewer judgments would introduce an unregistered decision layer and could erase the central ambiguity-preservation property of SEGMENTATION-03.

Do not silently coerce an inventory into a single candidate string. Do not use an empty string or a hand-written replacement as a substitute for a documented abstention representation; the current intake schema requires each candidate to be an exact source substring.

## 4. Candidate method disposition

| Method | Candidate induction | Additional decision layer | A/B readiness |
|---|---|---|---|
| SEGMENTATION-01 | Raw substring + occurrence/context diversity + entropy ranking | Projects all selected overlapping spans | Not yet; synthetic fixture lineage and output-to-pair policy missing |
| SEGMENTATION-02 | Reuses SEGMENTATION-01 induction | Weighted non-overlap + count abstention | No; not independent and validation is negative/inconclusive |
| SEGMENTATION-03 | Raw substring + occurrence/context diversity ranking | Evidence-rich inventory; preserves overlaps | Not yet; close heuristic family to SEGMENTATION-01 and no pair adapter contract |

## 5. Required next work before any panel

1. Define a common public input schema for both generators: exact raw source text, stable opaque observation IDs, and explicitly separated training/target roles. Both runs must consume the same input manifest digest.
2. Freeze a candidate-output contract that retains a set of span hypotheses per source item, evidence offsets, and explicit no-proposal/ambiguity states. The adapter must not silently select one span.
3. Select a genuinely distinct second baseline, preferably a simple frequency-only or longest-match method already present in `nca/segmentation01_baselines.py`, rather than presenting SEGMENTATION-01 and SEGMENTATION-03 as independent algorithm families. Freeze all baseline parameters before validation.
4. Keep the NCA SEGMENTATION-03 evidence-preserving proposer as a separate candidate method under test; compare it against the frozen simple baseline on the same source material, while preserving multiple hypotheses.
5. Add deterministic adapter tests for identical input digests, code/config revision separation, exact source substring offsets, overlapping hypotheses, no-proposal handling, and output digest reproducibility.
6. Only use natural-source P2 items after source rights, source-family lineage, exact context, acquisition metadata, and retention/processing scope have been reviewed and frozen.
7. Only after the above gates pass, construct the SEGMENTATION-11 blind panel. Keep two independent primary reviewers and a distinct third reviewer; preserve AMBIGUOUS/UNKNOWN; panel agreement remains descriptive, not reference truth.

## 6. Guardrails

- Existing synthetic fixtures remain development/diagnostic material and are not P2 natural-source evidence.
- SEGMENTATION-02's negative result remains immutable; do not tune it against final-heldout.
- Do not infer linguistic correctness from candidate frequency, rank, or UNIT decision rate.
- Do not declare a winner or compute accuracy from a non-gold blind panel.
- Do not change SEGMENTATION-06 reliability parameters, SEGMENTATION-10 ledger semantics, or Final Held-out.
- No panel was prepared, no human reviewer was contacted, and no natural-source A/B candidate result was generated in this report.
