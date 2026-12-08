"""Explicit evidence provenance grouping; never infers true independence.

Items with the same declared provenance root or a derivation path are grouped
together. Distinct groups are only declared separate: this module cannot detect
hidden shared data, copied content, or undisclosed upstream model dependence.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


class EvidenceProvenanceError(ValueError):
    pass


def group_evidence_provenance(items: list[dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(items, list):
        raise EvidenceProvenanceError("evidence items must be a list")
    by_id: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise EvidenceProvenanceError(f"evidence[{index}] must be an object")
        if set(item) != {"evidence_id", "provenance_root", "derived_from"}:
            raise EvidenceProvenanceError(f"evidence[{index}] has invalid fields")
        evidence_id = item["evidence_id"]
        root = item["provenance_root"]
        parents = item["derived_from"]
        for name, value in (("evidence_id", evidence_id), ("provenance_root", root)):
            if not isinstance(value, str) or not value.strip():
                raise EvidenceProvenanceError(f"evidence[{index}].{name} must be non-empty text")
        if not isinstance(parents, list) or any(
            not isinstance(value, str) or not value.strip() for value in parents
        ):
            raise EvidenceProvenanceError(f"evidence[{index}].derived_from must be text IDs")
        if len(parents) != len(set(parents)):
            raise EvidenceProvenanceError(f"evidence[{index}].derived_from contains duplicates")
        if evidence_id in by_id:
            raise EvidenceProvenanceError(f"duplicate evidence_id: {evidence_id}")
        if evidence_id in parents:
            raise EvidenceProvenanceError(f"evidence cannot derive from itself: {evidence_id}")
        by_id[evidence_id] = {"evidence_id": evidence_id,
                              "provenance_root": root, "derived_from": list(parents)}

    for evidence_id, item in by_id.items():
        for parent in item["derived_from"]:
            if parent not in by_id:
                raise EvidenceProvenanceError(
                    f"unknown derived_from evidence ID {parent!r} referenced by {evidence_id!r}"
                )

    # Reject cyclic derivation lineage before computing connected components.
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(evidence_id: str) -> None:
        if evidence_id in visiting:
            raise EvidenceProvenanceError(f"derivation cycle detected at {evidence_id}")
        if evidence_id in visited:
            return
        visiting.add(evidence_id)
        for parent in by_id[evidence_id]["derived_from"]:
            visit(parent)
        visiting.remove(evidence_id)
        visited.add(evidence_id)

    for evidence_id in sorted(by_id):
        visit(evidence_id)

    parent = {evidence_id: evidence_id for evidence_id in by_id}

    def find(value: str) -> str:
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    def union(left: str, right: str) -> None:
        a, b = find(left), find(right)
        if a != b:
            low, high = sorted((a, b))
            parent[high] = low

    roots: dict[str, list[str]] = {}
    for evidence_id, item in by_id.items():
        roots.setdefault(item["provenance_root"], []).append(evidence_id)
    for members in roots.values():
        for evidence_id in members[1:]:
            union(members[0], evidence_id)
    for evidence_id, item in by_id.items():
        for ancestor in item["derived_from"]:
            union(evidence_id, ancestor)

    components: dict[str, list[str]] = {}
    for evidence_id in sorted(by_id):
        components.setdefault(find(evidence_id), []).append(evidence_id)

    groups = []
    evidence_to_group = {}
    for members in sorted(components.values(), key=lambda values: values[0]):
        roots_in_group = sorted({by_id[item]["provenance_root"] for item in members})
        group_material = json.dumps(members, ensure_ascii=False, separators=(",", ":")).encode()
        group_id = "prov-group:" + hashlib.sha256(group_material).hexdigest()
        status = "SHARED_PROVENANCE" if len(members) > 1 else "DECLARED_SEPARATE_UNVERIFIED"
        groups.append({
            "group_id": group_id,
            "evidence_ids": members,
            "declared_provenance_roots": roots_in_group,
            "independence_status": status,
        })
        for evidence_id in members:
            evidence_to_group[evidence_id] = group_id

    return {
        "groups": groups,
        "evidence_to_group": evidence_to_group,
        "evidence_count": len(by_id),
        "declared_group_count": len(groups),
        "distinct_groups_are_proven_independent": False,
        "limitations": [
            "Different declared provenance roots are not proof of actual independence.",
            "Hidden shared sources, copied content, and undisclosed upstream model dependence are not detected.",
            "Group counts are lineage diagnostics, not evidence weights or truth probabilities.",
        ],
    }
