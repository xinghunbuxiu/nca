"""Information-aware metrics for controlled S0/S1/S2 inquiry comparisons.

These metrics do not create evidence or answer questions. They score evaluator-
supplied posterior distributions and decisions, keeping answer information
capacity separate from accuracy and uncertainty reduction.
"""
from __future__ import annotations

import math
from typing import Mapping, Sequence


def entropy_bits(probabilities: Mapping[str, float]) -> float:
    if not isinstance(probabilities, Mapping) or not probabilities:
        raise ValueError("probabilities must be a non-empty mapping")
    values = list(probabilities.values())
    if any(not isinstance(k, str) or not k for k in probabilities):
        raise ValueError("outcome keys must be non-empty strings")
    if any(type(p) not in (int, float) or not math.isfinite(p) or p < 0 for p in values):
        raise ValueError("probabilities must be finite non-negative numbers")
    total = sum(values)
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("probabilities must sum to one")
    return -sum(p * math.log2(p) for p in values if p > 0)


def minimum_answer_bits(option_count: int) -> float:
    if type(option_count) is not int or option_count < 1:
        raise ValueError("option_count must be a positive integer")
    return math.log2(option_count)


def score_inquiry_cases(cases: Sequence[dict]) -> dict:
    """Aggregate a frozen strategy's per-case posterior and decision records.

    Required case fields:
      prior, posterior: normalized distributions over identical alternatives
      predicted: alternative ID or None (abstention)
      gold: non-empty set/list of acceptable alternative IDs
      answer_option_count: number of answer options actually shown (>=1)
      inquiry_count: number of questions asked (>=0)
    """
    if not isinstance(cases, (list, tuple)) or not cases:
        raise ValueError("cases must be a non-empty sequence")
    rows = []
    for index, case in enumerate(cases):
        required = {"prior", "posterior", "predicted", "gold",
                    "answer_option_count", "inquiry_count"}
        if not isinstance(case, dict) or set(case) != required:
            raise ValueError("case schema mismatch")
        prior, posterior = case["prior"], case["posterior"]
        prior_h, posterior_h = entropy_bits(prior), entropy_bits(posterior)
        if set(prior) != set(posterior):
            raise ValueError("prior and posterior outcome sets must match")
        gold = case["gold"]
        if (not isinstance(gold, (set, list, tuple)) or not gold
                or any(not isinstance(x, str) or x not in prior for x in gold)):
            raise ValueError("gold must contain known acceptable alternatives")
        predicted = case["predicted"]
        if predicted is not None and (not isinstance(predicted, str) or predicted not in prior):
            raise ValueError("predicted alternative is not in the outcome set")
        options = case["answer_option_count"]
        questions = case["inquiry_count"]
        answer_bits = minimum_answer_bits(options)
        if type(questions) is not int or questions < 0:
            raise ValueError("inquiry_count must be a non-negative integer")
        rows.append({
            "correct": predicted in gold if predicted is not None else False,
            "covered": predicted is not None,
            "prior_entropy_bits": prior_h,
            "posterior_entropy_bits": posterior_h,
            "uncertainty_reduction_bits": prior_h - posterior_h,
            "answer_capacity_bits": answer_bits,
            "inquiry_count": questions,
        })
    count = len(rows)
    covered = sum(x["covered"] for x in rows)
    return {
        "case_count": count,
        "accuracy_all_cases": sum(x["correct"] for x in rows) / count,
        "coverage": covered / count,
        "selective_accuracy": (
            sum(x["correct"] for x in rows) / covered if covered else None
        ),
        "mean_prior_entropy_bits": sum(x["prior_entropy_bits"] for x in rows) / count,
        "mean_posterior_entropy_bits": sum(x["posterior_entropy_bits"] for x in rows) / count,
        "mean_uncertainty_reduction_bits": sum(
            x["uncertainty_reduction_bits"] for x in rows
        ) / count,
        "mean_answer_capacity_bits": sum(x["answer_capacity_bits"] for x in rows) / count,
        "mean_inquiry_count": sum(x["inquiry_count"] for x in rows) / count,
        "false_certainty_cases": sum(
            x["posterior_entropy_bits"] == 0 and not x["correct"] for x in rows
        ),
        "abstention_cases": count - covered,
        "per_case": rows,
        "gold_labels_disclosed": 0,
    }
