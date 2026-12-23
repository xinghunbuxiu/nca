"""Path-aware incompatibility graph for accepted hypothesis span assignments.

The audit counts complete accepted-only coverage paths that can include each
competing arc. Overlapping arcs cannot coexist on one path. It never selects
or ranks a path or hypothesis.
"""
from __future__ import annotations

from collections import defaultdict

SCHEMA = "NCA-SEG11-PATH-COMPETITION-01"


def _path_counts(length, arcs):
    outgoing = defaultdict(list)
    for arc in arcs:
        outgoing[arc["start"]].append((arc["end"], arc["occurrence_id"]))
    for offset in range(length):
        outgoing[offset].append((offset + 1, None))
    forward = [0] * (length + 1)
    forward[0] = 1
    for offset in range(length):
        for end, _ in outgoing[offset]:
            forward[end] += forward[offset]
    backward = [0] * (length + 1)
    backward[length] = 1
    for offset in range(length - 1, -1, -1):
        backward[offset] = sum(backward[end] for end, _ in outgoing[offset])
    total = forward[length]
    through = {
        arc["occurrence_id"]: forward[arc["start"]] * backward[arc["end"]]
        for arc in arcs
    }
    return total, through


def audit_path_competition(path_lattice, identity_audit):
    if path_lattice.get("schema") != "NCA-SEG11-CANDIDATE-PATH-LATTICE-01":
        raise ValueError("unsupported candidate path-lattice schema")
    if identity_audit.get("schema") != "NCA-SEG11-HYPOTHESIS-IDENTITY-01":
        raise ValueError("unsupported hypothesis identity audit")
    associations = identity_audit.get("associations")
    if not isinstance(associations, list):
        raise ValueError("identity association audit is missing")

    occurrence_hypotheses = defaultdict(set)
    accepted_rows = {}
    for row in associations:
        if row.get("lifecycle_state") != "ACCEPTED":
            continue
        hid, cid, assigned = row.get("hypothesis_id"), row.get("candidate_id"), row.get("occurrence_ids")
        if not isinstance(hid, str) or not hid or not isinstance(cid, str) or not cid:
            raise ValueError("accepted hypothesis identity is malformed")
        if not isinstance(assigned, list) or not assigned or any(not isinstance(oid, str) or not oid for oid in assigned) or len(set(assigned)) != len(assigned):
            raise ValueError("accepted hypothesis occurrence assignments are malformed")
        for oid in assigned:
            accepted_rows.setdefault(oid, set()).add((hid, cid))
            occurrence_hypotheses[oid].add(hid)

    expected_projection = {}
    for oid, identities in accepted_rows.items():
        for hid, cid in identities:
            bucket = expected_projection.setdefault(hid, {"candidate_ids": set(), "occurrence_ids": set()})
            bucket["candidate_ids"].add(cid)
            bucket["occurrence_ids"].add(oid)
    normalized_projection = {
        hid: {"candidate_ids": sorted(value["candidate_ids"]), "occurrence_ids": sorted(value["occurrence_ids"])}
        for hid, value in sorted(expected_projection.items())
    }
    if identity_audit.get("semantic_hypothesis_projection") != normalized_projection:
        raise ValueError("semantic hypothesis projection does not match accepted association rows")

    output = []
    total_path_count = 0
    found_occurrences = set()
    seen_observations = set()
    lattices = path_lattice.get("lattices")
    if not isinstance(lattices, list):
        raise ValueError("path lattice observations are missing")
    for lattice in lattices:
        observation_id = lattice.get("observation_id")
        source = lattice.get("source_text_snapshot")
        if not isinstance(observation_id, str) or not observation_id or not isinstance(source, str):
            raise ValueError("path lattice observation or source snapshot is malformed")
        if observation_id in seen_observations:
            raise ValueError("duplicate observation ID in path lattice")
        seen_observations.add(observation_id)
        candidate_arcs = lattice.get("candidate_arcs")
        if not isinstance(candidate_arcs, list):
            raise ValueError("candidate arcs are missing from path lattice")
        arcs_by_id = {}
        for arc in candidate_arcs:
            if not isinstance(arc, dict):
                raise ValueError("candidate arc must be an object")
            oid = arc.get("occurrence_id")
            start, end = arc.get("start"), arc.get("end")
            if (not isinstance(oid, str) or not oid or type(start) is not int or type(end) is not int
                    or start < 0 or end <= start or end > len(source)
                    or arc.get("source_text_snapshot") != source
                    or arc.get("surface") != source[start:end]
                    or not isinstance(arc.get("lifecycle_states"), list)):
                raise ValueError("candidate arc does not match exact source snapshot and span")
            if oid in arcs_by_id or oid in found_occurrences:
                raise ValueError("duplicate occurrence arc across path lattices")
            arcs_by_id[oid] = arc
            found_occurrences.add(oid)
            for _, candidate_id in accepted_rows.get(oid, set()):
                if arc.get("candidate_id") != candidate_id:
                    raise ValueError("accepted hypothesis assignment candidate does not match path arc")

        # The path space is defined by every accepted lattice arc, whether or
        # not it has an accepted semantic-hypothesis assignment.
        eligible = [arc for arc in arcs_by_id.values()
                    if "ACCEPTED" in arc.get("lifecycle_states", [])]
        total, through = _path_counts(len(source), eligible)
        total_path_count += total
        assigned_here = []
        for arc in eligible:
            for hid in sorted(occurrence_hypotheses.get(arc["occurrence_id"], set())):
                assigned_here.append((hid, arc))

        hypothesis_arcs = defaultdict(dict)
        for hid, arc in assigned_here:
            hypothesis_arcs[hid][arc["occurrence_id"]] = arc
        hypothesis_relations = []
        hypothesis_ids = sorted(hypothesis_arcs)
        for index, left_hid in enumerate(hypothesis_ids):
            for right_hid in hypothesis_ids[index + 1:]:
                left_map, right_map = hypothesis_arcs[left_hid], hypothesis_arcs[right_hid]
                shared = sorted(set(left_map) & set(right_map))
                overlaps, disjoint = [], []
                for left_oid, left_arc in sorted(left_map.items()):
                    for right_oid, right_arc in sorted(right_map.items()):
                        if left_oid == right_oid:
                            continue
                        a, b = left_arc["start"], left_arc["end"]
                        d, e = right_arc["start"], right_arc["end"]
                        if max(a, d) < min(b, e):
                            overlaps.append({"left_occurrence_id": left_oid, "right_occurrence_id": right_oid,
                                             "intersection_span": [max(a, d), min(b, e)]})
                        else:
                            disjoint.append({"left_occurrence_id": left_oid, "right_occurrence_id": right_oid})
                relation_types = []
                if shared:
                    relation_types.append("SHARED_OCCURRENCE_ASSIGNMENT_NOT_A_PATH_CONFLICT")
                if overlaps:
                    relation_types.append("MUTUALLY_EXCLUSIVE_OVERLAPPING_SPANS")
                if disjoint:
                    relation_types.append("COEXISTENCE_POSSIBLE_FOR_DISJOINT_SPANS")
                if relation_types:
                    hypothesis_relations.append({
                        "left_hypothesis_id": left_hid,
                        "right_hypothesis_id": right_hid,
                        "relation_types": relation_types,
                        "shared_occurrence_ids": shared,
                        "overlapping_occurrence_pairs": overlaps,
                        "disjoint_occurrence_pairs": disjoint,
                    })

        conflicts = []
        ordered = sorted(assigned_here, key=lambda item: (
            item[1]["start"], item[1]["end"], item[0], item[1]["occurrence_id"]
        ))
        for index, left in enumerate(ordered):
            for right in ordered[index + 1:]:
                left_hid, left_arc = left
                right_hid, right_arc = right
                if left_hid == right_hid or left_arc["occurrence_id"] == right_arc["occurrence_id"]:
                    continue
                start = max(left_arc["start"], right_arc["start"])
                end = min(left_arc["end"], right_arc["end"])
                if start >= end:
                    continue
                a, b = left_arc["start"], left_arc["end"]
                c, d = right_arc["start"], right_arc["end"]
                if a == c and b == d:
                    relation = "EQUAL"
                elif a <= c and b >= d:
                    relation = "CONTAINS"
                elif c <= a and d >= b:
                    relation = "CONTAINED_BY"
                else:
                    relation = "PARTIAL_OVERLAP"
                conflicts.append({
                    "left_hypothesis_id": left_hid,
                    "right_hypothesis_id": right_hid,
                    "left_occurrence_id": left_arc["occurrence_id"],
                    "right_occurrence_id": right_arc["occurrence_id"],
                    "relation": relation,
                    "intersection_span": [start, end],
                    "intersection_surface": source[start:end],
                    "left_arc_complete_path_count": through[left_arc["occurrence_id"]],
                    "right_arc_complete_path_count": through[right_arc["occurrence_id"]],
                    "joint_complete_path_count": 0,
                    "signal": "OVERLAPPING_ARCS_ARE_MUTUALLY_EXCLUSIVE_ON_A_SINGLE_PATH",
                })
        conflicts.sort(key=lambda row: (
            row["left_hypothesis_id"], row["right_hypothesis_id"],
            row["left_occurrence_id"], row["right_occurrence_id"]
        ))
        output.append({
            "observation_id": observation_id,
            "complete_accepted_coverage_path_count": total,
            "accepted_hypothesis_ids": sorted({hid for hid, _ in assigned_here}),
            "hypothesis_relations": hypothesis_relations,
            "competition_edges": conflicts,
            "selection": "NONE_NO_WINNER_NO_PREFERRED_PATH",
        })

    if found_occurrences.intersection(accepted_rows) != set(accepted_rows):
        raise ValueError("accepted hypothesis assignment references an occurrence absent from path lattice")

    return {
        "schema": SCHEMA,
        "evidence_class": "PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "observations": output,
        "totals": {
            "observation_count": len(output),
            "complete_accepted_coverage_path_count_sum": total_path_count,
            "competition_edge_count": sum(len(row["competition_edges"]) for row in output),
        },
        "path_semantics": "ACCEPTED_CANDIDATE_ARCS_PLUS_UNRESOLVED_SINGLE_CODEPOINT_COVERAGE_EDGES",
        "no_selection": True,
        "claim_boundary": "PATH_COMPATIBILITY_AND_MUTUAL_EXCLUSION_ONLY_NOT_LINGUISTIC_VALIDITY",
    }
