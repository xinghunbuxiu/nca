# NCA-2.0u — Correlated upstream evidence stress

## Question

How does conservative geometry/attribute agreement behave when the two upstream channels have correlated errors, while their marginal error rates stay fixed?

## Protocol

- Ten deterministic seeds × five correlation settings (0, .25, .5, .75, 1.0) × 2,000 pairs = 100,000 pair cases.
- Balanced hidden SAME/DIFFERENT truth, used only after fusion for evaluation.
- Each channel has a fixed marginal error rate of 12% and a 5% independent missing rate.
- Correlation mixture: with probability rho, both channels share one Bernoulli(0.12) error; otherwise each receives an independent Bernoulli(0.12) error. This preserves each channel's marginal error rate while varying joint error frequency.
- Complete declared lineage is supplied to fusion in all cases. Actual source dependence is not observed by the algorithm and is not falsely represented as proven independence.
- Measure candidate coverage, accuracy, false SAME, false DIFFERENT, and total false consensus.

## Hypotheses

If channel errors become positively correlated, simultaneous wrong agreement should become more common even though each channel's individual error rate remains unchanged. The fusion function can detect disagreement, but cannot detect two channels that make the same error.

## Guardrails

No majority vote, no new production logic, no truth labels in the decision path. This is a synthetic stress model, not a measured real-world error distribution. It does not estimate actual channel independence.

## Run

python -m unittest tests.test_correlated_evidence_stress -v

python -m experiments.evaluate_correlated_evidence_stress


## Measured results — exact-head validation

Both exact-head workflows passed on branch `research/nca-2-0u-correlated-evidence-stress`, HEAD `a4d4ccd6d05029fad940a8feb280ec8968029748`:

- Push CI #46856008292: success; 353 full unit tests, NCA-2.0u focused suite 8/8, and all 8 evaluator assertions passed.
- PR CI #46856014830: success on the same HEAD; 353 full unit tests, focused suite 8/8, and all 8 evaluator assertions passed.
- Push artifact #15591626113 and PR artifact #15591876160 were downloaded, parsed as JSON, and byte-identical (SHA-256 `16b98929912a9a66bd12f353ca576e7c0d7316de155ceb6e9c647329678b1cde`).

| rho | geometry error | attribute error | joint error | false consensus | coverage | accuracy |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 11.935% | 11.810% | 1.405% | 1.250% | 71.09% | 98.24% |
| 0.25 | 12.145% | 12.305% | 4.220% | 3.805% | 75.68% | 94.97% |
| 0.50 | 11.835% | 12.010% | 6.660% | 6.025% | 80.63% | 92.53% |
| 0.75 | 12.055% | 11.965% | 9.365% | 8.405% | 85.35% | 90.15% |
| 1.00 | 12.030% | 12.030% | 12.030% | 10.910% | 90.37% | 87.93% |

From rho=0 to rho=1, false consensus rises from 1.25% to 10.91% (8.73×), while both marginal channel error rates remain near 12%. Candidate coverage rises from 71.09% to 90.37%, while candidate accuracy falls from 98.24% to 87.93%.

All eight evaluator assertions passed, including 50 seed/correlation runs, 100,000 pairs, marginal-rate tolerance, increasing joint error and false consensus, wrong consensus under perfect correlation, candidate invariants, and unchanged production fusion/learning modules.

## Interpretation and limits

This is a deterministic synthetic sensitivity experiment, not a real-world error-rate estimate. It demonstrates that agreement is not evidence independence: shared upstream errors can create false consensus even when marginal channel error rates are unchanged and declared lineage is complete. It does not estimate real channel dependence or establish a general dependency detector. No production fusion or learning behavior was changed. PR #34 remains open and unmerged.
