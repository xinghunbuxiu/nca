# SEGMENTATION-11 — Candidate Input Readiness Audit 01

Date: 2026-12-21  
Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`  
Audited HEAD: `c5e132ad58141481e565c315bff871c99ff57cb5`  
Status: BLOCKED ON ELIGIBLE P2 SOURCE MATERIAL — no real A/B panel prepared

## 1. Decision

Do not run the paired blind A/B panel yet. The repository contains the comparison protocol and synthetic protocol tests, but the audited tree does not contain a frozen, rights-cleared, naturally sourced SEG-11 P2 item set or candidate A/B outputs with provenance. Generating sample pairs merely to exercise the panel would produce synthetic protocol evidence, not a research result.

The next valid transition is source-material intake, followed by candidate generation from two explicitly identified methods/configurations, then blind review. No candidate winner or accuracy claim is authorized by the current evidence.

## 2. Scope separation

SEG-11 has distinct task tiers and their claims must not be mixed:

- P0: synthetic protocol mechanics and exact span integrity.
- P1: natural-text source alignment, mechanically anchored by exact source bytes and deterministic substring offsets. It does not judge linguistic unit boundaries.
- P2: linguistic segmentation judgment, expert-reviewed non-gold. Panel agreement is descriptive only.
- P3: ambiguity and insufficient-evidence handling; retain multiple admissible parses or UNKNOWN.

The paired A/B implementation in `experiments/segmentation11_candidate_comparison.py` uses UNIT / NOT_UNIT / AMBIGUOUS / UNKNOWN reviewer decisions. It is a P2-style linguistic judgment comparison, not the P1 source-alignment evaluator. P1's nine fixtures from `experiments/generate_segmentation11_p1_fixtures.py` are explicitly synthetic and cannot be promoted into P2 natural-language evidence.

## 3. Repository inventory findings

Verified at the audited HEAD:

1. `experiments/segmentation11_candidate_comparison.py` accepts caller-supplied pairs; it does not implement a candidate generator.
2. `docs/SEG11_PAIRED_BLIND_AB_PROTOCOL.md` defines the blind paired review and correctly prohibits accuracy/winner claims without independent reference truth.
3. `experiments/generate_segmentation11_p1_fixtures.py` generates nine deterministic synthetic source-alignment cases and labels them `SYNTHETIC_FIXTURE`.
4. SEGMENTATION-01/02/03 fixture and runner implementations use generated controlled/synthetic corpora; the SEGMENTATION-01 baseline runner explicitly says it is not natural Chinese segmentation.
5. `data/` contains NCA 1.5 corpora and a starter lexicon, but the audited files do not establish that these are an eligible, frozen SEG-11 P2 corpus with source-family lineage, rights evidence, sampling manifest, and reviewer-ready context.
6. `experiments/results/` contains NCA 1.4/1.5 outputs; no real SEG-11 P2 A/B candidate submissions or human review results were found in the audited experiment inventory.
7. The P1 sampling proposal remains proposal-only and explicitly records that no corpus was acquired and no human evaluation data exists.

This is a bounded repository inventory finding, not a claim that no suitable material exists outside the repository.

## 4. Minimum intake gate before panel preparation

Every P2 source item must have, outside the reviewer-facing packet:

- stable source artifact ID and exact source-byte SHA-256;
- origin/title/creator metadata and acquisition timestamp;
- license or explicit permission evidence and permitted processing/retention/publication scope;
- source-family ID and lineage status, including UNKNOWN where unresolved;
- exact immutable context text and its digest;
- language/genre/context metadata and inclusion rationale;
- candidate generator name/version/configuration and immutable A/B output digests;
- a record that both candidates were generated against the same exact context;
- explicit classification as natural source material or synthetic stress material.

Exclude private correspondence, restricted records, unclear-rights material, and any source whose retention or processing basis is unknown. A public URL alone is not license evidence.

The reviewer packet must continue to expose only opaque item ID, candidate text, and the declared context. Candidate identity, generator, pair ID, provenance details that reveal A/B, and expected answers remain evaluator-side.

## 5. Candidate-generation requirements

The A/B pair must be produced by two named, reproducible candidate-generation paths or two pre-registered configurations. Record the exact code revision, configuration digest, input digest, and output digest. Do not hand-author A/B candidates and describe them as algorithm outputs.

Do not tune either generator after observing reviewer judgments. If a candidate is corrected, create a new immutable candidate submission and a new panel run.

## 6. Interpretation and exclusions

- Panel agreement is `PANEL_AGREEMENT_NOT_REFERENCE`, not ground truth.
- Disagreement requires the distinct third reviewer under the existing protocol.
- Preserve AMBIGUOUS and UNKNOWN; do not majority-vote them away.
- A higher UNIT decision rate is not evidence of better segmentation.
- Do not calculate accuracy, precision, recall, or declare a winner from this P2 panel.
- Do not modify SEGMENTATION-06 reliability parameters, SEGMENTATION-10 ledger semantics, or Final Held-out.
- Do not use the P1 source-alignment fixtures as natural-text P2 evidence.

## 7. Next authorized work

1. Acquire or identify eligible natural source material and complete the provenance/rights manifest.
2. Freeze a small exploratory P2 item set by source family before generating candidates.
3. Run two existing, named candidate-generation methods/configurations on the exact same inputs; if no two reproducible methods exist, implement and validate the second method before panel preparation.
4. Validate pair completeness, context identity, provenance, and output digests.
5. Only then call `prepare_candidate_comparison()` and arrange two genuinely independent primary reviewers plus a distinct third reviewer.

Until steps 1–4 are complete, the panel remains unprepared and no human evaluation result exists.
