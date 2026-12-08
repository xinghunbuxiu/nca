# COGNITION-FOUNDATION-05 RESULT-01

- Exact tested commit: `6fcd2b6b51f7ce1bd86e239cfe778aa040c29bd4`
- Push workflow: NCA 3.0 cognition foundation 05, run `47297760143`
- Job `bounded-induction`: success.
- Focused unit tests: 7/7 passed.
- End-to-end runner: passed all assertions.

## Observed result

Training observations: 1→B, 2→A, 4→A.

The learner generated:
- `modulo-2`: input parity maps to B/A;
- `threshold-1`: inputs <=1 map to B, inputs >1 map to A.

It derived the held-out probe input 3 without receiving the evaluator's hidden rule:
- modulo-2 predicts B;
- threshold-1 predicts A.

The two evaluator worlds returned opposite evidence polarity:
- hidden parity: modulo-2 SUPPORTS; threshold-1 CHALLENGES;
- hidden threshold: modulo-2 CHALLENGES; threshold-1 SUPPORTS.

Both reports retained the original training observations and the probe observation. No candidate was automatically promoted to VERIFIED or declared the winner.

## Failure history

The first run `47297660147` on commit `db4b5afa6e0e8e5afd1f639c8d35a16fbdeaee0f` passed all 7 focused tests but failed to launch the runner because PYTHONPATH omitted the repository root. The failure is preserved in `CI-FAILURE-01.md`; the workflow was corrected to set `PYTHONPATH=.`.

## Conclusion and limits

This is a successful controlled demonstration of candidate generation and probe derivation inside a researcher-defined grammar. It does not establish unrestricted rule induction, robustness to noise, generalization beyond the tested probe, natural-language understanding, Chinese learning, or open-domain autonomy. The rule families are hand-specified inductive biases; the held-out probe and hidden environment are synthetic and tightly controlled.
