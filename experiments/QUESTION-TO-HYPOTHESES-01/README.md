# QUESTION-TO-HYPOTHESES-01

## Purpose
Connect an article-derived research question to the existing hypothesis ledger model and active-test ranker without inventing semantic explanations.

## Method
Reuse the controlled article question for “苹果”. Supply two caller-authored operational alternatives and two caller-authored test proposals. The alternatives concern only whether one exact context signature occurs in one bounded supplied batch. They are not claims about global recurrence, word meaning, or truth. NOT_OBSERVED in a finite batch is not global falsification.

## Boundary
The bridge validates question linkage and prediction coverage, then ranks supplied proposals. It does not generate hypotheses, claims, predictions, tests, answers, execute tests, inspect new material, verify sources, or promote knowledge. Its output is PLANNING_ONLY.

## Reproduction
```bash
PYTHONPATH=. python -m unittest tests.test_question_hypothesis_bridge -v
PYTHONPATH=. python experiments/run_question_hypothesis_bridge_01.py
```

Failures and corrections must be retained as separate archive files.
