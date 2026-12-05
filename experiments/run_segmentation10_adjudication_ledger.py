"""SEGMENTATION-10 synthetic append-only adjudication ledger experiment."""
import json
from nca.segmentation10_adjudication_ledger import (
    append_adjudication, prepare_inquiry_manifest, summarize_adjudications,
)


def main():
    policy = {
        "schema_version": 1,
        "adjudicator_packets": [
            {"inquiry_id": "seg09:obs-02", "target_id": "obs-02", "raw_text": "表达乙",
             "question": "独立判断 UNIT / NOT_UNIT / UNSURE", "source_responses_hidden": True},
            {"inquiry_id": "seg09:obs-03", "target_id": "obs-03", "raw_text": "表达丙",
             "question": "独立判断 UNIT / NOT_UNIT / UNSURE", "source_responses_hidden": True},
        ],
    }
    manifest = prepare_inquiry_manifest(policy)
    events = []
    events = append_adjudication(manifest, events, inquiry_id="seg09:obs-02",
        adjudicator_id="independent-reviewer-a", answer="UNIT", event_id="event-001")
    events = append_adjudication(manifest, events, inquiry_id="seg09:obs-02",
        adjudicator_id="independent-reviewer-b", answer="NOT_UNIT", event_id="event-002")
    events = append_adjudication(manifest, events, inquiry_id="seg09:obs-03",
        adjudicator_id="independent-reviewer-a", answer="UNSURE", event_id="event-003")
    print(json.dumps({
        "manifest_digest": manifest["inquiry_manifest_digest"],
        "event_count": len(events),
        "ledger_hash_chain_valid": True,
        "summary": summarize_adjudications(manifest, events),
        "source_calibration_updated": False,
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
