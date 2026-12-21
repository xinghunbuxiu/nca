"""SEGMENTATION-11 paired blind comparison for two candidate segmentations.

Candidate A/B identities are retained only in an evaluator-side manifest. Reviewers
receive opaque item IDs, candidate text, and source context; they do not receive
candidate labels, generator identity, or pair IDs. This is a paired descriptive
comparison, not an accuracy benchmark and never declares a winner without reference
truth. Human independence and identity authentication remain external requirements.
"""
from __future__ import annotations

import hashlib
import json
import random
from typing import Any

from experiments.segmentation11_reference_panel import (
    DurableReferencePanelLedger,
    ReferencePanelError,
    evaluate_panel,
    prepare_panel,
)

SCHEMA = "NCA-SEG11-CANDIDATE-COMPARISON-01"


class CandidateComparisonError(ValueError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _text(value: Any, field: str, limit: int = 5000) -> str:
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > limit:
        raise CandidateComparisonError(f"{field} must be non-empty, trimmed, bounded text")
    return value


def prepare_candidate_comparison(
    *,
    pairs: list[dict],
    reviewer_ids: list[str],
    third_reviewer_id: str,
    protocol_version: str,
    randomization_seed: int,
) -> dict:
    """Prepare a paired A/B panel and a separate evaluator-only identity map.

    Each input pair has exactly: pair_id, context, candidate_a, candidate_b.
    The caller supplies candidate outputs; this function does not generate them.
    """
    if not isinstance(pairs, list) or not pairs:
        raise CandidateComparisonError("pairs must be a non-empty list")
    if type(randomization_seed) is not int or randomization_seed < 0:
        raise CandidateComparisonError("randomization_seed must be a non-negative integer")
    normalized = []
    seen = set()
    for pair in pairs:
        if not isinstance(pair, dict) or set(pair) != {
            "pair_id", "context", "candidate_a", "candidate_b"
        }:
            raise CandidateComparisonError("each pair must contain exactly pair_id, context, candidate_a, candidate_b")
        pair_id = _text(pair["pair_id"], "pair_id", 200)
        if pair_id in seen:
            raise CandidateComparisonError("pair_id values must be unique")
        seen.add(pair_id)
        normalized.append({
            "pair_id": pair_id,
            "context": _text(pair["context"], "context"),
            "candidate_a": _text(pair["candidate_a"], "candidate_a"),
            "candidate_b": _text(pair["candidate_b"], "candidate_b"),
        })

    rng = random.Random(randomization_seed)
    panel_items = []
    private_pairs = []
    for pair in normalized:
        labels = ["A", "B"]
        rng.shuffle(labels)
        item_ids = {}
        for slot, label in enumerate(labels):
            item_id = "blind-" + hashlib.sha256(
                f"{randomization_seed}:{protocol_version}:{pair['pair_id']}:{slot}".encode("utf-8")
            ).hexdigest()[:24]
            context_family_id = "family-" + hashlib.sha256(item_id.encode("utf-8")).hexdigest()[:24]
            candidate_text = pair["candidate_a" if label == "A" else "candidate_b"]
            panel_items.append({
                "item_id": item_id,
                "context_family_id": context_family_id,
                "raw_text": candidate_text,
                "context": pair["context"],
            })
            item_ids[label] = item_id
        private_pairs.append({
            "pair_id": pair["pair_id"],
            "candidate_a_item_id": item_ids["A"],
            "candidate_b_item_id": item_ids["B"],
            "candidate_a_sha256": hashlib.sha256(pair["candidate_a"].encode("utf-8")).hexdigest(),
            "candidate_b_sha256": hashlib.sha256(pair["candidate_b"].encode("utf-8")).hexdigest(),
            "context_sha256": hashlib.sha256(pair["context"].encode("utf-8")).hexdigest(),
        })

    panel = prepare_panel(
        items=panel_items,
        reviewer_ids=reviewer_ids,
        third_reviewer_id=third_reviewer_id,
        protocol_version=protocol_version,
        randomization_seed=randomization_seed,
    )
    private_core = {
        "schema": SCHEMA,
        "protocol_version": protocol_version,
        "panel_manifest_sha256": panel["evaluator_manifest"]["manifest_sha256"],
        "randomization_seed": randomization_seed,
        "pairs": sorted(private_pairs, key=lambda row: row["pair_id"]),
        "identity_disclosure": "EVALUATOR_ONLY",
    }
    private_manifest = {**private_core, "manifest_sha256": _digest(private_core)}
    return {
        "panel": panel,
        "candidate_manifest": private_manifest,
        "reviewer_packets": panel["reviewer_packets"],
        "evaluator_manifest": panel["evaluator_manifest"],
    }


def record_candidate_comparison_prepared(
    *, ledger: DurableReferencePanelLedger, prepared: dict
) -> dict:
    """Durably seal the panel and its evaluator-only A/B identity map."""
    if not isinstance(prepared, dict) or not isinstance(prepared.get("panel"), dict):
        raise CandidateComparisonError("invalid candidate comparison preparation")
    panel = prepared["panel"]
    private = prepared.get("candidate_manifest")
    if not isinstance(private, dict) or private.get("schema") != SCHEMA:
        raise CandidateComparisonError("missing private candidate manifest")
    core = {key: value for key, value in private.items() if key != "manifest_sha256"}
    if private.get("manifest_sha256") != _digest(core):
        raise CandidateComparisonError("candidate manifest digest mismatch")
    panel_digest = panel["evaluator_manifest"]["manifest_sha256"]
    if private.get("panel_manifest_sha256") != panel_digest:
        raise CandidateComparisonError("candidate manifest is bound to a different blind panel")
    panel_item_ids = set(panel["evaluator_manifest"]["item_ids"])
    mapped = []
    pair_ids = set()
    for row in private.get("pairs", []):
        if not isinstance(row, dict) or set(row) != {
            "pair_id", "candidate_a_item_id", "candidate_b_item_id",
            "candidate_a_sha256", "candidate_b_sha256", "context_sha256"
        }:
            raise CandidateComparisonError("malformed private candidate pair map")
        if row["pair_id"] in pair_ids or row["candidate_a_item_id"] == row["candidate_b_item_id"]:
            raise CandidateComparisonError("duplicate pair or identical candidate item IDs")
        pair_ids.add(row["pair_id"])
        mapped.extend([row["candidate_a_item_id"], row["candidate_b_item_id"]])
        for field in ("candidate_a_sha256", "candidate_b_sha256", "context_sha256"):
            if not isinstance(row[field], str) or len(row[field]) != 64:
                raise CandidateComparisonError("invalid candidate evidence digest")
    if set(mapped) != panel_item_ids or len(mapped) != len(panel_item_ids):
        raise CandidateComparisonError("private A/B map must cover every panel item exactly once")

    panel_event = ledger.record_panel_prepared(panel)
    private_event = ledger.append(
        event_id="candidate-map:" + private["manifest_sha256"],
        event={
            "type": "CANDIDATE_COMPARISON_PRIVATE_MAP",
            "panel_manifest_sha256": panel_digest,
            "candidate_manifest": private,
        },
    )
    return {
        "panel_prepared_event_sha256": panel_event["event_sha256"],
        "private_map_event_sha256": private_event["event_sha256"],
        "candidate_manifest_sha256": private["manifest_sha256"],
    }


def evaluate_candidate_comparison(
    *,
    prepared: dict,
    sealed_submissions: list[dict],
    resolution_submission: dict | None = None,
) -> dict:
    """Produce paired descriptive results; never rank candidates as correct."""
    if not isinstance(prepared, dict):
        raise CandidateComparisonError("invalid prepared candidate comparison")
    panel = prepared.get("panel")
    private = prepared.get("candidate_manifest")
    if not isinstance(panel, dict) or not isinstance(private, dict):
        raise CandidateComparisonError("missing panel or private candidate manifest")
    core = {key: value for key, value in private.items() if key != "manifest_sha256"}
    if private.get("manifest_sha256") != _digest(core):
        raise CandidateComparisonError("candidate manifest digest mismatch")
    if private.get("panel_manifest_sha256") != panel["evaluator_manifest"].get("manifest_sha256"):
        raise CandidateComparisonError("candidate manifest/panel binding mismatch")

    panel_result = evaluate_panel(
        prepared=panel,
        sealed_submissions=sealed_submissions,
        resolution_submission=resolution_submission,
    )
    reviewers = panel["evaluator_manifest"]["primary_reviewer_ids"]
    rows = panel_result["items"]
    pairs_out = []
    candidate_counts = {
        "A": {decision: 0 for decision in ("UNIT", "NOT_UNIT", "AMBIGUOUS", "UNKNOWN")},
        "B": {decision: 0 for decision in ("UNIT", "NOT_UNIT", "AMBIGUOUS", "UNKNOWN")},
    }
    reviewer_pair_agreements = {reviewer: 0 for reviewer in reviewers}
    for pair in private["pairs"]:
        a_id, b_id = pair["candidate_a_item_id"], pair["candidate_b_item_id"]
        a_row, b_row = rows[a_id], rows[b_id]
        a_decisions, b_decisions = a_row["reviewer_decisions"], b_row["reviewer_decisions"]
        for reviewer in reviewers:
            candidate_counts["A"][a_decisions[reviewer]] += 1
            candidate_counts["B"][b_decisions[reviewer]] += 1
            if a_decisions[reviewer] == b_decisions[reviewer]:
                reviewer_pair_agreements[reviewer] += 1
        pairs_out.append({
            "pair_id": pair["pair_id"],
            "candidate_a": {
                "panel_status": a_row["panel_status"],
                "reviewer_decisions": a_decisions,
                "third_party_disposition": a_row.get("third_party_disposition"),
            },
            "candidate_b": {
                "panel_status": b_row["panel_status"],
                "reviewer_decisions": b_decisions,
                "third_party_disposition": b_row.get("third_party_disposition"),
            },
            "within_reviewer_decision_match": {
                reviewer: a_decisions[reviewer] == b_decisions[reviewer]
                for reviewer in reviewers
            },
        })
    pair_count = len(pairs_out)
    total_reviewer_pairs = pair_count * len(reviewers)
    return {
        "schema": SCHEMA,
        "candidate_manifest_sha256": private["manifest_sha256"],
        "panel_manifest_sha256": panel_result["manifest_sha256"],
        "panel_evaluation": panel_result,
        "paired_results": pairs_out,
        "descriptive_summary": {
            "pair_count": pair_count,
            "primary_reviewer_count": len(reviewers),
            "candidate_decision_counts": candidate_counts,
            "within_reviewer_candidate_decision_match_count": reviewer_pair_agreements,
            "within_reviewer_candidate_decision_match_rate": {
                reviewer: reviewer_pair_agreements[reviewer] / pair_count
                for reviewer in reviewers
            },
            "candidate_decision_comparison_count": total_reviewer_pairs,
            "reference_truth_available": False,
            "candidate_winner_declared": False,
            "accuracy_or_correctness_claim_permitted": False,
        },
        "limitations": [
            "Candidate outputs are supplied by the caller; no candidate generator is included.",
            "Candidate A/B labels are hidden from reviewer packets but both variants share source context in this paired design.",
            "Panel agreement and decision match are descriptive evidence, not correctness or accuracy.",
            "Reviewer identity authentication and independent execution environments are not provided.",
            "AMBIGUOUS and UNKNOWN are retained; no majority vote promotes reference truth.",
        ],
    }
