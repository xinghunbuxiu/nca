"""Run fixed-observation candidate-inventory coverage audit."""
import json
from pathlib import Path

from experiments.segmentation11_inventory_coverage import audit_candidate_inventory_coverage


def fixture():
    rows = [
        {"occurrence_id":"a","candidate_id":"cand-cloud","surface":"云舟","start":0,"end":2,
         "observation_id":"obs-fixed","event_id":"event-a","source_node_id":"source-a",
         "timestamp":"2026-12-01T09:00:00Z","context":"fixed-authored-observation"},
        {"occurrence_id":"b","candidate_id":"cand-port","surface":"舟港","start":1,"end":3,
         "observation_id":"obs-fixed","event_id":"event-b","source_node_id":"source-b",
         "timestamp":"2026-12-01T09:00:00Z","context":"fixed-authored-observation"},
    ]
    views = [
        {"view_id":"frozen-v1","inventory_version":"inventory-v1-frozen","candidate_ids":["cand-cloud"]},
        {"view_id":"expanded-v2","inventory_version":"inventory-v2-expanded","candidate_ids":["cand-cloud","cand-port"]},
        {"view_id":"expanded-plus-unobserved-v3","inventory_version":"inventory-v3-expanded-plus-unobserved",
         "candidate_ids":["cand-cloud","cand-port","cand-stone"]},
        {"view_id":"restricted-v4","inventory_version":"inventory-v4-restricted","candidate_ids":["cand-port"]},
    ]
    return rows, views


def main():
    rows, views = fixture()
    result = audit_candidate_inventory_coverage(rows, views)
    out = Path("experiments/results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seg11_inventory_coverage_01.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\\n", encoding="utf-8"
    )
    lines = [
        "# SEGMENTATION-11 Candidate Inventory Coverage — Development Run 01", "",
        "**Evidence:** project-authored controlled fixture; one raw observation held constant.", "",
        f"Raw occurrences: {result['totals']['raw_occurrence_count']}; inventory views: {result['totals']['inventory_view_count']}; "
        f"distinct relation signatures across views: {result['totals']['distinct_relation_signature_count_across_views']}.", "",
        "| From view | To view | Added candidates | Removed candidates | Added relations | Removed relations | State |",
        "|---|---|---|---|---:|---:|---|",
    ]
    for item in result["view_comparisons"]:
        lines.append(
            f"| {item['from_view_id']} | {item['to_view_id']} | {', '.join(item['added_inventory_candidate_ids']) or '—'} | "
            f"{', '.join(item['removed_inventory_candidate_ids']) or '—'} | {len(item['added_relation_signatures'])} | "
            f"{len(item['removed_relation_signatures'])} | {item['state']} |"
        )
    lines += [
        "", "## Interpretation", "",
        "- The exact raw observation and all occurrence records are held constant across inventory views.",
        "- Expanding inventory can make a previously unevaluable relation observable; restricting inventory can suppress that relation from the view.",
        "- An inventory member with no occurrence in the fixed observation is reported separately and does not count as negative relation evidence.",
        "- Excluded occurrences remain in the raw archive and are listed in each view; they are not deleted or relabeled.",
        "- These are counterfactual inventory-coverage effects, not textual, semantic, or temporal changes.",
        "- Authored fixture only; no external natural-language corpus downloaded. P2 remains blocked.", "",
    ]
    (out / "seg11_inventory_coverage_01.md").write_text("\\n".join(lines), encoding="utf-8")
    print(json.dumps({"totals": result["totals"], "comparisons": result["view_comparisons"]},
                     ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
