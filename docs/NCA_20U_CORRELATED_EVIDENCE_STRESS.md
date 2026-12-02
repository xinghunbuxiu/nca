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
