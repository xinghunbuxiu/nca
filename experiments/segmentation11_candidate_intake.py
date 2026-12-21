"""SEGMENTATION-11 candidate intake validation.

Validates source provenance, exact Unicode spans, shared input identity, and
reproducible A/B generator evidence before any blind panel is prepared.
This is a structural gate; it cannot independently verify rights or custodian
attestations and does not establish linguistic correctness.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

SCHEMA = "NCA-SEG11-CANDIDATE-INTAKE-01"
RIGHTS_BASES = {
    "PROJECT_AUTHORED", "LICENSED", "PERMISSION_GRANTED", "PUBLIC_DOMAIN",
}
LINEAGE_STATES = {"KNOWN", "UNKNOWN"}
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_REVISION = re.compile(r"^[0-9a-f]{40,64}$")


class CandidateIntakeError(ValueError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _required_text(value: Any, field: str, limit: int = 5000) -> str:
    if (not isinstance(value, str) or not value or value != value.strip()
            or len(value) > limit):
        raise CandidateIntakeError(f"{field} must be non-empty trimmed text")
    return value


def _exact_keys(value: Any, keys: set[str], field: str) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        raise CandidateIntakeError(f"{field} schema mismatch")
    return value


def validate_candidate_intake(bundle: dict) -> dict:
    """Validate an immutable intake bundle and return panel-ready A/B pairs.

    The validator checks exact source bytes as represented by source_text,
    Unicode code-point offsets, provenance references/attestations, and
    generator output digests. It does not fetch external sources or validate
    the truth of a license/permission assertion.
    """
    _exact_keys(bundle, {
        "schema", "source_artifacts", "items", "candidate_generators", "pairs",
    }, "bundle")
    if bundle["schema"] != SCHEMA:
        raise CandidateIntakeError("unsupported intake schema")

    artifacts = {}
    for row in bundle["source_artifacts"]:
        _exact_keys(row, {
            "artifact_id", "source_text", "source_sha256", "origin",
            "rights_basis", "rights_evidence_ref", "custodian_reviewed",
            "source_family_id", "lineage_status",
        }, "source artifact")
        artifact_id = _required_text(row["artifact_id"], "artifact_id", 200)
        if artifact_id in artifacts:
            raise CandidateIntakeError("duplicate source artifact")
        source_text = row["source_text"]
        if not isinstance(source_text, str) or not source_text or len(source_text) > 1_000_000:
            raise CandidateIntakeError("source_text must be non-empty bounded text; exact whitespace is preserved")
        if row["source_sha256"] != _sha_text(source_text):
            raise CandidateIntakeError("source artifact digest mismatch")
        _required_text(row["origin"], "origin", 2000)
        if not isinstance(row["rights_basis"], str) or row["rights_basis"] not in RIGHTS_BASES:
            raise CandidateIntakeError("source rights basis is not eligible")
        _required_text(row["rights_evidence_ref"], "rights_evidence_ref", 2000)
        if row["custodian_reviewed"] is not True:
            raise CandidateIntakeError("source rights require explicit custodian review")
        _required_text(row["source_family_id"], "source_family_id", 200)
        if not isinstance(row["lineage_status"], str) or row["lineage_status"] not in LINEAGE_STATES:
            raise CandidateIntakeError("invalid source lineage status")
        if row["lineage_status"] == "UNKNOWN" and row["source_family_id"] != "UNKNOWN":
            raise CandidateIntakeError("unknown lineage must use the shared UNKNOWN family marker")
        artifacts[artifact_id] = row

    if not artifacts:
        raise CandidateIntakeError("at least one source artifact is required")

    normalized_items = []
    item_by_id = {}
    for row in bundle["items"]:
        _exact_keys(row, {
            "item_id", "artifact_id", "start", "end",
            "context_start", "context_end", "inclusion_rationale",
        }, "source item")
        item_id = _required_text(row["item_id"], "item_id", 200)
        if item_id in item_by_id:
            raise CandidateIntakeError("duplicate source item")
        artifact_id = _required_text(row["artifact_id"], "artifact_id", 200)
        artifact = artifacts.get(artifact_id)
        if artifact is None:
            raise CandidateIntakeError("source item references unknown artifact")
        source = artifact["source_text"]
        values = (row["start"], row["end"], row["context_start"], row["context_end"])
        if any(type(value) is not int for value in values):
            raise CandidateIntakeError("source offsets must be integers, not booleans")
        start, end, context_start, context_end = values
        if not (0 <= context_start <= start < end <= context_end <= len(source)):
            raise CandidateIntakeError("source/context offsets are out of range or unordered")
        _required_text(row["inclusion_rationale"], "inclusion_rationale", 2000)
        item = {
            "item_id": item_id,
            "artifact_id": artifact_id,
            "source_sha256": artifact["source_sha256"],
            "source_family_id": artifact["source_family_id"],
            "lineage_status": artifact["lineage_status"],
            "raw_text": source[start:end],
            "context": source[context_start:context_end],
            "start": start,
            "end": end,
            "context_start": context_start,
            "context_end": context_end,
        }
        item_by_id[item_id] = item
        normalized_items.append(item)

    if not normalized_items:
        raise CandidateIntakeError("at least one source item is required")
    normalized_items.sort(key=lambda row: row["item_id"])
    input_manifest_sha256 = _digest(normalized_items)

    generators = {}
    for row in bundle["candidate_generators"]:
        _exact_keys(row, {
            "generator_id", "method_name", "version", "code_revision",
            "config_sha256", "input_manifest_sha256", "output_sha256",
        }, "candidate generator")
        generator_id = _required_text(row["generator_id"], "generator_id", 200)
        if generator_id in generators:
            raise CandidateIntakeError("duplicate candidate generator")
        _required_text(row["method_name"], "method_name", 300)
        _required_text(row["version"], "generator version", 100)
        if not isinstance(row["code_revision"], str) or not _REVISION.fullmatch(row["code_revision"]):
            raise CandidateIntakeError("generator code_revision must be a full git object ID")
        for field in ("config_sha256", "input_manifest_sha256", "output_sha256"):
            if not isinstance(row[field], str) or not _HEX64.fullmatch(row[field]):
                raise CandidateIntakeError(f"{field} must be lowercase SHA-256")
        if row["input_manifest_sha256"] != input_manifest_sha256:
            raise CandidateIntakeError("candidate generators did not use the identical frozen input manifest")
        generators[generator_id] = row

    if len(generators) < 2:
        raise CandidateIntakeError("at least two candidate generators are required")

    pair_ids, paired_items = set(), set()
    outputs = {generator_id: [] for generator_id in generators}
    panel_pairs = []
    for row in bundle["pairs"]:
        _exact_keys(row, {
            "pair_id", "item_id", "candidate_a", "candidate_b",
            "generator_a_id", "generator_b_id",
        }, "candidate pair")
        pair_id = _required_text(row["pair_id"], "pair_id", 200)
        item_id = _required_text(row["item_id"], "item_id", 200)
        if pair_id in pair_ids or item_id in paired_items:
            raise CandidateIntakeError("pair IDs and paired source items must be unique")
        pair_ids.add(pair_id)
        paired_items.add(item_id)
        item = item_by_id.get(item_id)
        if item is None:
            raise CandidateIntakeError("candidate pair references unknown source item")
        generator_a_id = _required_text(row["generator_a_id"], "generator_a_id", 200)
        generator_b_id = _required_text(row["generator_b_id"], "generator_b_id", 200)
        generator_a = generators.get(generator_a_id)
        generator_b = generators.get(generator_b_id)
        if generator_a is None or generator_b is None or generator_a_id == generator_b_id:
            raise CandidateIntakeError("A/B candidates require two distinct registered generators")
        if (generator_a["code_revision"], generator_a["config_sha256"]) == (
            generator_b["code_revision"], generator_b["config_sha256"]
        ):
            raise CandidateIntakeError("A/B generators are the same code/configuration")
        candidate_a = _required_text(row["candidate_a"], "candidate_a", 5000)
        candidate_b = _required_text(row["candidate_b"], "candidate_b", 5000)
        if candidate_a not in item["raw_text"] or candidate_b not in item["raw_text"]:
            raise CandidateIntakeError("candidate unit must be an exact substring of the frozen source item")
        outputs[generator_a_id].append({"item_id": item_id, "candidate": candidate_a})
        outputs[generator_b_id].append({"item_id": item_id, "candidate": candidate_b})
        panel_pairs.append({
            "pair_id": pair_id,
            "context": item["context"],
            "candidate_a": candidate_a,
            "candidate_b": candidate_b,
        })

    if not panel_pairs:
        raise CandidateIntakeError("at least one paired candidate output is required")
    if paired_items != set(item_by_id):
        raise CandidateIntakeError("every frozen source item must have exactly one A/B pair")
    for generator_id, generator in generators.items():
        actual = _digest(sorted(outputs[generator_id], key=lambda row: row["item_id"]))
        if actual != generator["output_sha256"]:
            raise CandidateIntakeError(f"candidate output digest mismatch: {generator_id}")
        if not outputs[generator_id]:
            raise CandidateIntakeError(f"generator has no candidate outputs: {generator_id}")

    return {
        "schema": SCHEMA,
        "input_manifest_sha256": input_manifest_sha256,
        "source_artifact_count": len(artifacts),
        "source_item_count": len(normalized_items),
        "source_family_count": len({row["source_family_id"] for row in normalized_items if row["lineage_status"] == "KNOWN"}),
        "unknown_lineage_item_count": sum(
            row["lineage_status"] == "UNKNOWN" for row in normalized_items
        ),
        "candidate_generator_count": len(generators),
        "paired_item_count": len(panel_pairs),
        "candidate_pairs": panel_pairs,
        "rights_claims_independently_verified": False,
        "linguistic_correctness_established": False,
        "final_heldout_accessed": False,
    }
