"""Candidate-inventory sensitivity diagnostics for SEG-11 edit alignment.

Only candidate inventories and target strings are passed to the enumerator.
Expected spans are evaluator-only annotations applied after enumeration.
"""
from experiments.segmentation11_edit_alignment_hypotheses import enumerate_edit_hypotheses

CASES = (
    {"id":"exact-single","target":"青石桥","candidates":("青石桥",),"expected":(0,3),"family":"single"},
    {"id":"full-span-matched-length","target":"青石桥","candidates":("青石桥","青松桥","青云桥"),"expected":(0,3),"family":"matched_length"},
    {"id":"full-span-length-imbalanced","target":"青石桥","candidates":("青石桥","青石松桥","青松石桥"),"expected":(0,3),"family":"length_imbalanced"},
    {"id":"partial-span-matched-length","target":"青桥","candidates":("青石桥","青松桥","青云桥"),"expected":(0,2),"family":"matched_length"},
    {"id":"low-coverage-length-imbalanced","target":"青石桥","candidates":("青石桥","青云桥山","青松云桥"),"expected":(0,3),"family":"length_imbalanced"},
)


def run_inventory_sensitivity() -> dict:
    rows=[]
    for case in CASES:
        result=enumerate_edit_hypotheses(case["candidates"], {case["id"]:case["target"]})
        target=result["targets"][case["id"]]
        start,end=case["expected"]
        on_span=[h for h in target["hypotheses"] if (h["start"],h["end"])==(start,end)]
        rows.append({
            "id":case["id"],"family":case["family"],"target":case["target"],
            "candidate_inventory":list(case["candidates"]),
            "candidate_lengths":[len(x) for x in case["candidates"]],
            "expected_span":{"start":start,"end":end,"surface":case["target"][start:end]},
            "expected_span_recovered":bool(on_span),
            "expected_span_candidates":[h["candidate"] for h in on_span],
            "expected_span_candidate_ranks":[{"candidate":h["candidate"],"rank":h["inspection_rank"],
                "normalized_lcs_similarity":h["normalized_lcs_similarity"]} for h in on_span],
            "top_rank_count":sum(h["inspection_rank"]==1 for h in target["hypotheses"]),
            "hypothesis_count":len(target["hypotheses"]),
            "distinct_candidate_count":len({h["candidate"] for h in target["hypotheses"]}),
            "all_hypotheses_retained":True,
        })
    return {
        "schema":"NCA-SEG11-CANDIDATE-INVENTORY-SENSITIVITY-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "minimum_candidate_coverage":2/3,"minimum_target_coverage":2/3,
        "expected_spans_passed_to_enumerator":False,
        "selection":"NONE_ALL_HYPOTHESES_RETAINED",
        "cases":rows,
        "claim_boundary":"INVENTORY_SENSITIVITY_ONLY_NOT_LINGUISTIC_CORRECTNESS",
    }
