"""Evidence links between surface dialogue-act cues and explicit resolvers.

This module does not infer pragmatic relations. It only records a correction link
when the existing correction resolver supplies a unique, evidence-backed target.
"""
from __future__ import annotations


def link_dialogue_act_evidence(
    cue_trace: dict,
    correction_resolution: dict,
) -> dict:
    """Link correction cues to resolver evidence without guessing ambiguous targets."""
    if not isinstance(cue_trace, dict) or not isinstance(correction_resolution, dict):
        raise TypeError("cue_trace and correction_resolution must be dictionaries")
    cues = cue_trace.get("cues", [])
    if not isinstance(cues, list):
        raise ValueError("cue_trace.cues must be a list")

    correction_cues = [cue for cue in cues
                       if isinstance(cue, dict) and cue.get("label") == "CORRECTION"]
    relations = []
    for cue in correction_cues:
        status = correction_resolution.get("status", "NOT_APPLICABLE")
        relation = {
            "relation_type": "CORRECTS",
            "cue_span": {
                "start": cue.get("start"),
                "end": cue.get("end"),
                "matched_text": cue.get("matched_text"),
                "rule_id": cue.get("rule_id"),
            },
            "basis": "explicit_correction_resolver",
        }
        if status == "UNIQUE":
            required = ("target_source", "target_evidence", "subject", "relation")
            if all(isinstance(correction_resolution.get(key), str)
                   and correction_resolution[key].strip() for key in required):
                relation.update({
                    "status": "RESOLVED",
                    "target": {
                        "source_id": correction_resolution["target_source"],
                        "evidence": correction_resolution["target_evidence"],
                        "subject": correction_resolution["subject"],
                        "relation": correction_resolution["relation"],
                    },
                })
            else:
                relation["status"] = "INVALID_RESOLVER_EVIDENCE"
        elif status == "AMBIGUOUS":
            candidates = correction_resolution.get("candidate_sources", [])
            relation.update({
                "status": "AMBIGUOUS",
                "candidate_sources": sorted({
                    item for item in candidates
                    if isinstance(item, str) and item.strip()
                }) if isinstance(candidates, list) else [],
            })
        elif status == "INCOMPLETE":
            relation["status"] = "NEEDS_REPLACEMENT"
        elif status == "NOT_FOUND":
            relation["status"] = "TARGET_NOT_FOUND"
        else:
            relation["status"] = "UNRESOLVED"
        relations.append(relation)

    return {
        "schema_version": 1,
        "status": "NO_CORRECTION_CUE" if not correction_cues else (
            "LINKED" if any(item["status"] == "RESOLVED" for item in relations)
            else "UNRESOLVED"
        ),
        "relations": relations,
        "interpretation": (
            "explicit evidence links only; cue presence alone is not a semantic "
            "correction judgment"
        ),
    }



def bind_replacement_evidence(
    relation_trace: dict,
    replacement_source: str,
    replacement_evidence: str,
) -> dict:
    """Return a detached trace bound to the accepted replacement observation."""
    from copy import deepcopy

    if not isinstance(relation_trace, dict):
        raise TypeError("relation_trace must be a dictionary")
    if not isinstance(replacement_source, str) or not replacement_source.strip():
        raise ValueError("replacement_source must be a non-empty string")
    if not isinstance(replacement_evidence, str) or not replacement_evidence.strip():
        raise ValueError("replacement_evidence must be a non-empty string")
    result = deepcopy(relation_trace)
    for relation in result.get("relations", []):
        if relation.get("status") == "RESOLVED":
            relation["replacement"] = {
                "source_id": replacement_source,
                "evidence": replacement_evidence,
            }
    return result
