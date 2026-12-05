"""Run controlled S0/S1/S2 comparison on the five validation cases only."""
from __future__ import annotations
from collections import Counter
from math import log2
from nca.segmentation04_fixture import generate_segmentation04_validation_fixture, public_payload
from nca.segmentation04_oracle_process import query_segmentation04_oracle
from nca.segmentation04_process import evaluate_segmentation04_predictions
from nca.segmentation04_strategies import s0_no_inquiry, s1_binary_inquiry, s2_contrastive_inquiry


def _run_s1(fixture, payload):
    responses = {}
    _, initial = s1_binary_inquiry(payload, responses)
    oracle_rows = query_segmentation04_oracle(fixture, payload, initial)
    for row in oracle_rows:
        responses[row["candidate_id"]] = row["answer"]
    predictions, remaining = s1_binary_inquiry(payload, responses)
    return predictions, initial, remaining, oracle_rows


def _run_s2(fixture, payload):
    _, initial = s2_contrastive_inquiry(payload, {})
    oracle_rows = query_segmentation04_oracle(fixture, payload, initial)
    responses = {row["case_id"]: row["answer"] for row in oracle_rows}
    predictions, remaining = s2_contrastive_inquiry(payload, responses)
    return predictions, initial, remaining, oracle_rows


def main():
    fixture = generate_segmentation04_validation_fixture()
    payload = public_payload(fixture)
    strategies = {}
    p0 = s0_no_inquiry(payload)
    strategies["S0"] = (p0, [], [])
    p1, q1, r1, a1 = _run_s1(fixture, payload)
    strategies["S1"] = (p1, q1, r1)
    p2, q2, r2, a2 = _run_s2(fixture, payload)
    strategies["S2"] = (p2, q2, r2)
    report = {}
    for name, (predictions, inquiries, remaining) in strategies.items():
        metrics = evaluate_segmentation04_predictions(fixture, predictions)
        report[name] = {
            "metrics": metrics,
            "inquiry_count": len(inquiries),
            "remaining_inquiries": len(remaining),
            "response_option_capacity_bits": sum(
                log2(3) if x["question"] == "IS_THIS_EXACT_OCCURRENCE_A_UNIT"
                else x["answer_capacity_bits"] for x in inquiries
            ),
        }
    print({
        "experiment": "SEGMENTATION-04-S0-S1-S2-SYNTHETIC-ORACLE-GATE-01",
        "strategies": report,
        "oracle": "isolated deterministic synthetic oracle; not a natural teacher",
        "oracle_responses": {"S1": len(a1), "S2": len(a2)},
        "oracle_response_counts": {
            "S1": dict(Counter(x["answer"] for x in a1)),
            "S2": dict(Counter(x["answer"] for x in a2)),
        },
        "same_validation_cases": 5,
        "final_heldout_accessed": False,
        "autonomous_learning_claim": False,
        "winner_declared": False,
        "process_boundary_is_os_sandbox": False,
    })


if __name__ == "__main__":
    main()
