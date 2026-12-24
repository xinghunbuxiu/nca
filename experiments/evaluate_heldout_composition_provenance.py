"""Held-out compositional reasoning and provenance retention check for NCA-2.0y."""
import json
from pathlib import Path
from nca.cognitive_cycle import CognitiveCycle


def run():
    cycle = CognitiveCycle()
    observed = cycle.observe(
        "蕨类属于苔藓。苔藓属于植物。植物属于生物。植物需要水。",
        "heldout-botany-source",
    )
    membership = cycle.ask("蕨类属于生物吗？")
    inherited = cycle.ask("蕨类需要水吗？")
    unknown = cycle.ask("蕨类属于动物吗？")
    provenance_facts = inherited["proofs"][0]["facts"] if inherited["proofs"] else []

    restored = CognitiveCycle.restore(cycle.snapshot())
    restored_answer = restored.ask("蕨类需要水吗？")
    restored_facts = restored_answer["proofs"][0]["facts"] if restored_answer["proofs"] else []

    source_audit = CognitiveCycle()
    source_audit.observe("植物需要水。", "source-A")
    source_audit.observe("植物需要水。", "source-B")
    multi_source = source_audit.ask("植物需要水吗？")
    source_ids = sorted({p["facts"][0]["source"] for p in multi_source["proofs"]})

    checks = {
        "heldout_two_hop_membership": membership["status"] == "DERIVED"
            and len(membership["proofs"][0]["facts"]) == 3,
        "heldout_two_hop_requirement": inherited["status"] == "DERIVED"
            and len(provenance_facts) == 3,
        "provenance_visible_in_proof": bool(provenance_facts)
            and {f["source"] for f in provenance_facts} == {"heldout-botany-source"}
            and {f["evidence"] for f in provenance_facts}
                == {"蕨类属于苔藓。", "苔藓属于植物。", "植物需要水。"},
        "distinct_sources_preserved": source_ids == ["source-A", "source-B"]
            and len(source_audit.memory.facts) == 2,
        "provenance_survives_restore": bool(restored_facts)
            and [f["source"] for f in restored_facts]
                == [f["source"] for f in provenance_facts],
        "missing_link_stays_unknown": unknown["status"] == "UNKNOWN"
            and not unknown["proofs"],
    }
    return {
        "experiment": "NCA-2.0y held-out composition and provenance",
        "scope": "unseen botany entities, two-hop IS_A composition, inherited REQUIRES, source/evidence audit",
        "observed_fact_count": observed["new_fact_count"],
        "heldout_questions": {
            "fern_is_living": membership,
            "fern_needs_water": inherited,
            "fern_is_animal": unknown,
        },
        "distinct_source_ids": source_ids,
        "assertions": checks,
        "all_assertions_pass": all(checks.values()),
        "limitations": [
            "Held-out means unseen entity names in a deterministic synthetic fixture, not a broad natural-language generalization benchmark.",
            "Inference uses the two existing symbolic rules; no new rule induction is demonstrated.",
            "Source labels are declarations, not proof of real-world source independence or truth.",
            "No vision, causal model, neural model, or general intelligence claim.",
        ],
    }


def main():
    result = run()
    path = Path("experiments/results/nca_2_0y_heldout_composition_provenance.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    if not result["all_assertions_pass"]:
        raise SystemExit("NCA-2.0y evaluation failed")


if __name__ == "__main__":
    main()
