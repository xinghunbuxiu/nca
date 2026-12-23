"""Append-only hypothesis-version lineage; identity transitions never create evidence."""
from __future__ import annotations

from datetime import datetime
from collections import defaultdict, deque

SCHEMA = "NCA-SEG11-HYPOTHESIS-LINEAGE-01"
KINDS = {"REVISION", "SPLIT", "MERGE", "RESTRUCTURE"}


def _time(value):
    if not isinstance(value, str) or not value:
        raise ValueError("timestamp must be a non-empty timezone-aware ISO-8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp must be valid timezone-aware ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")
    return parsed


def audit_hypothesis_lineage(hypothesis_versions, transitions, identity_audit=None):
    """Validate immutable hypothesis versions and explicit evolution edges.

    A version node is immutable. REVISION preserves the logical hypothesis ID and
    increments its version number. SPLIT/MERGE/RESTRUCTURE create explicit lineage
    edges between logical hypothesis identities. No occurrence or evidence row is
    copied, moved, or counted by this module.
    """
    versions = {}
    logical_ids = set()
    logical_version_pairs = set()
    for raw in hypothesis_versions:
        row = dict(raw)
        vid, hid, number = row.get("hypothesis_version_id"), row.get("hypothesis_id"), row.get("version")
        if not isinstance(vid, str) or not vid or vid in versions:
            raise ValueError("hypothesis_version_id must be unique and non-empty")
        if not isinstance(hid, str) or not hid:
            raise ValueError("hypothesis_id must be non-empty")
        if type(number) is not int or number < 1:
            raise ValueError("hypothesis version must be a positive integer")
        pair = (hid, number)
        if pair in logical_version_pairs:
            raise ValueError("logical hypothesis version number must be unique")
        logical_version_pairs.add(pair)
        created = _time(row.get("created_at"))
        versions[vid] = {"hypothesis_version_id": vid, "hypothesis_id": hid,
                         "version": number, "created_at": created}
        logical_ids.add(hid)

    edges = defaultdict(set)
    incoming = defaultdict(set)
    transition_ids = set()
    source_transition_owner = {}
    target_transition_owner = {}
    normalized = []
    for raw in transitions:
        row = dict(raw)
        tid, kind = row.get("transition_id"), row.get("kind")
        src, dst = row.get("from_version_ids"), row.get("to_version_ids")
        if not isinstance(tid, str) or not tid or tid in transition_ids:
            raise ValueError("transition_id must be unique and non-empty")
        if kind not in KINDS:
            raise ValueError("unsupported hypothesis transition kind")
        if not isinstance(src, list) or not src or len(set(src)) != len(src):
            raise ValueError("from_version_ids must be a non-empty unique list")
        if not isinstance(dst, list) or not dst or len(set(dst)) != len(dst):
            raise ValueError("to_version_ids must be a non-empty unique list")
        if any(x not in versions for x in src + dst):
            raise ValueError("transition references unknown hypothesis version")
        if set(src) & set(dst):
            raise ValueError("hypothesis version cannot transition to itself")
        if kind == "REVISION":
            if len(src) != 1 or len(dst) != 1:
                raise ValueError("REVISION requires one source and one target version")
            a, b = versions[src[0]], versions[dst[0]]
            if a["hypothesis_id"] != b["hypothesis_id"] or b["version"] != a["version"] + 1:
                raise ValueError("REVISION must preserve hypothesis_id and increment version by one")
        elif kind == "SPLIT":
            if len(src) != 1 or len(dst) < 2:
                raise ValueError("SPLIT requires one source and at least two target versions")
            if any(versions[x]["hypothesis_id"] == versions[src[0]]["hypothesis_id"] for x in dst):
                raise ValueError("SPLIT targets must introduce distinct hypothesis identities")
        elif kind == "MERGE":
            if len(src) < 2 or len(dst) != 1:
                raise ValueError("MERGE requires at least two source and one target version")
            if versions[dst[0]]["hypothesis_id"] in {versions[x]["hypothesis_id"] for x in src}:
                raise ValueError("MERGE target must introduce a new hypothesis identity")
        else:
            if len(src) < 2 or len(dst) < 2:
                raise ValueError("RESTRUCTURE requires at least two source and target versions")
            source_ids = {versions[x]["hypothesis_id"] for x in src}
            target_ids = {versions[x]["hypothesis_id"] for x in dst}
            if source_ids & target_ids:
                raise ValueError("RESTRUCTURE must create new target hypothesis identities")
            if len(target_ids) != len(dst):
                raise ValueError("RESTRUCTURE targets must have distinct logical hypothesis identities")

        # Immutable versions have one evolution event at most on each side.
        # This prevents forks and multiple origins from being collapsed into
        # an ambiguous active-leaf projection.
        if any(x in source_transition_owner for x in src):
            raise ValueError("hypothesis version cannot have multiple outgoing transitions")
        if any(x in target_transition_owner for x in dst):
            raise ValueError("hypothesis version cannot have multiple incoming transitions")

        timestamp = _time(row.get("timestamp"))
        if any(timestamp <= versions[x]["created_at"] for x in src):
            raise ValueError("transition must occur after every source version was created")
        if any(timestamp > versions[x]["created_at"] for x in dst):
            raise ValueError("target version cannot predate its transition")
        for a in src:
            for b in dst:
                edges[a].add(b)
                incoming[b].add(a)
        for x in src:
            source_transition_owner[x] = tid
        for x in dst:
            target_transition_owner[x] = tid
        transition_ids.add(tid)
        normalized.append({"transition_id": tid, "kind": kind,
                           "from_version_ids": sorted(src), "to_version_ids": sorted(dst),
                           "timestamp": timestamp.isoformat(),
                           "rationale": row.get("rationale", "")})

    by_logical = defaultdict(list)
    for vid, row in versions.items():
        by_logical[row["hypothesis_id"]].append((row["version"], vid))
    for hid, rows in by_logical.items():
        numbers = sorted(number for number, _ in rows)
        if numbers != list(range(1, max(numbers) + 1)):
            raise ValueError("hypothesis version sequence must be contiguous from version one")
        for number, vid in rows:
            parents = incoming[vid]
            if number == 1 and any(
                versions[parent]["hypothesis_id"] == hid for parent in parents
            ):
                raise ValueError("version one cannot have a same-hypothesis predecessor")
            if number > 1:
                expected_parent = {
                    parent for parent in parents
                    if versions[parent]["hypothesis_id"] == hid
                    and versions[parent]["version"] == number - 1
                }
                if len(expected_parent) != 1 or len(parents) != 1:
                    raise ValueError("every revised version requires exactly one prior-version predecessor")

    state = {}
    def visit(node):
        if state.get(node) == 1:
            raise ValueError("hypothesis lineage cycle detected")
        if state.get(node) == 2:
            return
        state[node] = 1
        for child in sorted(edges[node]):
            visit(child)
        state[node] = 2
    for vid in sorted(versions):
        visit(vid)

    descendants = {}
    for origin in sorted(versions):
        found, queue = set(), deque(sorted(edges[origin]))
        while queue:
            current = queue.popleft()
            if current in found:
                continue
            found.add(current)
            queue.extend(sorted(edges[current]))
        descendants[origin] = sorted(found)

    association_check = "NOT_PROVIDED"
    if identity_audit is not None:
        if identity_audit.get("schema") != "NCA-SEG11-HYPOTHESIS-IDENTITY-01":
            raise ValueError("unsupported hypothesis identity audit")
        projection = identity_audit.get("semantic_hypothesis_projection", {})
        known = {row["hypothesis_id"] for row in versions.values()}
        unknown = sorted(set(projection) - known)
        if unknown:
            raise ValueError("accepted identity projection references hypothesis without a version")
        association_check = "ACCEPTED_HYPOTHESIS_IDS_HAVE_VERSION_NODES"

    ordered = sorted(versions.values(), key=lambda x: (x["hypothesis_id"], x["version"], x["hypothesis_version_id"]))
    return {
        "schema": SCHEMA,
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "versions": [{"hypothesis_version_id": x["hypothesis_version_id"],
                      "hypothesis_id": x["hypothesis_id"], "version": x["version"],
                      "created_at": x["created_at"].isoformat(),
                      "parent_version_ids": sorted(incoming[x["hypothesis_version_id"]]),
                      "descendant_version_ids": descendants[x["hypothesis_version_id"]],
                      "active_leaf": not bool(edges[x["hypothesis_version_id"]])}
                     for x in ordered],
        "transitions": sorted(normalized, key=lambda x: (x["timestamp"], x["transition_id"])),
        "identity_projection_check": association_check,
        "totals": {
            "hypothesis_version_count": len(versions),
            "logical_hypothesis_count": len(logical_ids),
            "transition_count": len(normalized),
            "revision_count": sum(x["kind"] == "REVISION" for x in normalized),
            "split_count": sum(x["kind"] == "SPLIT" for x in normalized),
            "merge_count": sum(x["kind"] == "MERGE" for x in normalized),
            "restructure_count": sum(x["kind"] == "RESTRUCTURE" for x in normalized),
            "active_leaf_version_count": sum(not edges[x] for x in versions),
            "independent_evidence_added": 0,
            "occurrences_created_or_duplicated": 0,
        },
        "invariants": {
            "version_nodes_are_unique_and_immutable": len(versions) == len(ordered),
            "all_transitions_reference_known_versions": True,
            "revision_preserves_logical_identity_and_increments_version": all(
                x["kind"] != "REVISION" or
                (versions[x["from_version_ids"][0]]["hypothesis_id"] == versions[x["to_version_ids"][0]]["hypothesis_id"]
                 and versions[x["to_version_ids"][0]]["version"] == versions[x["from_version_ids"][0]]["version"] + 1)
                for x in normalized),
            "split_merge_restructure_are_explicit": True,
            "lineage_is_acyclic": True,
            "historical_versions_are_preserved": len(versions) == len(ordered),
            "identity_transitions_add_no_evidence": True,
            "identity_transitions_do_not_duplicate_occurrences": True,
        },
        "claim_boundary": "HYPOTHESIS_VERSION_LINEAGE_GOVERNANCE_ONLY_NOT_SEMANTIC_TRUTH_OR_LINGUISTIC_VALIDITY",
    }
