# QUESTION-TO-HYPOTHESES-03 — held-out prediction and challenge

## Research question

Do structural hypotheses generated only from training articles make useful,
traceable predictions on separately held-out articles?

## Isolation contract

1. Training articles alone enter article analysis, question generation, and
   structural hypothesis generation.
2. Held-out articles are created only after the hypothesis set exists.
3. The evaluator receives the frozen hypothesis set and held-out observations.
4. Mutating held-out material must not change the training-derived hypothesis
   set.
5. A missing anchor is UNKNOWN, never a negative result.

## Evaluation

Each exact anchor match is compared with the generated expected opposite-side
context. Results are SUPPORTS, CHALLENGES, MIXED_SUPPORT_AND_CHALLENGE, or
UNKNOWN. Evidence observation IDs are retained. A separate majority-outcome
baseline is reported; it is descriptive and not tuned on the held-out set.

## Limits

This is a bounded character-context grammar and a controlled fixture. It does
not infer word meaning, syntax, causality, or truth. Synthetic articles and
caller-supplied source IDs do not establish real-world source independence.
A passing test validates implementation behavior, not language mastery.


## Baseline audit correction

The original RESULT-02 majority values were computed from held-out outcomes and are therefore retrospective descriptive statistics, not a fair predictive baseline. RESULT-03 corrects this: the majority outcome is now frozen from training context signatures in the generated hypothesis set, and then evaluated on held-out observations. A regression test asserts that changing held-out material cannot change the baseline prediction. Keep RESULT-02 unchanged as historical evidence; do not cite its majority figures as a valid train/test comparison.
