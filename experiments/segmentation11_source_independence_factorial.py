"""Factorial audit separating event-root independence from source identity."""
from __future__ import annotations

from experiments.segmentation11_evidence_accounting import account_independent_evidence


def _row(oid: str, event: str, source: str | None, parent: str | None = None) -> dict:
    row = {
        "occurrence_id": oid,
        "candidate_id": "motif",
        "observation_id": f"obs-{event}-{oid}",
        "event_id": event,
        "source_node_id": source,
    }
    if parent is not None:
        row["derived_from_event_id"] = parent
    return row


def build_source_independence_factorial() -> dict:
    fixtures = {
        "independent_events_different_sources": [
            _row("a", "E1", "S1"), _row("b", "E2", "S2")
        ],
        "independent_events_same_source": [
            _row("a", "E1", "S1"), _row("b", "E2", "S1")
        ],
        "same_root_multiple_sources": [
            _row("a", "E1", "S1"), _row("b", "E1", "S2")
        ],
        "derived_event_new_source": [
            _row("a", "E1", "S1"), _row("b", "E2", "S2", parent="E1")
        ],
        "missing_root_source": [
            _row("a", "E1", None)
        ],
    }
    expected = {
        "independent_events_different_sources": (2, 2, 2, 0, 0),
        "independent_events_same_source": (2, 1, 1, 0, 0),
        "same_root_multiple_sources": (1, 0, 2, 0, 1),
        "derived_event_new_source": (1, 1, 2, 1, 0),
        "missing_root_source": (1, 0, 0, 0, 0),
    }
    scenarios = {}
    for name, rows in fixtures.items():
        result = account_independent_evidence(rows)
        support = result["candidate_support"]["motif"]
        actual = (
            support["independent_root_event_count"],
            support["independent_source_node_count"],
            support["observed_source_node_count"],
            support["derived_event_source_node_count"],
            len(support["independent_source_identity_ambiguous_root_event_ids"])
                + len(support["independent_source_identity_unresolved_root_event_ids"]),
        )
        scenarios[name] = {
            "independent_root_event_count": actual[0],
            "independent_root_source_count": actual[1],
            "observed_source_count": actual[2],
            "derived_event_source_count": actual[3],
            "source_identity_exception_root_count": actual[4],
            "expected_tuple": list(expected[name]),
            "actual_tuple": list(actual),
            "pass": actual == expected[name],
            "candidate_support": support,
            "event_lineage": result["event_lineage"],
        }
    return {
        "schema": "NCA-SEG11-SOURCE-INDEPENDENCE-FACTORIAL-01",
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
        "all_checks_pass": all(item["pass"] for item in scenarios.values()),
        "claim_boundary": "SOURCE_AND_EVENT_ACCOUNTING_STRESS_ONLY_NOT_LINGUISTIC_VALIDATION",
    }
