"""Controlled robustness matrix for SEG-11 alignment endpoint evidence.

All scenarios are authored probes. Expected spans are evaluator-only metadata;
the enumerator receives only frozen candidate strings and target text.
"""
from experiments.segmentation11_edit_alignment_hypotheses import enumerate_edit_hypotheses

CANDIDATES = ("青石桥", "青松桥", "云舟")
SCENARIOS = (
    {"id":"ctx-left-none","family":"context","target":"青石桥","expected":(0,3),"edit":"none"},
    {"id":"ctx-left-prefix","family":"context","target":"前缀青石桥","expected":(2,5),"edit":"left_context"},
    {"id":"ctx-right-suffix","family":"context","target":"青石桥后缀","expected":(0,3),"edit":"right_context"},
    {"id":"ctx-both","family":"context","target":"前缀青石桥后缀","expected":(2,5),"edit":"both_context"},
    {"id":"edit-insert-left","family":"edit_position","target":"新青石桥","expected":(0,4),"edit":"insertion_left"},
    {"id":"edit-insert-middle","family":"edit_position","target":"青石新桥","expected":(0,4),"edit":"insertion_middle"},
    {"id":"edit-insert-right","family":"edit_position","target":"青石桥新","expected":(0,4),"edit":"insertion_right"},
    {"id":"edit-substitute-left","family":"edit_position","target":"新石桥","expected":(0,3),"edit":"substitution_left"},
    {"id":"edit-substitute-middle","family":"edit_position","target":"青新桥","expected":(0,3),"edit":"substitution_middle"},
    {"id":"edit-substitute-right","family":"edit_position","target":"青石新","expected":(0,3),"edit":"substitution_right"},
    {"id":"edit-delete-left","family":"edit_position","target":"石桥","expected":(0,2),"edit":"deletion_left"},
    {"id":"edit-delete-middle","family":"edit_position","target":"青桥","expected":(0,2),"edit":"deletion_middle"},
    {"id":"edit-delete-right","family":"edit_position","target":"青石","expected":(0,2),"edit":"deletion_right"},
    {"id":"competition-shared","family":"competition","target":"青桥","expected":(0,2),"edit":"two_candidates_share_span"},
    {"id":"competition-extended","family":"competition","target":"青石桥","expected":(0,3),"edit":"exact_and_competing_partial"},
)


def run_robustness_matrix() -> dict:
    targets = {row["id"]: row["target"] for row in SCENARIOS}
    generated = enumerate_edit_hypotheses(CANDIDATES, targets)
    rows = []
    for scenario in SCENARIOS:
        target = generated["targets"][scenario["id"]]
        start, end = scenario["expected"]
        on_span = [h for h in target["hypotheses"] if (h["start"], h["end"]) == (start, end)]
        all_rows = target["hypotheses"]
        rows.append({
            "id":scenario["id"], "family":scenario["family"], "edit":scenario["edit"],
            "target":scenario["target"],
            "expected_span":{"start":start,"end":end,"surface":scenario["target"][start:end]},
            "expected_span_recovered":bool(on_span),
            "expected_span_best_rank":min((h["inspection_rank"] for h in on_span),default=None),
            "top_rank_count":sum(h["inspection_rank"] == 1 for h in all_rows),
            "hypothesis_count":len(all_rows),
            "off_target_hypothesis_count":sum((h["start"],h["end"]) != (start,end) for h in all_rows),
            "competing_candidates_on_expected_span":sorted({h["candidate"] for h in on_span}),
            "expected_span_endpoint_evidence":[
                {key:h[key] for key in (
                    "candidate_left_boundary_match_rate","candidate_right_boundary_match_rate",
                    "target_left_boundary_match_rate","target_right_boundary_match_rate")} | {"candidate":h["candidate"]}
                for h in on_span],
        })
    families = {}
    for family in sorted({row["family"] for row in rows}):
        selected = [row for row in rows if row["family"] == family]
        families[family] = {
            "scenario_count":len(selected),
            "expected_span_recovery_count":sum(row["expected_span_recovered"] for row in selected),
            "expected_span_top_rank_count":sum(row["expected_span_best_rank"] == 1 for row in selected),
            "total_hypotheses":sum(row["hypothesis_count"] for row in selected),
            "total_off_target_hypotheses":sum(row["off_target_hypothesis_count"] for row in selected),
        }
    return {
        "schema":"NCA-SEG11-ALIGNMENT-ROBUSTNESS-MATRIX-01",
        "evidence_class":"PROJECT_AUTHORED_CONTROLLED_FIXTURE",
        "candidates":list(CANDIDATES),"generator_modified":False,
        "expected_spans_passed_to_enumerator":False,
        "selection":"NONE_ALL_HYPOTHESES_RETAINED","families":families,"scenarios":rows,
        "claim_boundary":"ROBUSTNESS_DIAGNOSTIC_ONLY_NOT_WORDHOOD_MORPHOLOGY_OR_SEMANTICS",
    }
