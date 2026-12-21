"""Blind review for SEGMENTATION-11 multi-hypothesis span inventories.

Review unit is a frozen target observation. Candidate spans are deduplicated
across methods for review, while evaluator-only provenance retains A/B membership.
No agreement or third-party disposition is promoted to reference truth.
"""
from __future__ import annotations

import copy
import hashlib
import json
import random
from typing import Any

from experiments.segmentation11_generator_adapter import SCHEMA as ADAPTER_SCHEMA

SCHEMA = "NCA-SEG11-MULTI-HYPOTHESIS-PANEL-01"
DECISIONS = {"UNIT", "NOT_UNIT", "AMBIGUOUS", "UNKNOWN"}
METHOD_IDS = {"A", "B"}


class MultiHypothesisPanelError(ValueError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _opaque(prefix: str, material: str) -> str:
    return prefix + "_" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:24]


def _validate_diagnostic(diagnostic: dict) -> tuple[dict, dict]:
    if not isinstance(diagnostic, dict) or diagnostic.get("schema") != ADAPTER_SCHEMA:
        raise MultiHypothesisPanelError("unsupported generator diagnostic")
    if diagnostic.get("panel_ready") is not False or diagnostic.get("gold_labels_used") is not False:
        raise MultiHypothesisPanelError("diagnostic must remain gold-free and non-panel-ready")
    targets = diagnostic.get("target_texts")
    methods = diagnostic.get("methods")
    if not isinstance(targets, dict) or not targets or not isinstance(methods, list) or len(methods) != 2:
        raise MultiHypothesisPanelError("diagnostic requires target texts and exactly two methods")
    if set(targets) != {key for method in methods for key in method.get("outputs", {})}:
        raise MultiHypothesisPanelError("each method must emit exactly one inventory per target")
    by_id = {}
    for method in methods:
        method_id = method.get("method_id")
        outputs = method.get("outputs")
        if method_id not in METHOD_IDS or method_id in by_id or not isinstance(outputs, dict):
            raise MultiHypothesisPanelError("method IDs must be exactly A and B")
        if set(outputs) != set(targets):
            raise MultiHypothesisPanelError("each method must emit exactly one inventory per target")
        if method.get("input_manifest_sha256") != diagnostic.get("input_manifest_sha256"):
            raise MultiHypothesisPanelError("methods do not share the frozen input manifest")
        if method.get("output_sha256") != _digest(outputs):
            raise MultiHypothesisPanelError("method output digest mismatch")
        if method.get("config_sha256") != _digest(method.get("config")):
            raise MultiHypothesisPanelError("method configuration digest mismatch")
        for target_id, spans in outputs.items():
            source = targets[target_id]
            if not isinstance(spans, list):
                raise MultiHypothesisPanelError("each target inventory must be an array")
            seen = set()
            for span in spans:
                if not isinstance(span, dict) or set(span) != {"start", "end", "surface"}:
                    raise MultiHypothesisPanelError("malformed span record")
                start, end, surface = span["start"], span["end"], span["surface"]
                if (type(start) is not int or type(end) is not int or start < 0
                        or end <= start or end > len(source) or source[start:end] != surface):
                    raise MultiHypothesisPanelError("span does not match frozen target text")
                if (start, end) in seen:
                    raise MultiHypothesisPanelError("duplicate span in method inventory")
                seen.add((start, end))
        by_id[method_id] = method
    if set(by_id) != METHOD_IDS:
        raise MultiHypothesisPanelError("both method A and B are required")
    return targets, by_id


def prepare_inventory_panel(*, diagnostic: dict, reviewer_ids: list[str],
                            third_reviewer_id: str, protocol_version: str,
                            randomization_seed: int) -> dict:
    """Create blind packets and a separate evaluator-only method map."""
    targets, methods = _validate_diagnostic(diagnostic)
    if (not isinstance(reviewer_ids, list) or len(reviewer_ids) != 2
            or any(not isinstance(x, str) or not x.strip() for x in reviewer_ids)
            or len(set(reviewer_ids)) != 2):
        raise MultiHypothesisPanelError("exactly two distinct primary reviewers are required")
    if (not isinstance(third_reviewer_id, str) or not third_reviewer_id.strip()
            or third_reviewer_id in reviewer_ids):
        raise MultiHypothesisPanelError("third reviewer must be distinct")
    if not isinstance(protocol_version, str) or not protocol_version.strip():
        raise MultiHypothesisPanelError("protocol version is required")
    if type(randomization_seed) is not int or randomization_seed < 0:
        raise MultiHypothesisPanelError("randomization seed must be a non-negative integer")

    packets, private_targets = {}, {}
    target_ids = sorted(targets)
    opaque_target_ids = {
        target_id: _opaque("t", f"{randomization_seed}:{protocol_version}:{target_id}")
        for target_id in target_ids
    }
    for target_id in target_ids:
        source = targets[target_id]
        memberships: dict[tuple[int, int], set[str]] = {}
        for method_id in ("A", "B"):
            for row in methods[method_id]["outputs"][target_id]:
                memberships.setdefault((row["start"], row["end"]), set()).add(method_id)
        hypotheses, private_hypotheses = [], {}
        for start, end in sorted(memberships):
            hypothesis_id = _opaque(
                "h", f"{randomization_seed}:{protocol_version}:{target_id}:{start}:{end}"
            )
            surface = source[start:end]
            hypotheses.append({
                "hypothesis_id": hypothesis_id,
                "start": start,
                "end": end,
                "surface": surface,
            })
            private_hypotheses[hypothesis_id] = {
                "start": start,
                "end": end,
                "surface_sha256": hashlib.sha256(surface.encode("utf-8")).hexdigest(),
                "method_membership": sorted(memberships[(start, end)]),
            }
        private_targets[opaque_target_ids[target_id]] = {
            "source_target_id": target_id,
            "method_no_proposal": {
                method_id: len(methods[method_id]["outputs"][target_id]) == 0
                for method_id in ("A", "B")
            },
            "hypotheses": private_hypotheses,
        }
        private_targets[opaque_target_ids[target_id]]["hypotheses_sha256"] = _digest(hypotheses)
        # Public target payload contains no generator identity or method membership.
        private_targets[opaque_target_ids[target_id]]["public_payload"] = {
            "target_id": opaque_target_ids[target_id],
            "text": source,
            "hypotheses": hypotheses,
        }

    private_core = {
        "schema": SCHEMA,
        "input_manifest_sha256": diagnostic["input_manifest_sha256"],
        "method_records": {
            method_id: {
                "method_name": methods[method_id]["method_name"],
                "config_sha256": methods[method_id]["config_sha256"],
                "output_sha256": methods[method_id]["output_sha256"],
            } for method_id in ("A", "B")
        },
        "targets": private_targets,
    }
    private_manifest = dict(private_core)
    private_manifest["private_manifest_sha256"] = _digest(private_core)

    for reviewer in reviewer_ids:
        rows = [copy.deepcopy(value["public_payload"]) for value in private_targets.values()]
        seed = int.from_bytes(hashlib.sha256(
            f"{randomization_seed}:{protocol_version}:{reviewer}".encode()
        ).digest()[:8], "big")
        rng = random.Random(seed)
        for row in rows:
            rng.shuffle(row["hypotheses"])
        rng.shuffle(rows)
        packet = {
            "schema": SCHEMA,
            "packet_type": "PRIMARY_INVENTORY_REVIEW",
            "protocol_version": protocol_version,
            "reviewer_id": reviewer,
            "targets": rows,
        }
        packet["packet_sha256"] = _digest(packet)
        packets[reviewer] = packet

    manifest_core = {
        "schema": SCHEMA,
        "protocol_version": protocol_version,
        "primary_reviewer_ids": sorted(reviewer_ids),
        "third_reviewer_id": third_reviewer_id,
        "randomization_seed": randomization_seed,
        "input_manifest_sha256": diagnostic["input_manifest_sha256"],
        "private_manifest_sha256": private_manifest["private_manifest_sha256"],
        "packet_sha256_by_reviewer": {
            reviewer: packets[reviewer]["packet_sha256"] for reviewer in reviewer_ids
        },
        "target_ids": sorted(opaque_target_ids.values()),
        "target_count": len(targets),
        "hypothesis_count": sum(
            len(row["hypotheses"]) for row in private_targets.values()
        ),
    }
    manifest = dict(manifest_core)
    manifest["manifest_sha256"] = _digest(manifest_core)
    return {
        "reviewer_packets": packets,
        "evaluator_manifest": manifest,
        "evaluator_private_manifest": private_manifest,
    }


def make_inventory_submission(*, packet: dict, responses: dict) -> dict:
    """Responses map each opaque target ID to an exact hypothesis decision map."""
    if not isinstance(packet, dict) or packet.get("schema") != SCHEMA:
        raise MultiHypothesisPanelError("unsupported reviewer packet")
    core = {key: value for key, value in packet.items() if key != "packet_sha256"}
    if packet.get("packet_sha256") != _digest(core):
        raise MultiHypothesisPanelError("reviewer packet digest mismatch")
    expected = {
        row["target_id"]: {hyp["hypothesis_id"] for hyp in row["hypotheses"]}
        for row in packet.get("targets", [])
    }
    if not isinstance(responses, dict) or set(responses) != set(expected):
        raise MultiHypothesisPanelError("responses must cover every target exactly once")
    records = []
    for target_id in sorted(expected):
        decisions = responses[target_id]
        if not isinstance(decisions, dict) or set(decisions) != expected[target_id]:
            raise MultiHypothesisPanelError("each target must decide every hypothesis exactly once")
        decision_rows = []
        for hypothesis_id in sorted(expected[target_id]):
            response = decisions[hypothesis_id]
            if not isinstance(response, dict) or set(response) != {"decision", "rationale"}:
                raise MultiHypothesisPanelError("each hypothesis requires decision and rationale")
            if not isinstance(response["decision"], str) or response["decision"] not in DECISIONS:
                raise MultiHypothesisPanelError("unsupported hypothesis decision")
            rationale = response["rationale"]
            if not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 2000:
                raise MultiHypothesisPanelError("rationale must be non-empty and bounded")
            decision_rows.append({
                "hypothesis_id": hypothesis_id,
                "decision": response["decision"],
                "rationale": rationale.strip(),
            })
        records.append({"target_id": target_id, "decisions": decision_rows})
    submission = {
        "schema": SCHEMA,
        "submission_type": packet["packet_type"],
        "reviewer_id": packet["reviewer_id"],
        "protocol_version": packet["protocol_version"],
        "packet_sha256": packet["packet_sha256"],
        "responses": records,
    }
    submission["submission_sha256"] = _digest(submission)
    return submission


def _validate_inventory_submission(submission: dict, *, reviewer_id: str,
                                   packet: dict, packet_type: str) -> dict:
    if not isinstance(packet, dict) or packet.get("schema") != SCHEMA:
        raise MultiHypothesisPanelError("unsupported reviewer packet")
    packet_core = {key: value for key, value in packet.items() if key != "packet_sha256"}
    if packet.get("packet_sha256") != _digest(packet_core):
        raise MultiHypothesisPanelError("reviewer packet digest mismatch")
    if packet.get("reviewer_id") != reviewer_id or packet.get("packet_type") != packet_type:
        raise MultiHypothesisPanelError("reviewer packet identity or type mismatch")
    if not isinstance(submission, dict) or submission.get("schema") != SCHEMA:
        raise MultiHypothesisPanelError("unsupported submission")
    core = {key: value for key, value in submission.items() if key != "submission_sha256"}
    if submission.get("submission_sha256") != _digest(core):
        raise MultiHypothesisPanelError("submission digest mismatch")
    if (submission.get("reviewer_id") != reviewer_id
            or submission.get("packet_sha256") != packet.get("packet_sha256")
            or submission.get("submission_type") != packet_type):
        raise MultiHypothesisPanelError("submission identity, packet, or type mismatch")
    expected = {
        row["target_id"]: {hyp["hypothesis_id"] for hyp in row["hypotheses"]}
        for row in packet["targets"]
    }
    records = submission.get("responses")
    if not isinstance(records, list) or len(records) != len(expected):
        raise MultiHypothesisPanelError("submission target coverage mismatch")
    result = {}
    for row in records:
        if not isinstance(row, dict) or set(row) != {"target_id", "decisions"}:
            raise MultiHypothesisPanelError("malformed target response")
        target_id = row["target_id"]
        if target_id in result or target_id not in expected:
            raise MultiHypothesisPanelError("duplicate or unknown target response")
        decisions = {}
        if not isinstance(row["decisions"], list):
            raise MultiHypothesisPanelError("decisions must be an array")
        for decision in row["decisions"]:
            if (not isinstance(decision, dict)
                    or set(decision) != {"hypothesis_id", "decision", "rationale"}):
                raise MultiHypothesisPanelError("malformed hypothesis decision")
            hid = decision["hypothesis_id"]
            if (hid in decisions or hid not in expected[target_id]
                    or not isinstance(decision["decision"], str)
                    or decision["decision"] not in DECISIONS):
                raise MultiHypothesisPanelError("duplicate, unknown, or invalid hypothesis decision")
            if not isinstance(decision["rationale"], str) or not decision["rationale"].strip():
                raise MultiHypothesisPanelError("decision rationale is required")
            decisions[hid] = decision
        if set(decisions) != expected[target_id]:
            raise MultiHypothesisPanelError("hypothesis decision coverage mismatch")
        result[target_id] = decisions
    return result


def prepare_inventory_resolution_packet(*, prepared: dict,
                                         primary_submissions: list[dict]) -> dict:
    """Prepare a third-review packet containing only disputed hypotheses."""
    manifest = prepared.get("evaluator_manifest", {})
    packets = prepared.get("reviewer_packets", {})
    reviewers = manifest.get("primary_reviewer_ids", [])
    if len(reviewers) != 2 or len(primary_submissions) != 2:
        raise MultiHypothesisPanelError("two primary reviewers and submissions are required")
    for reviewer in reviewers:
        if (reviewer not in packets
                or manifest.get("packet_sha256_by_reviewer", {}).get(reviewer)
                != packets[reviewer].get("packet_sha256")):
            raise MultiHypothesisPanelError("reviewer packet is not bound to evaluator manifest")
    by_reviewer = {row.get("reviewer_id"): row for row in primary_submissions}
    if set(by_reviewer) != set(reviewers):
        raise MultiHypothesisPanelError("primary reviewer assignment mismatch")
    validated = {
        reviewer: _validate_inventory_submission(
            by_reviewer[reviewer], reviewer_id=reviewer,
            packet=packets[reviewer], packet_type="PRIMARY_INVENTORY_REVIEW",
        ) for reviewer in reviewers
    }
    public = {
        row["target_id"]: row for row in packets[reviewers[0]]["targets"]
    }
    disputed_targets = []
    for target_id in sorted(public):
        left, right = validated[reviewers[0]][target_id], validated[reviewers[1]][target_id]
        disputed = [
            hyp for hyp in public[target_id]["hypotheses"]
            if left[hyp["hypothesis_id"]]["decision"]
            != right[hyp["hypothesis_id"]]["decision"]
        ]
        if disputed:
            disputed_targets.append({
                "target_id": target_id,
                "text": public[target_id]["text"],
                "hypotheses": disputed,
            })
    packet = {
        "schema": SCHEMA,
        "packet_type": "THIRD_PARTY_INVENTORY_RESOLUTION",
        "protocol_version": manifest["protocol_version"],
        "reviewer_id": manifest["third_reviewer_id"],
        "targets": disputed_targets,
    }
    packet["packet_sha256"] = _digest(packet)
    return packet


def evaluate_inventory_panel(*, prepared: dict, primary_submissions: list[dict],
                             resolution_submission: dict | None = None) -> dict:
    """Evaluate primary agreement and optional third-party dispositions; never gold."""
    manifest = prepared.get("evaluator_manifest", {})
    private = prepared.get("evaluator_private_manifest", {})
    packets = prepared.get("reviewer_packets", {})
    if _digest({k: v for k, v in manifest.items() if k != "manifest_sha256"}) != manifest.get("manifest_sha256"):
        raise MultiHypothesisPanelError("evaluator manifest digest mismatch")
    private_core = {k: v for k, v in private.items() if k != "private_manifest_sha256"}
    if (_digest(private_core) != private.get("private_manifest_sha256")
            or private.get("private_manifest_sha256") != manifest.get("private_manifest_sha256")):
        raise MultiHypothesisPanelError("private evaluator manifest digest mismatch")
    reviewers = manifest["primary_reviewer_ids"]
    if len(primary_submissions) != 2:
        raise MultiHypothesisPanelError("exactly two primary submissions are required")
    for reviewer in reviewers:
        if (reviewer not in packets
                or manifest.get("packet_sha256_by_reviewer", {}).get(reviewer)
                != packets[reviewer].get("packet_sha256")):
            raise MultiHypothesisPanelError("reviewer packet is not bound to evaluator manifest")
    by_reviewer = {row.get("reviewer_id"): row for row in primary_submissions}
    if set(by_reviewer) != set(reviewers):
        raise MultiHypothesisPanelError("primary reviewer assignment mismatch")
    validated = {
        reviewer: _validate_inventory_submission(
            by_reviewer[reviewer], reviewer_id=reviewer,
            packet=packets[reviewer], packet_type="PRIMARY_INVENTORY_REVIEW",
        ) for reviewer in reviewers
    }
    resolution_packet = prepare_inventory_resolution_packet(
        prepared=prepared, primary_submissions=primary_submissions
    )
    resolution_rows = {}
    if resolution_submission is not None:
        third = manifest["third_reviewer_id"]
        third_rows = _validate_inventory_submission(
            resolution_submission, reviewer_id=third, packet=resolution_packet,
            packet_type="THIRD_PARTY_INVENTORY_RESOLUTION",
        )
        resolution_rows = {
            target_id: decisions for target_id, decisions in third_rows.items()
        }

    results = {}
    method_summary = {
        method_id: {"UNIT": 0, "NOT_UNIT": 0, "AMBIGUOUS": 0, "UNKNOWN": 0,
                    "PRIMARY_DISAGREEMENT": 0,
                    "NO_PROPOSAL_TARGETS": 0, "PROPOSED_SPANS": 0}
        for method_id in ("A", "B")
    }
    for opaque_target_id, private_target in private["targets"].items():
        left = validated[reviewers[0]][opaque_target_id]
        right = validated[reviewers[1]][opaque_target_id]
        rows = {}
        for hid, provenance in private_target["hypotheses"].items():
            lrow, rrow = left[hid], right[hid]
            agreement = lrow["decision"] == rrow["decision"]
            third_row = resolution_rows.get(opaque_target_id, {}).get(hid)
            status = ("PANEL_AGREEMENT_NOT_REFERENCE" if agreement
                      else "DISAGREEMENT_REQUIRES_THIRD_REVIEW")
            if third_row:
                status = ("AMBIGUOUS_PRESERVED" if third_row["decision"] == "AMBIGUOUS"
                          else "UNKNOWN_PRESERVED" if third_row["decision"] == "UNKNOWN"
                          else "THIRD_PARTY_DISPOSITION_RECORDED")
            rows[hid] = {
                "method_membership": provenance["method_membership"],
                "reviewer_decisions": {
                    reviewers[0]: lrow["decision"], reviewers[1]: rrow["decision"]
                },
                "primary_agreement": agreement,
                "third_party_disposition": third_row["decision"] if third_row else None,
                "status": status,
                "reference_status": "NOT_PROMOTED",
            }
            for method_id in provenance["method_membership"]:
                if third_row:
                    method_summary[method_id][third_row["decision"]] += 1
                elif agreement:
                    method_summary[method_id][lrow["decision"]] += 1
                else:
                    method_summary[method_id]["PRIMARY_DISAGREEMENT"] += 1
        for method_id, no_proposal in private_target["method_no_proposal"].items():
            if no_proposal:
                method_summary[method_id]["NO_PROPOSAL_TARGETS"] += 1
        for method_id in ("A", "B"):
            method_summary[method_id]["PROPOSED_SPANS"] += sum(
                method_id in row["method_membership"] for row in rows.values()
            )
        results[opaque_target_id] = {
            "source_target_id": private_target["source_target_id"],
            "hypotheses": rows,
            "method_no_proposal": private_target["method_no_proposal"],
        }

    return {
        "schema": SCHEMA,
        "manifest_sha256": manifest["manifest_sha256"],
        "primary_submission_sha256": {
            reviewer: by_reviewer[reviewer]["submission_sha256"] for reviewer in reviewers
        },
        "third_party_submission_sha256": (
            resolution_submission["submission_sha256"] if resolution_submission else None
        ),
        "targets": results,
        "method_disposition_summary": method_summary,
        "disputed_hypothesis_count": sum(
            not row["primary_agreement"]
            for target in results.values() for row in target["hypotheses"].values()
        ),
        "adjudicated_reference_count": 0,
        "limitations": [
            "Panel agreement is not reference truth.",
            "Third-party disposition is not automatically promoted to reference truth.",
            "No accuracy, precision, recall, F1, winner, or linguistic correctness is established.",
            "Reviewer identity and OS-level packet isolation are not authenticated by this module.",
        ],
    }
