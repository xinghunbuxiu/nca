# Implementation 03 — Learning question utility evaluation

Status: IMPLEMENTED as a structured aggregation contract; not an autonomous semantic evaluator.

## Why this stage exists

Question generation currently proves only that a template can be tied to an explicitly declared open criterion. It does not prove that the target is semantically relevant, that the question is answerable, or that answering it improves the learner.

## Two distinct evidence channels

1. **Question review:** reviewers provide 0–4 ratings for gap relevance, answerability, non-leading wording, and discriminative value. Each review must include a rationale and evidence references. A reviewer can review a question only once.
2. **Observed learning change:** paired pre/post scores are recorded for direct assessment and a separate transfer assessment, each normalized to [0, 1]. Outcomes are grouped by question and learner.

The evaluator reports normalized reviewer means and mean direct/transfer score changes. It does not collapse them into one opaque utility score. Missing observations remain null rather than being treated as zero.

## Interpretation limits

- Review scores are explicit human judgments, not automatic semantic understanding by NCA.
- Pre/post deltas are descriptive. Without a controlled comparison, they do not establish that the question caused the improvement.
- Transfer is assessed separately from the question's direct target to reduce the risk of rewarding memorized wording.
- The evaluator does not select search sources, call an LLM, ingest NOAA, or decide that a criterion is solved.
- No NOAA answers or expected results are embedded in the implementation.

## Required next experiment

Compare at least three question strategies under equal material, learner starting state, time, and evidence budget:
- direct task question;
- fixed/general search question;
- diagnosed-gap question.

Use blind scoring, independent reviewers, direct post-tests, and unseen transfer questions. Report sample sizes and uncertainty; do not declare a winning strategy from a tiny illustrative fixture.
