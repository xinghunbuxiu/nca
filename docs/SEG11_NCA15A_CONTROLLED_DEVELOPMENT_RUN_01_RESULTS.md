# SEGMENTATION-11 NCA-1.5a Controlled Development Run 01 — Results

Status: CORRECTED CONTROLLED DEVELOPMENT DIAGNOSTIC — NOT P2

Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`
Corrected runner commit: `74aa79f6fb250c7141d43a6333ebdbef9facd4f6`
JCS workflow: [50745685932](https://github.com/xinghunbuxiu/nca/actions/runs/50745685932)
Artifact: [seg11-nca15a-controlled-development-diagnostic](https://github.com/xinghunbuxiu/nca/actions/runs/50745685932/artifacts/17414144138)

## Input

- Corpus: `data/nca_1_5a_corpus.jsonl`
- Exact corpus SHA-256: `128b9c07348b87e1a212b452750eeb5538fa032f3a185dd9a42119eaddee926f`
- Training observations: 14
- Target observations: 6
- Input manifest SHA-256: `26cb784b5fbfb0875f2bc5e9993e95ecbc117bcfe260d6bb8ff898d07c221069`

## Corrected candidate hygiene

The initial run admitted punctuation-bearing candidates (for example `。` and `国。`) from Method A. That result was superseded. Both methods now apply the same Unicode lexical-surface eligibility rule, excluding whitespace and punctuation. The active rule is included in each method configuration and regression-tested.

## Corrected A/B inventory

| Target | Text | Method A | Method B | Inventory result |
|---|---|---|---|---|
| zh011 | 水是透明的。 | 是 | 是 | Exact match |
| zh012 | 巴黎不是德国。 | 是、国 | 是、国 | Exact match |
| zh015 | 有人说巴黎位于法国。 | 于、国 | 于、国 | Exact match |
| zh016 | 猫为什么需要水？ | 猫 | 猫 | Exact match |
| zh019 | 他把书放在桌上。 | No proposal | No proposal | Both abstain |
| zh020 | 她看到银行。 | No proposal | No proposal | Both abstain |

Totals:
- Method A: 6 spans across 4 targets; 2 no-proposal targets.
- Method B: 6 spans across 4 targets; 2 no-proposal targets.
- Exact inventory matches: 4 targets.
- Both-no-proposal: 2 targets.
- Partial/disjoint inventories: 0 targets.
- Total symmetric-difference spans: 0.

## Interpretation

On this small controlled corpus, the two distinct methods produced identical candidate inventories after punctuation was excluded. This is an observed equality of outputs on these six targets, not evidence that either inventory is linguistically correct or that the methods are equivalent in general.

The two no-proposal targets are meaningful abstention observations and must remain in subsequent analyses. The four matching targets contain only six single-code-point proposals in total. This corpus therefore has limited discriminatory power for testing overlap retention, longer-span discovery, and method-specific structural behavior. The separate adapter regression test exercises overlapping-span preservation with a constructed fixture, but that behavior was not activated by this NCA-1.5a run.

No gold annotations were used by either generator. No human review was performed. The corpus remains project-authored controlled development material, not natural-source P2 material. No accuracy, correctness, superiority, or winner claim is permitted.

## Next experiment gate

Do not tune against the six held-out target outcomes. The next useful development step is to freeze a broader, more structurally diverse training/target fixture set before execution, with explicit cases capable of exposing:
- longer multi-code-point candidate discovery;
- nested and crossing candidate hypotheses;
- repeated versus context-diverse occurrences;
- punctuation boundaries without punctuation candidates;
- explicit no-proposal cases.

Keep this as a diagnostic design exercise until a rights-reviewed natural-source corpus and independent reviewer process are available. Do not promote these outputs to reference truth.
