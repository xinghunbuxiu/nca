"""Deterministic evaluator for the isolated NCA-2.0z evidence lifecycle prototype."""
from __future__ import annotations

import json
from pathlib import Path

from nca.evidence_lifecycle import EvidenceLifecycle


def evaluate() -> dict:
    ledger = EvidenceLifecycle()
    old_id = ledger.observe("树属于动物", "botany-source-A")["evidence_id"]
    correction = ledger.correct(old_id, "树属于植物", "botany-source-A",
                                "corrected after reviewing the source")
    correction_ok = (
        ledger.records[0].state == "SUPERSEDED"
        and ledger.records[0].superseded_by == correction["new_evidence_id"]
        and ledger.query("树", "IS_A", "动物")["status"] == "UNKNOWN"
        and ledger.query("树", "IS_A", "植物")["status"] == "DIRECT"
    )

    source_a = ledger.observe("植物需要水", "source-A")["evidence_id"]
    ledger.observe("植物需要水", "source-B")
    ledger.retract(source_a, "source-A withdrew its observation")
    source_isolation_ok = (
        ledger.query("植物", "REQUIRES", "水")["status"] == "DIRECT"
        and [f.source for f in ledger.active_memory().facts
             if f.subject == "植物" and f.relation == "REQUIRES"] == ["source-B"]
    )

    before = ledger.snapshot()
    try:
        ledger.correct(correction["new_evidence_id"], "不确定的猜测", "source-A", "invalid")
        failed_correction_atomic = False
    except ValueError:
        failed_correction_atomic = ledger.snapshot() == before

    restored = EvidenceLifecycle.restore(ledger.snapshot())
    assertions = {
        "correction_preserves_superseded_history": correction_ok,
        "retraction_is_scoped_to_one_evidence_record": source_isolation_ok,
        "failed_correction_is_atomic": failed_correction_atomic,
        "snapshot_restore_preserves_full_history": restored.snapshot() == ledger.snapshot(),
        "retracted_claim_is_not_used_for_inference":
            restored.query("植物", "REQUIRES", "水")["status"] == "DIRECT",
        "unsupported_claim_is_not_promoted":
            restored.query("树", "IS_A", "动物")["status"] == "UNKNOWN",
    }
    return {
        "experiment": "NCA-2.0z append-only evidence lifecycle",
        "all_assertions_pass": all(assertions.values()),
        "assertions": assertions,
        "record_count": len(restored.records),
        "active_record_count": sum(r.state == "ACTIVE" for r in restored.records),
        "closed_record_count": sum(r.state != "ACTIVE" for r in restored.records),
        "event_count": len(restored.events),
        "limitations": [
            "This is an isolated prototype; the production cognitive cycle is unchanged.",
            "Retraction changes the active evidence projection, not historical records.",
            "No distributed consensus, authorization model, trusted timestamp, or tamper-proof storage is implemented here.",
            "The prototype uses the existing narrow Chinese fact templates and symbolic inference rules.",
            "A correction is an explicit human/source operation, not autonomous truth discovery.",
        ],
    }


def main() -> None:
    result = evaluate()
    output = Path("experiments/results/nca_2_0z_evidence_lifecycle.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["all_assertions_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
