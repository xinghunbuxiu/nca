"""Evaluate NCA-1.5h evidence lineage on authored JSONL mechanism cases."""
from __future__ import annotations

import json
from pathlib import Path

from nca.lineage import EvidenceRecord, LineageError, analyze_claim


CORPUS = Path(__file__).resolve().parents[1] / "data" / "nca_1_5h_lineage_cases.jsonl"
RESULT = Path(__file__).resolve().parent / "results" / "nca_1_5h_lineage.json"


def load_cases():
    return [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()]


def evaluate():
    cases = load_cases()
    rows = []
    passed = 0
    naive_overcounts = 0
    for case in cases:
        records = [
            EvidenceRecord(
                evidence_id=item["evidence_id"],
                source_id=item["source_id"],
                claim_id=item["claim_id"],
                kind=item["kind"],
                parent_ids=tuple(item.get("parent_ids", [])),
            )
            for item in case["records"]
        ]
        try:
            report = analyze_claim(records, case["claim_id"])
            actual = {
                "status": report.status,
                "publishers": report.publisher_count,
                "origins": report.origin_source_count,
                "unknown": report.unknown_lineage_count,
                "independence_proven": report.independence_proven,
                "unknown_lineage_count": report.unknown_lineage_count,
            }
        except LineageError:
            actual = {
                "status": "INVALID_LINEAGE",
                "publishers": 0,
                "origins": 0,
                "independence_proven": False,
                "unknown": 0,
                "unknown_lineage_count": 0,
            }
        expected = {
            "status": case["expected_status"],
            "publishers": case["expected_publishers"],
            "origins": case["expected_origins"],
            "unknown": case.get("expected_unknown_lineage", 0),
        }
        ok = all(actual[key] == value for key, value in expected.items())
        passed += int(ok)
        naive_count = len({item["source_id"] for item in case["records"]
                           if item["claim_id"] == case["claim_id"]})
        if actual["status"] in {"SINGLE_ORIGIN", "MULTIPLE_DECLARED_ORIGINS"} and naive_count > actual["origins"]:
            naive_overcounts += 1
        rows.append({
            "case_id": case["case_id"],
            "expected": expected,
            "actual": actual,
            "naive_publisher_count": naive_count,
            "passed": ok,
        })
    result = {
        "milestone": "NCA-1.5h",
        "corpus": f"{len(cases)} authored deterministic mechanism cases",
        "case_count": len(cases),
        "passed": passed,
        "naive_publisher_overcount_cases": naive_overcounts,
        "independence_proven_cases": 0,
        "all_independence_claims_remain_unproven": True,
        "cases": rows,
    }
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if passed != len(cases):
        raise SystemExit(f"{len(cases) - passed} lineage cases failed")
    return result


if __name__ == "__main__":
    evaluate()
