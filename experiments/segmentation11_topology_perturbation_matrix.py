"""Factorial audit separating text, inventory, lineage, and context perturbations."""
from __future__ import annotations
from itertools import product
from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network
from experiments.segmentation11_evidence_accounting import account_independent_evidence

FACTORS = {
    "observation_content": ("BASE", "EXPANDED"),
    "candidate_inventory": ("FULL", "RESTRICTED"),
    "event_lineage": ("SHARED_ROOT", "INDEPENDENT_ROOTS"),
    "context": ("UNCHANGED", "CHANGED"),
    "root_source_diversity": ("SAME_SOURCE", "DISTINCT_SOURCES"),
}

def _rows(content, lineage, context, root_source_diversity):
    ctx = "scene-alpha" if context == "UNCHANGED" else "scene-beta"
    rows = [
        {"occurrence_id":"cloud-obs-1","candidate_id":"cand-cloud","surface":"云舟","start":0,"end":2,"observation_id":"obs-1","event_id":"evt-cloud-1","source_node_id":"source-a","timestamp":"2026-12-01T09:00:00Z","context":ctx},
        {"occurrence_id":"cloud-obs-2","candidate_id":"cand-cloud","surface":"云舟","start":0,"end":2,"observation_id":"obs-2","event_id":"evt-cloud-2","source_node_id":"source-b","timestamp":"2026-12-02T09:00:00Z","context":ctx},
        {"occurrence_id":"port-obs-1","candidate_id":"cand-port","surface":"舟港","start":1,"end":3,"observation_id":"obs-1","event_id":"evt-port-1","source_node_id":"source-a","timestamp":"2026-12-01T09:00:00Z","context":ctx},
    ]
    if content == "EXPANDED":
        rows.append({"occurrence_id":"bay-obs-1","candidate_id":"cand-bay","surface":"港湾","start":2,"end":4,"observation_id":"obs-1","event_id":"evt-bay-1","source_node_id":"source-a","timestamp":"2026-12-01T09:00:00Z","context":ctx})
    if root_source_diversity == "SAME_SOURCE":
        rows[1]["source_node_id"] = "source-a"
    if lineage == "SHARED_ROOT":
        rows[1]["derived_from_event_id"] = "evt-cloud-1"
    return rows

def _sig(edge, by_id):
    left, right = by_id[edge["source"]], by_id[edge["target"]]
    a, b = (left["candidate_id"],left["surface"]), (right["candidate_id"],right["surface"])
    if not edge["directed"] and edge["relation"] != "partial_overlap" and b < a:
        a,b=b,a
    return (edge["relation"],a,b)

def _freeze(value):
    if isinstance(value,dict): return tuple((k,_freeze(v)) for k,v in sorted(value.items()))
    if isinstance(value,list): return tuple(_freeze(v) for v in value)
    return value

def _run_case(case):
    rows = _rows(case["observation_content"],case["event_lineage"],case["context"],case["root_source_diversity"])
    inventory = {"cand-cloud","cand-port","cand-bay"} if case["candidate_inventory"]=="FULL" else {"cand-cloud"}
    eligible = [r for r in rows if r["candidate_id"] in inventory]
    graph = build_candidate_relationship_network(eligible)
    by_id = {r["occurrence_id"]:r for r in eligible}
    signatures = sorted({_sig(e,by_id) for e in graph["edges"]})
    evidence = account_independent_evidence(rows)["candidate_support"]["cand-cloud"]
    return {
        "case_id":case["case_id"],"factors":{k:case[k] for k in FACTORS},
        "raw_occurrence_ids":sorted(r["occurrence_id"] for r in rows),
        "eligible_occurrence_ids":sorted(r["occurrence_id"] for r in eligible),
        "excluded_occurrence_ids":sorted(r["occurrence_id"] for r in rows if r not in eligible),
        "relation_signatures":[{"relation":s[0],"source_candidate_id":s[1][0],"source_surface":s[1][1],"target_candidate_id":s[2][0],"target_surface":s[2][1]} for s in signatures],
        "relation_count":len(signatures),"relation_types":sorted({s[0] for s in signatures}),
        "evidence":{"cloud_occurrence_count":evidence["occurrence_count"],"cloud_unique_event_count":evidence["unique_event_count"],"cloud_independent_root_event_count":evidence["independent_root_event_count"],"cloud_independent_root_event_ids":evidence["independent_root_event_ids"],"cloud_independent_source_node_count":evidence["independent_source_node_count"],"cloud_independent_source_node_ids":evidence["independent_source_node_ids"],"cloud_ambiguous_root_source_event_ids":evidence["independent_source_identity_ambiguous_root_event_ids"]},
        "provenance":[{"occurrence_id":r["occurrence_id"],"observation_id":r["observation_id"],"event_id":r["event_id"],"source_node_id":r["source_node_id"],"timestamp":r["timestamp"],"context":r["context"],"derived_from_event_id":r.get("derived_from_event_id")} for r in rows],
    }

def audit_topology_perturbation_matrix():
    cases=[]
    for i,values in enumerate(product(*(FACTORS[k] for k in FACTORS)),1):
        c={"case_id":f"factorial-{i:02d}"}; c.update(dict(zip(FACTORS,values))); cases.append(c)
    results=[_run_case(c) for c in cases]
    indexed={tuple(r["factors"][k] for k in FACTORS):r for r in results}
    contrasts=[]
    for factor,levels in FACTORS.items():
        others=[k for k in FACTORS if k!=factor]
        for values in product(*(FACTORS[k] for k in others)):
            fixed=dict(zip(others,values))
            low_key=tuple(levels[0] if k==factor else fixed[k] for k in FACTORS)
            high_key=tuple(levels[1] if k==factor else fixed[k] for k in FACTORS)
            low,high=indexed[low_key],indexed[high_key]
            a={_freeze(x) for x in low["relation_signatures"]}; b={_freeze(x) for x in high["relation_signatures"]}
            lr=low["evidence"]["cloud_independent_root_event_count"]; hr=high["evidence"]["cloud_independent_root_event_count"]
            ls=low["evidence"]["cloud_independent_source_node_count"]; hs=high["evidence"]["cloud_independent_source_node_count"]
            contrasts.append({"factor":factor,"from_level":levels[0],"to_level":levels[1],"held_constant_factors":fixed,
                "from_case_id":low["case_id"],"to_case_id":high["case_id"],
                "added_relation_signatures":sorted(b-a),"removed_relation_signatures":sorted(a-b),
                "relation_topology_changed":a!=b,"from_cloud_independent_roots":lr,"to_cloud_independent_roots":hr,
                "independent_root_count_changed":lr!=hr,"from_cloud_independent_sources":ls,"to_cloud_independent_sources":hs,"independent_source_count_changed":ls!=hs})
    # Pairwise interactions: compare the effect of factor A at both levels of B,
    # while holding the remaining three factors fixed. Effects retain exact relation
    # additions/removals and independent-root deltas; no scalar score is formed.
    interactions=[]
    for index_a, (factor_a, levels_a) in enumerate(FACTORS.items()):
        for factor_b, levels_b in list(FACTORS.items())[index_a+1:]:
            remaining=[k for k in FACTORS if k not in (factor_a,factor_b)]
            for values in product(*(FACTORS[k] for k in remaining)):
                fixed=dict(zip(remaining,values))
                effects=[]
                for level_b in levels_b:
                    low_key=tuple(
                        levels_a[0] if k==factor_a else
                        level_b if k==factor_b else fixed[k]
                        for k in FACTORS
                    )
                    high_key=tuple(
                        levels_a[1] if k==factor_a else
                        level_b if k==factor_b else fixed[k]
                        for k in FACTORS
                    )
                    low,high=indexed[low_key],indexed[high_key]
                    before={_freeze(x) for x in low["relation_signatures"]}
                    after={_freeze(x) for x in high["relation_signatures"]}
                    root_delta=(
                        high["evidence"]["cloud_independent_root_event_count"]
                        - low["evidence"]["cloud_independent_root_event_count"]
                    )
                    source_delta=(
                        high["evidence"]["cloud_independent_source_node_count"]
                        - low["evidence"]["cloud_independent_source_node_count"]
                    )
                    effects.append({
                        "condition_factor":factor_b,
                        "condition_level":level_b,
                        "from_case_id":low["case_id"],
                        "to_case_id":high["case_id"],
                        "added_relation_signatures":sorted(after-before),
                        "removed_relation_signatures":sorted(before-after),
                        "relation_topology_changed":before!=after,
                        "independent_root_count_delta":root_delta,
                        "independent_source_count_delta":source_delta,
                    })
                effect_low,effect_high=effects
                signature_low=(
                    tuple(effect_low["added_relation_signatures"]),
                    tuple(effect_low["removed_relation_signatures"]),
                    effect_low["relation_topology_changed"],
                    effect_low["independent_root_count_delta"],
                    effect_low["independent_source_count_delta"],
                )
                signature_high=(
                    tuple(effect_high["added_relation_signatures"]),
                    tuple(effect_high["removed_relation_signatures"]),
                    effect_high["relation_topology_changed"],
                    effect_high["independent_root_count_delta"],
                    effect_high["independent_source_count_delta"],
                )
                interactions.append({
                    "factor_a":factor_a,"factor_b":factor_b,
                    "held_constant_factors":fixed,
                    "effect_of_a_when_b_at_low":effect_low,
                    "effect_of_a_when_b_at_high":effect_high,
                    "interaction_detected":signature_low!=signature_high,
                    "interaction_dimensions":{
                        "relation_additions_or_removals_differ":(
                            signature_low[:2]!=signature_high[:2]
                        ),
                        "topology_change_flag_differs":(
                            signature_low[2]!=signature_high[2]
                        ),
                        "independent_root_delta_differs":(
                            signature_low[3]!=signature_high[3]
                        ),
                        "independent_source_count_delta_differs":(
                            signature_low[4]!=signature_high[4]
                        ),
                    },
                })

    return {
        "schema":"NCA-SEG11-TOPOLOGY-PERTURBATION-MATRIX-02",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FACTORIAL_FIXTURE",
        "design":{"factor_count":len(FACTORS),"levels_per_factor":2,"case_count":len(results),"contrast_count":len(contrasts),"pairwise_interaction_count":len(interactions),
                  "factors":{k:list(v) for k,v in FACTORS.items()},"comparison_rule":"ONE_FACTOR_CHANGED_ALL_OTHER_FACTORS_HELD_CONSTANT"},
        "cases":results,"one_factor_contrasts":contrasts,"pairwise_interactions":interactions,
        "interpretation_policy":{"topology":"RELATION_SIGNATURES_ONLY_NO_COMPOSITE_SCORE",
            "evidence":"ROOT_EVENT_LINEAGE_COUNT_REPORTED_SEPARATELY_FROM_GRAPH_TOPOLOGY",
            "inventory":"EXCLUDED_OCCURRENCES_RETAINED_IN_RAW_PROVENANCE",
            "context":"CONTEXT_RECORDED_BUT_NOT_USED_AS_RELATION_PREDICATE",
            "absence":"NOT_OBSERVED_IN_A_VIEW_IS_NOT_PROOF_OF_STRUCTURAL_DISAPPEARANCE",
            "selection":"NO_WINNER_NO_MERGE_NO_SEGMENTATION_PATH"},
        "claim_boundary":"CONTROLLED_FACTOR_EFFECTS_ON_AUTHORED_FIXTURE_ONLY_NOT_NATURAL_LANGUAGE_OR_SEMANTIC_VALIDITY",
    }
