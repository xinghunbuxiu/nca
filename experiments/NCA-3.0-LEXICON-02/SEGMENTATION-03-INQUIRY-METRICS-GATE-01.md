# SEGMENTATION-03 Information-Aware Inquiry Metrics — Gate 01

Date: 2026-12-05
Status: CI PENDING

## Scope

Added a small, strategy-neutral metric module before constructing the S0/S1/S2 validation fixture. It deliberately does not claim to compare strategies or evaluate a learner.

Files:
- `nca/segmentation03_inquiry_metrics.py`
- `tests/test_segmentation03_inquiry_metrics.py`
- `experiments/run_segmentation03_inquiry_metrics_sanity.py`

## Metrics separated

- Prior entropy and posterior entropy, in bits.
- Posterior uncertainty reduction, in bits.
- Minimum answer capacity implied by the number of answer options, `log2(option_count)`.
- Accuracy over all cases, coverage, and selective accuracy.
- Abstention count and confidently-wrong (false-certainty) cases.
- Inquiry count.

The distinction is intentional: answer capacity is not measured information gain. The latter requires a defined prior and posterior distribution. Raw “one S2 answer versus several S1 answers” counts are not a fair comparison.

## Sanity fixture

The runner uses a synthetic binary uncertainty with the same correct posterior resolution under two answer interfaces:
- S1-style two-option answer capacity: 1 bit.
- S2-style four-option answer capacity: 2 bits.
- Both have the same synthetic posterior uncertainty reduction: 1 bit.
- Both have the same accuracy: 1.0.

This checks bookkeeping only. The answer-capacity values are interface upper bounds, not observed human response information. No NCA learner, real teacher, natural question quality, or S0/S1/S2 strategy is evaluated.

## CI

The exact-HEAD Push workflow was triggered by commit `97d2e02e436b94afdef4d4e4be28b8c642f720b6`; run [47508461011](https://github.com/xinghunbuxiu/nca/actions/runs/47508461011). Status at report creation: queued. Do not claim a pass until the run is inspected.

Final-heldout remains sealed.
